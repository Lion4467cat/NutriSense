# NutriSense: Comprehensive Architectural Deep Dive & Metrology Guide 🍱
**Project:** NutriSense — AI-Powered 3D Dietary Assessment & Nutrition Auditing from a Single Meal Photo  
**Target Domain:** Institutional School Cafeterias (PM POSHAN / Mid-Day Meal Scheme) & Personal Nutrition (WHO/FAO)  
**Primary Stack:** Python 3.14 · PyTorch 2.13 (CUDA 13.0) · FastAPI · React 19 · TypeScript · Vite  
**Foundation Models:** Meta SAM 2.1 Hiera · Google SigLIP-2 · Microsoft MoGe-2 · Meta DINOv2-S · DeepLabV3  

---

## Table of Contents
1. [Executive Overview & High-Level System Architecture](#1-executive-overview--high-level-system-architecture)
2. [Subsystems vs. Deep-Dive Modules Mapping](#2-subsystems-vs-deep-dive-modules-mapping)
3. [Module 1: Scale Calibration & Metrology (`S1`)](#3-module-1-scale-calibration--metrology-s1)
4. [DeepLabV3 vs. SAM 2.1 Architectural Reconciliation](#4-deeplabv3-vs-sam-21-architectural-reconciliation)
5. [Module 2: Segmentation & Multi-Item Disentanglement (`S2`)](#5-module-2-segmentation--multi-item-disentanglement-s2)
6. [Module 3: Culinary Classification & Feature Embeddings (`S2b`)](#6-module-3-culinary-classification--feature-embeddings-s2b)
7. [Module 4: 3D Metric Depth & Volumetric Mass Fusion (`S3a`, `S3b`)](#7-module-4-3d-metric-depth--volumetric-mass-fusion-s3a-s3b)
8. [Module 5: Monte Carlo Uncertainty Engine & Nutritional Compliance (`S4`, `S5`)](#8-module-5-monte-carlo-uncertainty-engine--nutritional-compliance-s4-s5)
9. [Module 6: API Serving, Wire Contract & Frontend UI (`S6`)](#9-module-6-api-serving-wire-contract--frontend-ui-s6)
10. [Master Model-by-Model Accuracy & Limitations Summary](#10-master-model-by-model-accuracy--limitations-summary)

---

## 1. Executive Overview & High-Level System Architecture

NutriSense is an autonomous 3D computer vision and AI nutrition auditing system designed to solve the physical metrology bottlenecks in institutional feeding programs (such as the Government of India's PM POSHAN Mid-Day Meal scheme serving 120M+ children) and daily personal dietary tracking.

### The Problem Space
* **Physical scales are disruptive and unhygienic:** Weighing hundreds of plates manually in high-volume school kitchens disrupts lunch periods and is practically impossible to scale.
* **Standard 2D mobile photos lack volume:** A standard 2D image contains no depth or metric scale. A 100g flat mound of rice looks identical to a 300g dense mound.
* **Multi-item institutional thalis blend together:** Real-world Indian meals consist of segmented steel platters (*thalis*) with rice mounds, bowls (*katoris*), rotis, and curries placed side-by-side or overlapping.

### The High-Level Pipeline Flow
```mermaid
flowchart TD
    IMG["📷 Handheld Meal Photo<br/>(Plate + 60mm ArUco Card)"] --> S1["Stage 1: Scale Anchor & Pose Estimation<br/>OpenCV ArUco + Michelson Contrast Gate<br/>(Fallback: Implicit DINOv2 Scale Head)"]
    S1 --> S2["Stage 2: Semantic & Instance Segmentation<br/>DeepLabV3 (ResNet-50) + SAM 2.1 Hiera Large<br/>(Separates plate, katoris, rice, curries)"]
    S2 --> S3["Stage 3: Culinary Classification<br/>Google SigLIP-2 ViT-B/16 (α=0.65 Background Attenuation)<br/>(Matches 41 WED classes + 115 Indian dishes)"]
    S3 --> S4["Stage 4: Metric 3D Depth Reconstruction<br/>Microsoft MoGe-2 (ViT-L) + Homography Scale"]
    S4 --> S5["Stage 5: Table Plane Fitting & Mass Fusion<br/>SVD Annulus Plane + DINOv2-S Learned Weight Head"]
    S5 --> S6["Stage 6: Bayesian Uncertainty Engine<br/>4,000-draw Monte Carlo + IFCT 2017 Densities"]
    S6 --> S7["Stage 7: Regulatory Compliance Verification<br/>PM POSHAN (Classes 1–5 & 6–8) / WHO Daily Goals"]
    S7 --> S8["Stage 8: Serving & Interactive Experience<br/>FastAPI Async Engine + React 19 UI + Ollama AI Coach"]

    classDef stage fill:#1e2430,stroke:#3b82f6,stroke-width:2px,color:#e2e8f0;
    class S1,S2,S3,S4,S5,S6,S7,S8 stage;
```

---

## 2. Subsystems vs. Deep-Dive Modules Mapping

The NutriSense architecture operates across **8 functional subsystems**, mapped into **6 instructional modules** by pairing tightly coupled mathematical operations:

| Subsystem | Underlying Architecture | Module Mapping |
| :--- | :--- | :--- |
| **S1: Scale Anchor & Pose** | OpenCV ArUco + PnP / Implicit Scale Head | **Module 1: Scale Calibration & Metrology** |
| **S2: Food Segmentation** | DeepLabV3 (ResNet-50) + SAM 2.1 Hiera | **Module 2: Segmentation & Multi-Item Disentanglement** |
| **S2b: Culinary Classification** | Google SigLIP-2 (ViT-B/16) + Soft Attenuation | **Module 3: Culinary Classification & Embeddings** |
| **S3a: Metric 3D Depth** | Microsoft MoGe-2 (ViT-L) Monocular Depth | **Module 4: 3D Metric Depth & Volumetric Mass Fusion** *(Paired)* |
| **S3b: Portion & Mass Fusion** | Annulus SVD Plane + Meta DINOv2-S WeightHead | **Module 4: 3D Metric Depth & Volumetric Mass Fusion** *(Paired)* |
| **S4: Uncertainty Engine** | 4,000-Draw Comonotonic Monte Carlo | **Module 5: Monte Carlo Uncertainty & Compliance** *(Paired)* |
| **S5: Compliance Verifier** | Statutory PM POSHAN / WHO Coverage Rules | **Module 5: Monte Carlo Uncertainty & Compliance** *(Paired)* |
| **S6: API, Contract & UI** | FastAPI + 19-key JSON + React 19 + Ollama | **Module 6: API Serving, Wire Contract & Frontend UI** |

---

## 3. Module 1: Scale Calibration & Metrology (`S1`)
*Source files:* `models/scale_anchor.py`, `models/implicit_scale.py`, `geo/pose.py`, `data/anchor_config.json`

### 1. The Monocular Scale Ambiguity Problem
In single-camera computer vision, geometry is scale-ambiguous:

$$\text{Projected Size (px)} = \frac{f \cdot \text{Real Size (mm)}}{Z \text{ (Distance mm)}}$$

Without an absolute metric scale, one pixel cannot be mapped to physical millimeters.

#### Why Plate/Vessel Diameter as an Anchor was Strictly Rejected
The codebase strictly prohibits using plate diameter as a fiducial scale (`"The anchor NEVER uses vessel/plate diameter for scale."`):
* **Technical Reason:** Indian school cafeteria plates (*thalis*) range from 22 cm to 32 cm across different schools, manufacturers, and batches.
* **Error Amplification:** Volume and mass scale cubically with radius ($\propto r^3$). If a 24 cm plate is incorrectly assumed to be a standard 28 cm thali, the volume estimation suffers an immediate **37% multiplicative error** ($[24/28]^3 \approx 0.63$) before food reconstruction even begins.

---

### 2. Physical Reference Anchor: 60.0 mm ArUco Marker
NutriSense introduces a standard printed fiducial marker placed on the table next to the meal.

* **Dictionary (`DICT_4X4_50`):** Chosen because $4\times 4$ bits produce larger module squares than $5\times 5$ or $6\times 6$. At typical handheld distances (35–50 cm), larger squares are resilient to lens defocus, camera shake, and sensor noise.
* **Marker ID (`7`):** An arbitrary constant within the 50 available IDs; there is no mathematical or theoretical superiority of ID 7 over any other valid ID.
* **Marker Size (`60.0 mm`):** Selected as a practical dimension that fits credit-card-sized plastic badges and standard printed A4 audit forms without occluding the food plate.

---

### 3. High-Resolution Detection Adaptations
Standard OpenCV defaults (`cv2.aruco.ArucoDetector`) fail on modern smartphone cameras (12–48 MP) at close range:
1. **`adaptiveThreshWinSizeMax = 53` (OpenCV default: 23):** On a 12 MP image ($4032 \times 3024$) taken at 35 cm, a 60 mm marker spans 320 to 700 pixels. Each individual black/white block is 53 to 116 pixels across. OpenCV's default 23 px window is narrower than half a module, creating false hollow contours inside solid black squares.
2. **`polygonalApproxAccuracyRate = 0.05`:** Accommodates up to 5% perimeter curvature (~3 mm paper curl) on real cafeteria tables.
3. **Multi-Pass Detection Fallback:**
   * *Pass 1:* Default grayscale detection.
   * *Pass 2:* CLAHE (Contrast Limited Adaptive Histogram Equalization, clip limit 2.0, grid $8\times 8$) for harsh indoor shadows and canteen glare.
   * *Pass 3:* 16-pixel white border padding (`cv2.copyMakeBorder`). When a card touches the image boundary, OpenCV discards the outer contour; the artificial white border restores the quiet-zone boundary.

---

### 4. Michelson Contrast Quiet-Zone Gate (`_quiet_zone_ok`)
To prevent hallucinated false-positive markers from tablecloth patterns or food textures, NutriSense inspects the quiet zone surrounding the marker:
* Samples exterior points $p_{ext}$ at distance $d_{ext} = \max(3.0, 0.35 \times \text{side} / 6)$.
* Samples black border points $p_{blk}$ at distance $d_{blk} = \max(3.0, 0.50 \times \text{side} / 6)$.
* Computes **Michelson Contrast**:
  $$C_M = \frac{\mu_{ext} - \mu_{blk}}{\mu_{ext} + \mu_{blk} + 10^{-5}}$$
* **Admittance Rule:** Requires $C_M \ge 0.42$ and $\ge 55\%$ of exterior samples above threshold.
* **Justified vs. Heuristic:** Inspecting the quiet zone adheres to ISO/IEC 15415 barcode verification standards. However, the specific numeric thresholds ($C_M \ge 0.42$, fraction $\ge 0.55$) are empirical tuning heuristics chosen to achieve 100% admission on the project's 23 real-meal capture set.

---

### 5. Camera Intrinsics ($K$) & 3D Pose Solving (`geo/pose.py`)
To compute 3D tilt, homography $H$, and camera distance $Z$, the pipeline builds the camera intrinsic matrix $K$:
* **Tier 1 (EXIF `FocalLengthIn35mmFilm`):**
  $$f_{px} = f_{35} \times \frac{\sqrt{W^2 + H^2}}{43.267\text{ mm}}$$
  *Mathematically rigorous and sensor-size independent.* $43.267\text{ mm}$ is the diagonal of a 35mm full-frame film ($36 \times 24\text{ mm}$). Real phone testing demonstrated this formula was **within ~2% of true focal length**.
* **Tier 2 (EXIF `FocalLength` + Assumed Sensor Width $6.17\text{ mm}$):**
  *Arbitrary guess.* Code comments explicitly disclose: *"6.17mm is a guess, up to 58% off real phones"*.
* **Tier 3 (Fallback Focal Length $4.0\text{ mm}$):**
  *Placeholder fallback* if EXIF headers are missing.
* **Degenerate Pose Handling:**
  Solved via `cv2.SOLVEPNP_IPPE_SQUARE`. If reprojection error $> 3.0\text{ px}$ or tilt angle $> 65^\circ$, the 3D pose is discarded, **but the 2D scale ($s = \text{marker\_mm} / \text{side\_px}$) is retained**, because 2D pixel scale does not rely on iterative 3D PnP convergence.

---

### 6. Card-Free Fallback: `ImplicitScaleHead` (`models/implicit_scale.py`)
When no physical reference marker is present:
* **Architecture:** Frozen `facebook/dinov2-small` (`in_features = 384`).
* **Feature Aggregation:**
  $$\text{feats} = 0.5 \times \left( \text{CLS\_token} + \frac{1}{N}\sum_{i=1}^N \text{Patch\_token}_i \right)$$
* **Outputs:**
  1. $\log(\text{scale}_{224})$: Log metric scale at $224\times 224$ reference frame.
  2. $\log(\text{depth\_scale})$: Multiplicative calibration factor for MoGe-2 depth.
  3. $\log(\text{mass}_g)$: Direct whole-meal mass estimate in grams.
* **Empirical Reality & Limitations:**
  * Leave-One-Dish-Out Cross Validation Scale Error: **23.0% MAPE**.
  * Card-free mass accuracy: **53.5%** (compared to 90.6% with the physical card).
  * Clamping bounds ($s_{224} \in [0.08, 0.40]\text{ cm/px}$, mass $\in [50, 1200]\text{ g}$) are hardcoded safety rails.
  * The technical report explicitly concludes: **Card-free mode is not accurate enough for statutory compliance.**

---

## 4. DeepLabV3 vs. SAM 2.1 Architectural Reconciliation

In the live production API (`main.py`), the request dependency adapter (`_production_pipeline_deps`) calls `models/wed_inference.py`.

```
                        Incoming Meal Photo (/analyze)
                                     │
                        calls pipeline_deps(frame)
                                     │
                                     ▼
                   ┌──────────────────────────────────┐
                   │    Primary Production Runtime:   │
                   │  DeepLabV3 (ResNet-50 backbone)  │
                   │ (models/wed_semantic_segmenter)  │
                   └─────────────────┬────────────────┘
                                     │
                    ┌────────────────┴────────────────┐
                    │ Success?                        │ CUDA OOM /
                    ▼                                 ▼ Format Failure
      DeepLabV3 42-Class Semantic Masks     Fallback to SAM 2.1 Hiera
      (Union of Connected Components)       (models/dish_segmenter.py)
```

1. **DeepLabV3 (`models/wed_semantic_segmenter.py`):** The primary runtime for the 41 WED food classes. It computes a 42-channel pixel logit tensor in a single forward pass, providing fast class-aware segmentation without prompt engineering.
2. **SAM 2.1 (`models/dish_segmenter.py`):** The promptable geometric fallback. It activates during CUDA OOM events, or when processing unlabelled non-WED containers, multi-vessel thalis, and novel dishes.

---

## 5. Module 2: Segmentation & Multi-Item Disentanglement (`S2`)
*Source files:* `models/dish_segmenter.py`, `models/wed_semantic_segmenter.py`, `models/wed_inference.py`, `engine/pipeline.py`

### 1. The Multi-Mask Problem in Foundation Vision
When prompting Meta's **SAM 2.1 Hiera Large** with a single center point on a plate, SAM returns 3 ambiguous hierarchical masks:
1. Candidate 3: Table / Placemat (Too broad).
2. Candidate 2: Whole Plate Rim (Steel Thali).
3. Candidate 1: The Food Mound (Target).

Naively picking SAM’s highest raw predicted IoU score often selects **Candidate 2 (the plate rim)** or a specular reflection arc on the rim.

---

### 2. Single Plate Segmentation (`models/dish_segmenter.py`)
* **Model:** `facebook/sam2.1-hiera-large` loaded in **FP16** to prevent CUDA OOM on 8 GB GPUs.
* **Selection Algorithm (`_select`):**
  1. *Area Gate:* $0.005 \le \text{Area Frac} \le 0.70$ (rejects specks $<0.5\%$ and runaway backgrounds $>70\%$).
  2. *Solidity Gate:* $\text{Solidity} = \frac{\text{Contour Area}}{\text{Convex Hull Area}} \ge 0.85$ (rejects thin rim arcs and hollow reflections).
  3. *Nested Hierarchy Resolution:* Candidate $i$ is a child of candidate $j$ if:
     $$\frac{\text{Area}(i \cap j)}{\text{Area}(i)} \ge 0.90 \quad (\text{PARENT\_FRAC})$$
     Picks the **middle candidate** (nested inside a plate, but containing smaller sub-regions), tie-broken by predicted IoU score.
  4. *Box Fallback:* If a center point yields nothing or a speck ($<0.005$), retries with a box prompt covering $[20\%, 80\%]$ of the image.

---

### 3. Multi-Item Thali Decomposition (`segment_items`)
To separate multiple food items on a shared platter:
* **Seed Grid:** $5 \times 5$ normalized grid with 25 seed points:
  $$\text{ITEM\_GRID} = (0.16, 0.33, 0.50, 0.67, 0.84)$$
* **Localized Window Cropping:** Each seed is evaluated inside a local crop of size $\text{Dimension} \times 0.34$.
  * *Why:* Feeding the full image with adjacent points causes SAM to leak masks across food boundaries. Local crops isolate the receptive field so side curries do not merge into the central rice mound.
* **Batching & VRAM Guard:** Chunks of 4 crops; automatically bisects the batch if free VRAM drops below 2.8 GB.

#### Deduplication: Preventing Mask Overlap
1. **IoU Deduplication:** $\text{IoU}(A, B) \ge 0.45 \implies \text{Same Vessel}$.
2. **Containment Deduplication:**
   $$\frac{|A \cap B|}{\min(|A|, |B|)} \ge 0.65 \implies \text{Same Vessel}$$
   * *Why containment is needed:* Standard IoU misses a food-only mask nested inside a bowl-and-rim mask. For instance, if mask $A$ is 100 px and mask $B$ is 200 px with 95 px intersection, IoU is only $95 / 205 = 0.46$ (borderline), but containment is $95 / 100 = 0.95$. Without containment checking, the same vessel is double-counted.

---

### 4. Pipeline Reconciliation: Discarding Phantom Items
In `engine/pipeline.py`:
1. **Card Overlap Rejection:**
   $$\frac{|\text{Item Mask} \cap \text{ArUco Card Mask}|}{|\text{Item Mask}|} \ge 0.08 \implies \text{Discard}$$
2. **Crop Echo Rejection:** Proposals filling $\ge 78\%$ of their prompt crop width and height are discarded as boundary clipping artifacts.
3. **Secondary Vessel Gate (`_is_valid_secondary_vessel`):**
   * Area: $0.005 \le \text{Area Frac} \le 0.12$ and $\le 65\%$ of parent plate area.
   * Compactness: Aspect ratio $\ge 0.40$, Solidity $\ge 0.50$.
   * Frame Border: Touches $\le 1$ image boundary.
   * Spatial NMS with an IoU threshold of 0.20 caps secondary bowls to at most 2 items.

---

## 6. Module 3: Culinary Classification & Feature Embeddings (`S2b`)
*Source files:* `models/food_classifier.py`, `data/gallery.npz`, `data/indian_food_expanded_gallery.npz`, `engine/pipeline.py`

### 1. Foundation Vision Backbone: Google SigLIP-2
* **Model:** `google/siglip2-base-patch16-224` (Google SigLIP-2, ViT-B/16 at $224 \times 224$).
* **Why SigLIP-2:** Replaces softmax cross-entropy with independent pairwise sigmoid loss. This stabilizes zero-shot embeddings and prevents dominant training categories from suppressing minority regional dishes.
* **Continuous Hypersphere Embedding:** Maps images into a 768-dimensional normalized embedding space ($\|e\|_2 = 1$). Dishes can be added or updated in `data/gallery.npz` without retraining neural network weights.

---

### 2. Nearest Prototype Matching (Gallery vs. Single-Shot)
For a query crop embedding $e \in \mathbb{R}^{768}$ against precomputed gallery embeddings $E \in \mathbb{R}^{N \times 768}$:
1. Compute cosine similarity: $\text{Sim} = E \cdot e$.
2. Compute class score via **Top-3 Mean**:
   $$\text{Score}(\text{dish}) = \frac{1}{3} \sum_{k=1}^3 \text{top}_k(\text{Sim}_{\text{dish}})$$
* **Justification:** $k=1$ is brittle to noisy prototypes or odd plating. Top-3 mean stabilizes the distance estimate (though $k=3$ is an empirical choice).

---

### 3. Contextual Bleed & Background Attenuation ($\alpha = 0.65$)
When a side bowl (e.g., Rasam or Chutney) is cropped from a thali, the bounding box unavoidably captures surrounding food (such as white rice). Vision Transformers attend to the dominant rice pixels and misclassify the side bowl as rice.

#### Soft Background Attenuation Implementation (`engine/pipeline.py:1280–1292`):
```python
# Dilate food mask by 31x31 ellipse
dilated = cv2.dilate(item_mask_crop, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
bg_mask = ~dilated
mean_rgb = crop[dilated].mean(axis=(0, 1))

# Alpha-blend background with the mean food color
crop[bg_mask] = 0.35 * crop[bg_mask] + 0.65 * mean_rgb
```

$$\text{Pixel}_{\text{new}}(u, v) = (1 - \alpha) \cdot \text{Pixel}_{\text{original}}(u, v) + \alpha \cdot \overline{\text{RGB}}_{\text{food}} \quad (\alpha = 0.65)$$

* **Why not mask background to black $(0, 0, 0)$?** Zeroing pixels creates sharp artificial step-edges. Vision Transformer patch tokenizers react aggressively to high-contrast step-edges, corrupting the feature representation.
* **Blending with mean food color:** Mutes surrounding rice into a soft neutral haze while preserving natural lighting and edge continuity.
* **Heuristics:** $\alpha = 0.65$ and $31\times 31$ kernel are hand-tuned constants.

---

### 4. Two-Tier Classification Hierarchy
1. **Tier 1 (WED 41-Class Gallery):** Standard institutional dishes (steamed rice, sambar, roti, biryani). Threshold calibrated via Leave-One-Out validation.
2. **Tier 2 (Expanded Indian Food Gallery — 115 Dishes):** Fuses visual prototype cosine similarity ($S_{\text{vis}}$) with text prompt similarity ($S_{\text{text}}$):
   $$S_{\text{fused}} = 0.70 \cdot S_{\text{vis}} + 0.30 \cdot S_{\text{text}}$$
   *Admitted if $S_{\text{fused}} \ge 0.58$; otherwise abstains with `dish: None`.*

---

### 5. Domain Shift Alignment (`_align_gallery_domains`)
To correct for the color temperature and lighting gap between studio dataset crops (WED) and handheld smartphone cameras:
* Computes mean shift vector:
  $$\Delta = \mu_{\text{phone}} - \mu_{\text{studio}}$$
* Subtracts $\Delta$ from smartphone query embeddings before computing cosine distance.

---

### 6. Heuristic Guardrails in `classify_dish`
1. **White Rice vs. Vegetable Rice Saturation Gate:** If mean saturation $S < 50$ on bright pixels ($V > 110$), penalizes `vegetable_rice` by $-0.05$ to prevent white rice from being misclassified as turmeric-spiced rice.
2. **Decoy Side Dish Demotion:** If a condiment/decoy (chutney, papad, pickle) has a small lead ($<0.05$) over a staple grain, the staple is prioritized.
3. **Primary Grain Priority:** If a staple dish (`rice_sambar`, `steamed-rice`, `wheat_product`, `biryani`) is within $0.035$ of the top score, it wins the tie-break.

---

## 7. Module 4: 3D Metric Depth & Volumetric Mass Fusion (`S3a`, `S3b`)
*Source files:* `engine/depth.py`, `models/portion_estimator.py`, `models/weight_head.py`, `engine/pipeline.py`

### 1. Metric Depth: Microsoft MoGe-2
* **Model:** `Ruicheng/moge-2-vitl` (MoGe-2 ViT-L backbone).
* **Role:** Predicts dense metric camera-$Z$ depth in meters.
* **Calibration Factor ($k$):** Recalibrates monocular scale drift using the physical ArUco marker:
  $$k = \text{median}\left(\frac{L_{\text{true}}}{L_{\text{est}}}\right), \quad Z_{\text{calibrated}} = k \cdot Z_{\text{raw}}$$

---

### 2. Base Plane Paradox (Where is the Plate Floor?)
A camera looking down cannot see through food to observe the plate bottom. NutriSense implements two base plane strategies:
1. **Boundary Ring Path (`_fit_base_ring`):** Fits an SVD plane to a narrow band ($1.5\%$ width) inside the food perimeter. Rejected if RMS error $> 5.0\text{ mm}$ (fails when food touches a bowl rim rather than a flat plate).
2. **Tabletop Annulus Path (`_fit_base_tabletop_annulus`):** Fits an SVD plane to the tabletop surface in an annular zone **$1.5\text{ cm}$ to $5.5\text{ cm}$ outside the plate boundary**.
   * *Plate Tare Adjustment:* Deducts $3.5\text{ mm}$ standard steel thali thickness:
     $$c_{\text{plate}} = c_{\text{table}} - 0.0035 \cdot \sqrt{a^2 + b^2 + 1}$$

---

### 3. Opaque Liquid Problem: Indian Katori Frustum Model
In liquid dishes (sambar, dal, rasam, curd), the camera only sees the flat top liquid meniscus. To prevent calculating liquid as a paper-thin puddle ($h \approx 3\text{ mm}$), dishes recognized as liquid bowls with diameter $6.0 \le d \le 13.5\text{ cm}$ are modeled as conical frustums:

$$d_{\text{base}} = 0.72 \cdot d_{\text{rim}}, \quad h_{\text{fill}} = 0.36 \cdot d_{\text{rim}}$$

$$V_{\text{frustum}} = \frac{\pi \cdot h_{\text{fill}}}{12} \left(d_{\text{rim}}^2 + d_{\text{rim}} \cdot d_{\text{base}} + d_{\text{base}}^2\right)$$

*If $V_{\text{frustum}} > V_{\text{surface}}$, volume is updated to $V_{\text{frustum}}$ and flagged as `katori_frustum_inferred`.*

---

### 4. Inverse-Variance Precision Fusion with Meta DINOv2 WeightHead
To combine physical 3D geometry with learned visual appearance, NutriSense trains a neural mass head (`WeightHead` in `models/weight_head.py`) over frozen `facebook/dinov2-small`.

The pipeline fuses geometric mass ($g_{\text{geom}}$) and learned mass ($g_{\text{head}}$) using **inverse-variance weighting**:

$$\text{Weight}_{\text{geom}} = \frac{\sigma_{\text{head}}^2}{\sigma_{\text{geom}}^2 + \sigma_{\text{head}}^2}, \quad \text{Weight}_{\text{head}} = 1 - \text{Weight}_{\text{geom}}$$

$$\text{Mass}_{\text{fused}} = \text{Weight}_{\text{geom}} \cdot \text{Mass}_{\text{geom}} + \text{Weight}_{\text{head}} \cdot \text{Mass}_{\text{head}}$$

* Assigned Uncertainties: $\sigma_{\text{geom}} = 0.33$, $\sigma_{\text{head}} = 0.20$ ($w_{\text{geom}} \approx 0.268$, $w_{\text{head}} \approx 0.732$).
* **Divergence Guardrail:** If $g_{\text{geom}} < 0.55 \cdot g_{\text{head}}$ or $g_{\text{geom}} > 2.0 \cdot g_{\text{head}}$, falls back to a fixed blend:
  $$\text{Mass}_{\text{fused}} = 0.35 \cdot \text{Mass}_{\text{geom}} + 0.65 \cdot \text{Mass}_{\text{head}}$$
  and flags `sub_rim_depth_truncated` or `plate_elevation_bias_clamped`.

---

## 8. Module 5: Monte Carlo Uncertainty Engine & Nutritional Compliance (`S4`, `S5`)
*Source files:* `engine/mc.py`, `engine/compliance.py`, `engine/nutrients.py`, `engine/gates.py`, `data/standards.yaml`

### 1. Single-Owner Uncertainty Philosophy
The Monte Carlo Engine (`engine/mc.py`) is the **sole owner of uncertainty intervals**. Upstream vision stages emit point estimates and relative variances ($\sigma_{\text{rel}}$); only the Monte Carlo engine samples distributions and establishes percentiles.

---

### 2. 4,000-Iteration Sampling Architecture
For each admitted plate, $N = 4,000$ draws are evaluated:
1. **Mass Sampling:** $m \sim \text{Lognormal}(m_{\text{point}}, \sigma_{\text{grams\_rel}})$ (strictly prevents negative weights).
2. **Recipe Share Perturbation:** $s_i \sim \text{Lognormal}(s_{i,0}, \sigma_{\text{recipe}})$, normalized to $\sum s_i = 1$.
3. **Nutrient Table Sampling:** $\text{kcal}_{100g}, \text{prot}_{100g} \sim \text{TruncNormal}^+(\mu, \sigma)$ derived from **IFCT 2017** (Indian Food Composition Tables).

---

### 3. Multi-Item Copula Problem: The Comonotonic Sum
When adding calories across multiple items on a single plate (e.g. rice + dal + roti), assuming independence artificially shrinks the interval by $\sqrt{N_{\text{items}}}$ via the Central Limit Theorem.

In reality, all items in one photo share the **same camera distance, scale calibration, table plane tilt, and lighting**.

#### The Comonotonic Sum Implementation (`engine/mc.py:174–186`):
```python
def _comonotonic_sum(item_mcs, key):
    arrays = [np.asarray(m[key], dtype=float) for m in item_mcs]
    return np.sum([np.sort(a) for a in arrays], axis=0)
```
* Sorts each item's 4,000 draws by rank before adding.
* Implements the **Fréchet–Hoeffding Upper Bound** (perfect positive dependence), modeling worst-case shared systematic calibration error without making unverified independence assumptions.

---

### 4. Statutory Compliance Engine: PM POSHAN (Mid-Day Meal)
Audits school lunches against statutory mandates (`data/standards.yaml`):

| Student Category | Class Band | Mandatory Minimum Energy | Mandatory Minimum Protein |
| :--- | :---: | :---: | :---: |
| **Primary** | Classes 1–5 | **$\ge 450\text{ kcal}$** | **$\ge 12.0\text{ g}$** |
| **Upper Primary** | Classes 6–8 | **$\ge 700\text{ kcal}$** | **$\ge 20.0\text{ g}$** |
| **High School (Extension)**| Classes 9–10 | **$\ge 700\text{ kcal}$** *(Karnataka mapped)* | **$\ge 20.0\text{ g}$** |

#### Compliance Probabilities:
$$P_{\text{nutrient}} = \frac{1}{4000} \sum_{i=1}^{4000} \mathbb{I}\left(\text{Sample}_i \ge \text{Mandatory Minimum}\right)$$

---

### 5. Multiplicative Coverage Gate ($C$)
A meal cannot receive a `PASS` verdict without sufficient audit evidence:

$$C = \prod_{i} \text{Factor}_i$$

* No reference card (learned weight): $\times 0.90$.
* No reference card (geometry prior): $\times 0.75$.
* Tabletop base plane prior: $\times 0.95$.
* Degraded image quality: $\times 0.90$.
* Uncalibrated depth scale: $\times 0.85$.

#### Verdict Rules:
* **`PASS`:** All mandatory nutrients $P \ge 0.90$ **AND** Coverage $C \ge 0.85$.
* **`FAIL`:** Any mandatory nutrient $P \le 0.10$ **AND** Coverage $C \ge 0.90$.
* **`BORDERLINE`:** $0.10 < P < 0.90$, or $P \ge 0.90$ but Coverage $C < 0.85$.
* **`cannot_verify`:** Hard gate failure (digital zoom $\ne 1.0$, missing card, unreadable image).

---

## 9. Module 6: API Serving, Wire Contract & Frontend UI (`S6`)
*Source files:* `main.py`, `engine/contract.py`, `engine/meal_coach.py`, `frontend/src/`

### 1. Concurrency & GPU Protection (`main.py`)
Foundation vision models require $>5.5\text{ GB}$ VRAM. Simultaneous inference requests would cause immediate CUDA OOM crashes.
1. **`AnalyzeAdmissionMiddleware`:** Employs a non-blocking `threading.BoundedSemaphore`. Excess requests receive **HTTP 503 ("Retry-After: 1")** before multipart parsing or disk spooling.
2. **`AnalyzeBodySizeMiddleware`:** Enforces streaming body caps (HTTP 413) to prevent denial-of-service via large payload uploads.
3. **`models/inference_lock.py`:** Serializes all GPU forwards within the worker process.
4. **`_oom_guard` Recovery:** If an OOM occurs, purges CUDA cache, records `degradations: ["gpu_oom_retried"]`, and retries once.

---

### 2. Python-Owned Wire Contract (ADR 0001)
The backend returns a strictly typed 19-key JSON contract (`engine/contract.py`):
```json
{
  "verdict": "PASS | BORDERLINE | FAIL | cannot_verify | out_of_scope",
  "reasons": [{"kind": "...", "text": "..."}],
  "failures": [{"kind": "...", "stage": "...", "error": "..."}],
  "lint": {"blur_score": 142.5, "digital_zoom": 1.0, "exif_focal": 26.0},
  "anchor": {"label": "measured", "cm_per_px": 0.0194, "tilt_deg": 18.2},
  "segmentation": {"strategy": "deeplabv3_class_union", "n_items": 3},
  "classification": {"dish": "rice_sambar", "confidence": 0.94, "match_score": 0.88},
  "dish": {"id": "rice_sambar", "display_name": "Rice & Sambar"},
  "portion": {"grams": 383.3, "volume_ml": 450.9, "sigma_grams_rel": 0.12},
  "nutrition": {"kcal": {"mean": 482.1, "p05": 441.2, "p95": 523.0}, "protein_g": {...}},
  "coverage": {"score": 0.9025, "factors": {"base_table_prior": 0.95}},
  "assumptions": ["tabletop tare height 3.5mm assumed"],
  "advisory": {"sodium_salt": {"primary_g": 2}},
  "compliance": {"status": "scored", "rules": "PM_POSHAN_PRIMARY"},
  "model_versions": {"segmenter": "deeplabv3", "classifier": "siglip2", "depth": "moge2"},
  "policy": {"pass_min_coverage": 0.85, "fail_min_coverage": 0.90},
  "path_used": "card_geometry",
  "degradations": [],
  "items": [{"dish": "...", "portion": {"grams": 250.0}, "bbox": [100, 200, 450, 600]}]
}
```
* **Failure Safety:** Pipeline errors return HTTP 200 with `verdict: "cannot_verify"` and a structured `failures[]` block—never an untracked HTTP 500.
* **Path Redaction:** System paths are stripped via regex before transmission.
* **Contract Sync:** Frontend types are compiled from Python dataclasses into TypeScript Zod schemas using `tools/gen_contract_ts.py`.

---

### 3. Grounded AI Meal Coach (`engine/meal_coach.py`)
Powered by local Ollama models (defaulting to the free `beam:cloud` tier):
* **Context Restriction:** The prompt receives only the structured analysis block (food name, portion grams, energy interval). It never receives raw images or unbounded context.
* **Anti-Hallucination Guardrails:** System prompt strictly forbids inventing nutrients, diagnosing medical conditions, or assuming weight-loss goals. Dialogue is hard-capped at 4 turns and 1,200 characters per message.

---

### 4. Frontend Architecture (`frontend/src/`)
Built with **React 19 + TypeScript + Vite**:
* **Zero Heavy Charting Runtimes:** Confidence interval bars and distributions are rendered using lightweight SVG and CSS flexbox rather than heavy graphing libraries.
* **Interactive Mask Overlays (`MealRegionFigure.tsx`):** Users can toggle between the original photo, detected food hulls, and individual item masks.
* **8 Bespoke Design Themes:** Includes high-contrast sunlight themes for cafeteria tablets, alongside OLED Teal, Rosé Dawn, Nord, and Dracula.

---

## 10. Master Model-by-Model Accuracy & Limitations Summary

### Verified Subsystem Accuracies

| Stage & Subsystem | Architecture / Model | Primary Accuracy (%) | Key Error / Overlap Metric | Evaluated Split & Scope |
| :--- | :--- | :---: | :---: | :--- |
| **Stage S1a: Physical Anchor** | 60 mm ArUco 7-ID + Michelson Gate | **100.0%** Detection | Plane RMS: **0.74 mm** (Scale: $\pm 0.8\%$) | 23 Real Captures (Dishes 1–6) |
| **Stage S1b: Implicit Scale Head** | Teacher-Student DINOv2-S Regressor | **77.00%** Scale Accuracy | Scale MAE: **0.00251 cm/px** ($23.00\%$ MAPE) | 6-Fold LODO-CV ($N=23$, Held-Out Dishes) |
| **Stage S2: Semantic Segmentation** | DeepLabV3 (ResNet-50) + SAM 2.1 Hiera | **95.81%** FG Dice / **82.11%** Food IoU | Macro Dice: **89.76%**, Boundary F1: **59.73%** | WED DEV ($108$ views, $21$ plates) |
| **Stage S2b: Primary Food Classifier**| Google SigLIP-2 (ViT-B/16, $\alpha=0.65$) | **82.27%** Top-1 / **96.40%** Top-5 | Macro Recall: **82.12%**, Top-1 Gallery: **81.03%** | WED DEV ($1,218$ food crops, 41 classes) |
| **Stage S2c: Two-Tier Indian Bank** | Fused SigLIP-2 Prototypes + Text Ensembles | **115 Regional Classes** | Fused Score: $0.70 \cdot S_{\text{vis}} + 0.30 \cdot S_{\text{text}} \ge 0.58$ | $1,206$ Bharat/Rajistics Visual Prototypes |
| **Stage S3a: Metric 3D Depth** | MoGe-2 (ViT-L) + Annulus Tabletop Fit | **Sub-millimeter** Plane RMS | Annular Ring $1.5\text{--}5.5\text{ cm}$, Tare $3.5\text{ mm}$ | Monocular Metric Reconstruction |
| **Stage S3b: Mass Estimation Head** | Frozen DINOv2-S + Heteroscedastic MLP | **81.70%** DEV / **80.01%** LOCKED | DEV MAE: **15.03 g**, LOCKED MAE: **14.67 g** | WED DEV ($1,218$ ROIs) & LOCKED ($2,793$ ROIs) |
| **Stage S4/S5: Compliance Engine** | 4,000-draw Comonotonic Monte Carlo | **100.0%** Valid Verdicts | Coverage Gate: $C \ge 0.85$, Seed 1234 | PM POSHAN Primary & Upper-Primary |
| **End-to-End: Primary Overhead Meals** | Full 6-Stage Deterministic Fused Pipeline | **90.58%** Mean Accuracy | MAE: **29.70 g** (MAPE: **9.42%**) | Real Weighed Handheld Plates ($N=6$) |
| **End-to-End: All-View Handheld Meals**| Full 6-Stage Deterministic Fused Pipeline | **69.56%** Mean Accuracy | MAE: **93.94 g** (MAPE: **30.44%**) | All 23 Handheld Captures (up to $65^\circ$ tilt) |
| **Card-Free Mode B (Zero Marker)** | Annulus Reconstruction + LODO Implicit Head | **53.49%** Out-of-Fold Mass Acc | MAE: **153.23 g**, Signed Bias: **-44.40 g** | **80.1% Bias Reduction** (from $-223.52\text{ g}$) |

---

### Real-World Multi-Item Weighed Meals Breakdown (Dishes 1–6)

| Dish Cohort | Menu & Components Tested | Ground-Truth Mass | NutriSense Predicted (Mode A) | Absolute Error | Volumetric Accuracy ($100\% - \|\%\text{Err}\|$) | Card-Free Mode B Prediction | Mode B Accuracy |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dish 6** | Chicken Dum Biryani Plate | **351.0 g** | **358.8 g** | $+7.8\text{ g}$ ($+2.2\%$) | **97.8%** *(Best View: **99.9%**)* | 262.7 g | **74.8%** |
| **Dish 5** | Veg Dum Biryani Plate | **150.0 g** | **151.1 g** | $+1.1\text{ g}$ ($+0.7\%$) | **99.3%** *(Best View: **99.2%**)* | 181.7 g | **78.9%** |
| **Dish 2** | Steamed Rice + Rasam Katori | **338.0 g** | **346.2 g** | $+8.2\text{ g}$ ($+2.4\%$) | **97.6%** *(Best View: **98.1%**)* | 325.9 g | **96.4%** |
| **Dish 3** | Steamed Rice + Chappati / Chutney | **191.0 g** | **165.5 g** | $-25.5\text{ g}$ ($-13.4\%$) | **86.6%** *(Best View: **97.1%**)* | 177.5 g | **92.9%** |
| **Dish 1** | Steamed Rice + Veg Sambar (Multi-Item)| **450.0 g** | **383.3 g** | $-66.7\text{ g}$ ($-14.8\%$) | **85.2%** *(Sambar bowl: **98.8%**)* | 433.1 g | **96.2%** |
| **Dish 4** | Chicken Biryani (Deep Steel Vessel) | **250.0 g** | **209.0 g** | $-41.0\text{ g}$ ($-16.4\%$) | **83.6%** *(Tilted perspective)* | 154.4 g | **61.8%** |
| **Summary** | **Pooled Primary Overhead Benchmark** | — | — | **MAE: 29.70 g** | **90.58% Mean Accuracy** | **Bias: -44.40 g** | **80.1% Bias Cut** |

---

### Audit Reality & Open Scientific Limitations
1. **Transfer Gap to Novel Plating:** While WED development performance is high (15.03g MAE), cross-dataset transfer (such as on GTMensa) experienced high abstention rates, demonstrating that domain generalization across diverse plating styles remains an open challenge.
2. **Interval Calibration:** LOCKED evaluation showed an empirical interval coverage of 82.77% against a nominal 90% confidence target, meaning intervals slightly under-cover under unobserved perspectives.
3. **Card-Free Mode:** Without a physical scale marker, error rates increase to ~30–45% MAPE. The system correctly identifies card-free captures and marks them as estimates rather than issuing unverified statutory PASS verdicts.
