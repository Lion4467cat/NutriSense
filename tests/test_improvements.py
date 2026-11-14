"""Unit tests for NutriSense metrology, pose validation, and meal coach hardening."""
from __future__ import annotations

import json
import math
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from engine.meal_coach import _parse_critique
from geo import camera_matrix, pose_from_marker
from models.implicit_scale import ImplicitScaleHead


class _DummyEncoder(torch.nn.Module):
    def forward(self, pixel_values: torch.Tensor) -> SimpleNamespace:
        batch = pixel_values.shape[0]
        tokens = torch.zeros((batch, 257, 384), dtype=pixel_values.dtype, device=pixel_values.device)
        return SimpleNamespace(last_hidden_state=tokens)


def _make_stub_scale_head(
    scale_vals: tuple[float, float],
    mass_val: float,
    meta: dict | None = None,
) -> ImplicitScaleHead:
    head = ImplicitScaleHead(pretrained=False)
    head.encoder = _DummyEncoder()
    with torch.no_grad():
        for mod in (head.scale_mlp, head.mass_mlp):
            for layer in mod:
                if isinstance(layer, torch.nn.Linear):
                    layer.weight.zero_()
                    layer.bias.zero_()
        last_scale = head.scale_mlp[-1]
        last_mass = head.mass_mlp[-1]
        assert isinstance(last_scale, torch.nn.Linear)
        assert isinstance(last_mass, torch.nn.Linear)
        last_scale.bias[0] = scale_vals[0]
        last_scale.bias[1] = scale_vals[1]
        last_mass.bias[0] = mass_val
    head.meta = meta or {}
    head.eval()
    return head


def test_implicit_scale_nominal_vs_clamped_vs_fallback():
    img = np.zeros((224, 224, 3), dtype=np.uint8)

    nominal = _make_stub_scale_head(
        (math.log(0.20), math.log(0.12)),
        math.log(300.0),
    ).predict(img)
    assert nominal["clamped"] is False
    assert nominal["confidence"] == pytest.approx(0.82)
    assert nominal["cm_per_px"] == pytest.approx(0.20, rel=1e-4)
    lo, hi = nominal["cm_per_px_interval"]
    assert lo == pytest.approx(nominal["cm_per_px"] * (1.0 - 0.1781), rel=1e-4)
    assert hi == pytest.approx(nominal["cm_per_px"] * (1.0 + 0.1781), rel=1e-4)

    clamped = _make_stub_scale_head(
        (10.0, math.log(0.12)),
        math.log(300.0),
    ).predict(img)
    assert clamped["clamped"] is True
    assert clamped["confidence"] == pytest.approx(0.68)
    assert clamped["cm_per_px"] == pytest.approx(0.40, rel=1e-4)
    lo_c, hi_c = clamped["cm_per_px_interval"]
    assert lo_c == pytest.approx(clamped["cm_per_px"] * 0.75, rel=1e-4)
    assert hi_c == pytest.approx(clamped["cm_per_px"] * 1.25, rel=1e-4)

    fallback = _make_stub_scale_head(
        (math.log(0.20), math.log(0.12)),
        math.log(300.0),
        meta={"fallback_prior": True},
    ).predict(img)
    assert fallback["confidence"] == pytest.approx(0.55)
    lo_f, hi_f = fallback["cm_per_px_interval"]
    assert lo_f == pytest.approx(fallback["cm_per_px"] * 0.70, rel=1e-4)
    assert hi_f == pytest.approx(fallback["cm_per_px"] * 1.30, rel=1e-4)


def test_pose_from_marker_rejects_degenerate_and_non_finite_quads():
    K = camera_matrix(4.0, 6.17, 1920, 1080)

    collinear = np.array([[0.0, 0.0], [50.0, 0.0], [100.0, 0.0], [150.0, 0.0]])
    with pytest.raises(ValueError, match="area too small"):
        pose_from_marker(collinear, 60.0, K)

    non_finite = np.array([[0.0, 0.0], [100.0, 0.0], [100.0, 100.0], [np.nan, 100.0]])
    with pytest.raises(ValueError, match="finite"):
        pose_from_marker(non_finite, 60.0, K)


def test_parse_critique_handles_markdown_fences_and_prose():
    payload = {
        "overview": "Balanced thali with rice and rasam.",
        "add": ["Add a side of curd or sautéed greens."],
        "reduce": [],
        "caveat": "Visual estimate only.",
    }
    raw_json = json.dumps(payload)

    assert _parse_critique(raw_json) == payload
    fenced = f"```json\n{raw_json}\n```"
    assert _parse_critique(fenced) == payload
    wrapped = f"Here is the meal critique:\n{raw_json}\nHope this helps!"
    assert _parse_critique(wrapped) == payload
