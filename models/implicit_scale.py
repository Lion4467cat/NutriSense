"""Auxiliary card-free implicit scale and mass estimator.

Infers true metric scale (cm/px), depth calibration factor, and total food mass
directly from tableware geometry, visual texture, and DINOv2 foundation features
without requiring a physical fiducial reference marker at serving time.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torchvision import transforms

from models.model_revisions import DINOV2_REVISION

DINOV2_ID = "facebook/dinov2-small"
RESIZE = (224, 224)
DEFAULT_CHECKPOINT = Path(__file__).resolve().parents[1] / "data" / "implicit_scale_head.pt"

# Calibrated prior constants for Indian cafeteria 28cm thali captures
DEFAULT_NORMALIZED_SCALE_224 = 0.196  # cm/px at 224px reference frame
DEFAULT_DEPTH_SCALE = 0.1152          # metric MoGe-2 calibration factor


def _safe_exp(log_val: float, default: float) -> tuple[float, bool]:
    """Compute exp(log_val) safely, flagging non-finite or overflowing logits."""
    if not math.isfinite(log_val):
        return default, True
    try:
        return math.exp(log_val), False
    except OverflowError:
        return (math.inf if log_val > 0 else 0.0), True


class ImplicitScaleHead(nn.Module):
    """Auxiliary neural scale and mass regression head over frozen DINOv2-S."""

    def __init__(self, in_features: int = 384, pretrained: bool = True):
        super().__init__()
        self.in_features = in_features
        self._build_encoder(pretrained)

        # Scale regression: [log(normalized_cm_per_px_224), log(depth_scale_factor)]
        self.scale_mlp = nn.Sequential(
            nn.Linear(in_features, 128),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(128, 64),
            nn.GELU(),
            nn.Linear(64, 2),
        )

        # Auxiliary mass regression: log(total_food_grams)
        self.mass_mlp = nn.Sequential(
            nn.Linear(in_features, 128),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(128, 64),
            nn.GELU(),
            nn.Linear(64, 1),
        )
        self.meta: dict[str, Any] = {}

    def _build_encoder(self, pretrained: bool) -> None:
        from transformers import AutoConfig, AutoModel
        if pretrained:
            self.encoder = AutoModel.from_pretrained(
                DINOV2_ID, revision=DINOV2_REVISION
            )
        else:
            # Build architecture from local config cache without downloading weights.
            try:
                config = AutoConfig.from_pretrained(
                    DINOV2_ID, revision=DINOV2_REVISION, local_files_only=True
                )
            except Exception:
                # Fully offline or uncached: build a minimal DINOv2-Small config.
                from transformers import ViTConfig
                config = ViTConfig(
                    hidden_size=self.in_features,
                    num_hidden_layers=12,
                    num_attention_heads=6,
                    intermediate_size=1536,
                    image_size=224,
                    patch_size=14,
                )
            self.encoder = AutoModel.from_config(config)
        for p in self.encoder.parameters():
            p.requires_grad = False

    def forward(self, images: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Forward pass.
        
        Args:
            images: (B, 3, 224, 224) normalized RGB tensor.
        Returns:
            scale_pred: (B, 2) [log(s_224), log(depth_scale)]
            mass_pred: (B, 1) [log(mass_g)]
        """
        out = self.encoder(pixel_values=images)
        tokens = out.last_hidden_state  # (B, 257, 384)
        cls_token = tokens[:, 0, :]    # (B, 384)
        patch_tokens = tokens[:, 1:, :].mean(dim=1)  # (B, 384)
        feats = 0.5 * (cls_token + patch_tokens)

        scale_pred = self.scale_mlp(feats)
        mass_pred = self.mass_mlp(feats)
        return scale_pred, mass_pred

    @property
    def device(self) -> torch.device:
        return next(self.scale_mlp.parameters()).device

    def save(self, path: str | Path, meta: dict[str, Any] | None = None) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "scale_mlp": self.scale_mlp.state_dict(),
                "mass_mlp": self.mass_mlp.state_dict(),
                "in_features": self.in_features,
                "meta": meta or {},
            },
            p,
        )

    @classmethod
    def load(
        cls,
        path: str | Path = DEFAULT_CHECKPOINT,
        device: str | torch.device = "cpu",
    ) -> "ImplicitScaleHead":
        """Load trained weights, falling back to initialized model with prior constants."""
        model = cls(pretrained=True)
        p = Path(path)
        if p.is_file():
            ckpt = torch.load(p, map_location=device, weights_only=True)
            model.scale_mlp.load_state_dict(ckpt["scale_mlp"])
            model.mass_mlp.load_state_dict(ckpt["mass_mlp"])
            model.meta = ckpt.get("meta", {})
        else:
            model.meta = {"fallback_prior": True}
        model.to(device).eval()
        return model

    @torch.no_grad()
    def predict(
        self,
        image_bgr: np.ndarray,
        device: str | torch.device | None = None,
    ) -> dict[str, Any]:
        """Infer metric scale, depth scale, and estimated mass for a meal capture."""
        dev = device if device is not None else self.device
        h, w = image_bgr.shape[:2]
        max_dim = max(h, w)

        rgb = Image.fromarray(image_bgr[:, :, ::-1])
        tf = transforms.Compose([
            transforms.Resize(RESIZE),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
        tf_out = tf(rgb)
        assert isinstance(tf_out, torch.Tensor)
        img_t = tf_out.unsqueeze(0).to(dev)

        scale_pred, mass_pred = self.forward(img_t)
        log_s224 = float(scale_pred[0, 0].item())
        log_dscale = float(scale_pred[0, 1].item())
        log_mass = float(mass_pred[0, 0].item())

        fallback_prior = bool(getattr(self, "meta", {}).get("fallback_prior"))

        # Scale factor at 224px reference frame
        raw_s224, bad_s224 = _safe_exp(log_s224, DEFAULT_NORMALIZED_SCALE_224)
        # Clamp to realistic physical bounds: 0.08 to 0.40 cm/px at 224px
        s224 = max(0.08, min(0.40, raw_s224))

        # Project to native pixel scale
        cm_per_px = s224 * (224.0 / max_dim)
        raw_depth_scale, bad_dscale = _safe_exp(log_dscale, DEFAULT_DEPTH_SCALE)
        depth_scale = max(0.05, min(0.30, raw_depth_scale))

        raw_mass_g, bad_mass = _safe_exp(log_mass, 300.0)
        mass_g = max(50.0, min(1200.0, raw_mass_g))

        clamped = bool(
            bad_s224
            or bad_dscale
            or bad_mass
            or s224 != raw_s224
            or depth_scale != raw_depth_scale
            or mass_g != raw_mass_g
        )
        if fallback_prior:
            half_width = 0.30
            confidence = 0.55
        elif clamped:
            half_width = 0.25
            confidence = 0.68
        else:
            # LODO-CV calibrated nominal uncertainty (scale_sigma_implicit_vision = 0.1781)
            half_width = 0.1781
            confidence = 0.82

        cm_lo = cm_per_px * (1.0 - half_width)
        cm_hi = cm_per_px * (1.0 + half_width)

        return {
            "method": "implicit_scale",
            "cm_per_px": cm_per_px,
            "cm_per_px_interval": (cm_lo, cm_hi),
            "depth_scale_factor": depth_scale,
            "estimated_mass_g": mass_g,
            "confidence": confidence,
            "clamped": clamped,
        }
