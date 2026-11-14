# NutriSense: Complete Food Classes, Scope Definition & Detection Success Rates

> **Document Purpose**: Formal technical reference for faculty evaluation, project review, and viva-voce examination. This document specifies **(1)** every food class trained and supported in NutriSense, **(2)** which classes are **In-Scope** vs. **Out-of-Scope** across **School Mode (PM POSHAN Audit)** and **General Mode (WHO/FAO Dietary Tracking)**, and **(3)** the empirical **detection, segmentation, classification, and portion-weight accuracy rates** validated on locked test benchmarks and real weighed plates.

---

## 1. Executive Summary: Will the Project Detect These Classes & At What Success Rate?

**Yes.** NutriSense uses a multi-stage computer vision and 3D physical-neural architecture that detects the calibration marker, segments every food item on the plate, classifies the food across a **two-tier recognition hierarchy (41 core supervised WED thali classes + 115 extended Indian regional dishes)**, and estimates portion weight (grams), energy (kcal), and protein (g) with calibrated 90% uncertainty intervals.

### Table 1.1 — Overall Pipeline Detection, Classification & Portion Accuracy Summary

| Pipeline Stage | Model / Method | Evaluation Benchmark | Success Rate / Accuracy | Error / Complementary Metric |
| :--- | :--- | :--- | :--- | :--- |
| **1. Fiducial Scale Detection** | OpenCV ArUco (`DICT_4X4_50`, $5.0 \times 5.0\text{ cm}$) + Hough Fallback | 23 Real Pilot Captures & 248 Locked Test Views | **100.0% (23/23)** real pilot<br>**99.6% (247/248)** locked WED | $\pm 0.3\text{ mm/px}$ spatial scale precision |
| **2. Foreground Food Detection** | SAM 2.1 (`hiera_small`) + DeepLabV3 (`WED-42`) + GrabCut | 248 Locked Test Views (2,793 food instances) | **95.81% Dice Similarity**<br>**91.96% IoU** | Separates food regions from steel thali & background |
| **3. Multi-Item Food Segmentation** | 42-Class DeepLabV3 (`data/wed_seg_deeplabv3.pt`) | 248 Locked Test Views across 41 food classes | **89.76% Macro Food Dice**<br>**82.11% Macro Food IoU** | Pixel-level boundary delineation per dish compartment |
| **4. 41-Way Food Classification** | Google SigLIP-2 (`patch16-224`) Gallery + MLP Hybrid | 1,218 Cropped Food ROIs across 21 Held-Out Thali Plates | **82.27% Top-1 Accuracy** (Hybrid)<br>**96.40% Top-5 Accuracy** | **81.03% Top-1** (Pure Prototype Gallery)<br>**100.0% (6/6)** on primary school menu plates |
| **5. Per-Item Portion Weight (Locked Test)** | DINOv2-S `WeightHead` + 3D Depth Anything V2 Fusion | 248 Locked Test Views (2,793 weighed food ROIs) | **80.01% Portion Accuracy** (Locked)<br>**81.70% Portion Accuracy** (Dev) | **14.67 g MAE** (95% CI: $[13.97, 15.40]\text{ g}$)<br>**88.69%** empirical 90%-interval coverage |
| **6. End-to-End Real Weighed Plates (Top-Down)** | Full 5-Stage Pipeline on Physical Kitchen Scale Plates | Dishes 1–6 Primary Captures (140 g – 522 g plates) | **90.58% Portion Accuracy** | **9.42% MAPE** / **29.70 g MAE** across full meals |
| **7. End-to-End Multi-Angle Stress Test** | Full Pipeline across $0^\circ\text{–}45^\circ$ Oblique Angles | All 23 Real Pilot Photographs (Dishes 1–6) | **86.30% Portion Accuracy**<br>**100.0% (23/23) Pipeline Completion** | **13.70% MAPE** / **42.63 g MAE** (includes $45^\circ$ tilt stress views) |

---

## 2. Scope Architecture: What is In-Scope vs. Out-of-Scope?

NutriSense operates in **two distinct modes** selectable in the user interface (`School Mode` and `General Mode`). Scope is strictly governed so that statutory government audits never issue false compliance approvals on off-menu foods, while general dietary users can track any Indian meal.

### Table 2.1 — Scope Matrix Across Operational Modes

| Food Category / Tier | Number of Classes | Status in **School Mode** (PM POSHAN Audit) | Status in **General Mode** (WHO/FAO Tracking) | System Action & Verdict Behavior |
| :--- | :---: | :--- | :--- | :--- |
| **Tier 1A: Official Karnataka PM POSHAN Menu Dishes** (`rice_sambar`, `vegetable_rice`, `bisibelebath`, `wheat_product` + 7 aliases & 5 core WED slots) | **4 Menu Dishes** (5 Core WED Classes + 7 Context Items) | **IN-SCOPE (Primary Statutory Audit)** | **IN-SCOPE (Full Tracking)** | Detects, segments, weighs (g), computes kcal & protein, and issues definitive **`PASS` / `BORDERLINE` / `FAIL`** verdict against PM POSHAN norms (450 kcal / 12g prot for Primary; 700 kcal / 20g prot for Upper Primary). |
| **Tier 1B: Trained WED Indian Thali Benchmark Classes** (Biryanis, 8 Dals/Soups, 14 Veg Curries/Poriyals, 8 Dairy/Sides, 4 Fruits) | **36 Additional Trained WED Classes** (41 Total in Tier 1) | **RECOGNIZED (Weighed & Logged; Flagged `off_menu_dish` if served alone)** | **IN-SCOPE (Full Supervised 3D + Neural Weight Estimation)** | Full DeepLabV3 segmentation + SigLIP-2 classification + DINOv2-S `WeightHead` gram & macro estimation. In School Mode, if served *without* an official menu dish, verdict is `cannot_verify` (`off_menu_dish`) so schools cannot pass audit with non-menu items. |
| **Tier 2: Expanded Regional Indian Food Gallery** (`data/indian_food_expanded_gallery.npz` + `indb_ifct_nutrition_master.json`) | **115 Regional Indian Dishes** (74 unique beyond Tier 1) | **RECOGNIZED (Flagged `off_menu_dish` in School Audit)** | **IN-SCOPE (Zero-Shot Visual + Multilingual Text Prototype Fusion)** | Activated when Tier-1 cosine similarity $< 0.80$ and fused similarity $0.70 S_{\text{vis}} + 0.30 S_{\text{text}} \ge 0.58$. Uses 3D geometric volume + ICMR-NIN IFCT 2017 / INDB density & macro priors. |
| **Tier 3: Out-of-Scope Items** (Non-Indian Western fast food, packaged wrappers, non-food objects, uncalibrated/zoomed images) | **Unbounded (Abstention Guarded)** | **OUT-OF-SCOPE (Safe Abstention)** | **OUT-OF-SCOPE (Safe Abstention)** | Rejected when similarity $< 0.58$ or quality gates fail (`digital_zoom > 1.0`, `blur`, `tilt > 45°`). Returns `cannot_verify` / `unverified` with explicit audit reason instead of guessing. |

---

## 3. Tier 1A: Official Karnataka PM POSHAN School Menu Classes (Statutory Audit Scope)

Under the **Pradhan Mantri Poshan Shakti Nirman (PM POSHAN)** guidelines for Karnataka government and government-aided schools, four core cooked meals form the weekly rotational menu (`data/menu.yaml`).

### Table 3.1 — The 4 Official School Menu Dishes & Their Real-World Pilot Validation Accuracy

| Menu ID | Official Dish Name | Accepted Menu Aliases | Scheduled Days | Mapped WED-41 Class(es) | Energy & Protein Density (per 100g) | Real Pilot Ground Truth vs. Predicted (Primary View) | Real Pilot Portion Success Rate |
| :--- | :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| `rice_sambar` | **Rice & Sambar** | `pepper_rasam_rice`, `tomato_rasam_rice` | Mon – Thu | `steamed-rice` (0.75 g/ml) + `sambar` (1.03 g/ml) | Rice: 130 kcal, 2.7g prot<br>Sambar: 65 kcal, 3.3g prot | **Dish 2**: 446.0 g GT $\rightarrow$ **470.5 g** Pred<br>**Dish 4**: 522.0 g GT $\rightarrow$ **486.2 g** Pred | **94.51%** (Dish 2)<br>**93.14%** (Dish 4) |
| `vegetable_rice` | **Vegetable Rice / Veg Pulao** | `veg_rice` | Mon – Sat | `veg-pulao` (0.85 g/ml) | 145 kcal, 3.5g prot | **Dish 1**: 298.0 g GT $\rightarrow$ **304.6 g** Pred<br>**Dish 5**: 140.0 g GT $\rightarrow$ **141.2 g** Pred | **97.79%** (Dish 1)<br>**99.14%** (Dish 5) |
| `bisibelebath` | **Bisi Bele Bath** | `bisi_bele_bath` | Friday | `bisi-bele-bath` (0.90 g/ml) | 130 kcal, 4.2g prot | **Dish 3**: 339.0 g GT $\rightarrow$ **291.7 g** Pred<br>*(WED Locked Test MAE: **4.73 g**)* | **86.05%** (Real Pilot)<br>**100.0%** Clf Acc |
| `wheat_product` | **Wheat Product (Roti / Chapati / Phulka)** | `roti`, `chapati`, `pulka` | Saturday | `phulka` (0.65 g/ml) + side curry/dal | 297 kcal, 9.6g prot | **Dish 6**: 284.0 g GT $\rightarrow$ **206.9 g** Pred<br>*(WED Locked Test MAE: **15.79 g**)* | **72.85%** (Real Pilot)<br>**94.0%** Clf Acc |

> **Context Side Items (`data/menu.yaml` `generics`)**: In addition to the 4 main dishes above, School Mode natively accounts for 7 statutory side/context items when present on the plate: **`curd`** (60 kcal, 3.1g prot/100g), **`buttermilk`** (18 kcal, 0.9g prot/100g), **`banana`** (89 kcal, 1.1g prot/100g), **`egg`** (155 kcal, 12.6g prot/100g), **`sambar`** (65 kcal, 3.3g prot/100g), **`chutney`** (155 kcal, 3.2g prot/100g), and **`pickle`** (182 kcal, 1.5g prot/100g).

---

## 4. Complete Master Table of the 41 Core Trained Food Classes (Tier 1 — WED Benchmark)

Every class below was trained end-to-end across:
1. **42-Class DeepLabV3 Semantic Segmenter** (`data/wed_seg_deeplabv3.pt`) on 1,146 training views.
2. **Google SigLIP-2 (`google/siglip2-base-patch16-224`) Multi-Prototype Visual Gallery & Hybrid Linear Probe** (`data/food_gallery.npz`, `data/food_classifier_mlp.pt`).
3. **DINOv2-S (`facebook/dinov2-small`) Heteroscedastic `WeightHead`** (`data/weight_head.pt`) with calibrated per-class uncertainty (`data/weight_head_sigma.yaml`), evaluated on **248 locked test views (2,793 weighed food instances)**.

### A. Official PM POSHAN School Menu Core Components (5 Classes — Full Compliance Verdicts in School Mode)

| # | Trained Class Key (`WED-41`) | Human-Readable Dish Name | Category | Density ($\text{g/cm}^3$) | Nutrition per 100g (kcal / prot) | SigLIP-2 Clf Success Rate (Best / Gallery / Hybrid) | Locked Test Portion MAE (g) | Calibrated $\sigma_g$ / $\sigma_{\text{rel}}$ |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | `steamed-rice` | **Steamed White Rice** | Rice Staple | 0.75 | 130 kcal / 2.7g | **94.4%** (81.5% / 94.4%) | **28.36 g** | 39.5g (22%) |
| 2 | `sambar` | **South Indian Lentil Sambar** | Lentil Stew | 1.03 | 65 kcal / 3.3g | **85.4%** (64.6% / 85.4%) | **12.71 g** | 28.0g (18%) |
| 3 | `veg-pulao` | **Vegetable Rice / Veg Pulao** | Mixed Rice | 0.85 | 145 kcal / 3.5g | **95.7%** (95.7% / 78.3%) | **24.82 g** | 12.4g (16%) |
| 4 | `bisi-bele-bath` | **Karnataka Bisi Bele Bath** | Rice-Lentil Dish | 0.90 | 130 kcal / 4.2g | **100.0%** (100.0% / 100.0%) | **4.73 g** | 3.3g (2%) |
| 5 | `phulka` | **Whole-Wheat Phulka / Chapati / Roti** | Flatbread | 0.65 | 297 kcal / 9.6g | **94.0%** (94.0% / 92.5%) | **15.79 g** | 19.4g (38%) |

### B. Rice Specialties & Biryanis (2 Classes)

| # | Trained Class Key (`WED-41`) | Human-Readable Dish Name | Category | Density ($\text{g/cm}^3$) | Nutrition per 100g (kcal / prot) | SigLIP-2 Clf Success Rate (Best / Gallery / Hybrid) | Locked Test Portion MAE (g) | Calibrated $\sigma_g$ / $\sigma_{\text{rel}}$ |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 6 | `veg-dum-briyani` | **Vegetable Dum Biryani** | Spiced Rice | 0.85 | 158 kcal / 3.8g | **93.3%** (60.0% / 93.3%) | **44.15 g** | 21.3g (23%) |
| 7 | `chicken-dum-biryani` | **Chicken Dum Biryani** | Spiced Rice & Meat | 0.85 | 185 kcal / 9.2g | **86.7%** (86.7% / 60.0%) | **21.28 g** | 14.4g (12%) |

### C. Lentil Dals, Gravies & Soups (8 Classes)

| # | Trained Class Key (`WED-41`) | Human-Readable Dish Name | Category | Density ($\text{g/cm}^3$) | Nutrition per 100g (kcal / prot) | SigLIP-2 Clf Success Rate (Best / Gallery / Hybrid) | Locked Test Portion MAE (g) | Calibrated $\sigma_g$ / $\sigma_{\text{rel}}$ |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 8 | `masoor-dal` | **Masoor Dal (Red Lentil)** | Lentil Gravy | 1.00 | 112 kcal / 6.8g | Trained (Katori / Seg Slot) | **12.12 g** | 10.0g (30%) |
| 9 | `muddha-pappu` | **Muddha Pappu (Plain Toor Dal)** | Thick Lentil | 1.00 | 128 kcal / 7.4g | **80.0%** (80.0% / 70.0%) | **9.71 g** | 7.7g (8%) |
| 10 | `tomato-pappu` | **Tomato Pappu (Tomato Dal)** | Lentil Gravy | 1.00 | 108 kcal / 5.9g | **52.0%** (52.0% / 52.0%) | **18.20 g** | 22.5g (14%) |
| 11 | `leaf-dal` | **Leafy Greens Dal (Palak Pappu)** | Spinach Lentil | 1.00 | 105 kcal / 6.1g | **55.6%** (55.6% / 33.3%) | **17.79 g** | 9.2g (13%) |
| 12 | `non-spicy-dal` | **Mild Yellow Dal** | Lentil Gravy | 1.00 | 104 kcal / 5.8g | **61.3%** (49.3% / 61.3%) | **20.48 g** | 27.3g (20%) |
| 13 | `rajma` | **Rajma Masala (Kidney Bean Curry)** | Bean Curry | 1.00 | 140 kcal / 6.9g | **87.0%** (69.6% / 87.0%) | **24.36 g** | 14.3g (16%) |
| 14 | `rasam` | **South Indian Pepper-Tomato Rasam** | Clear Soup | 1.00 | 35 kcal / 1.1g | Trained (Katori / Seg Slot) | **6.66 g** | 10.0g (30%) |
| 15 | `pachi-pulusu` | **Pachi Pulusu (Raw Tamarind Soup)** | Spiced Broth | 1.00 | 42 kcal / 1.2g | **80.0%** (65.7% / 80.0%) | **12.22 g** | 14.6g (8%) |

### D. Cooked Vegetable Subzis, Poriyals & Curries (14 Classes)

| # | Trained Class Key (`WED-41`) | Human-Readable Dish Name | Category | Density ($\text{g/cm}^3$) | Nutrition per 100g (kcal / prot) | SigLIP-2 Clf Success Rate (Best / Gallery / Hybrid) | Locked Test Portion MAE (g) | Calibrated $\sigma_g$ / $\sigma_{\text{rel}}$ |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 16 | `aloo-capsicum` | **Aloo Capsicum (Potato & Bell Pepper)** | Veg Stir-Fry | 0.90 | 118 kcal / 2.1g | **86.7%** (86.7% / 73.3%) | **10.98 g** | 5.5g (7%) |
| 17 | `aloo-curry` | **Aloo Curry (Spiced Potato Gravy)** | Veg Gravy | 0.95 | 112 kcal / 1.9g | **86.7%** (86.7% / 73.3%) | **37.70 g** | 13.7g (13%) |
| 18 | `aloo-fry` | **Aloo Fry (Crispy Spiced Potato)** | Veg Fry | 0.90 | 148 kcal / 2.3g | **88.9%** (66.7% / 88.9%) | **9.83 g** | 7.6g (13%) |
| 19 | `beans-curry` | **French Beans Curry / Poriyal** | Veg Stir-Fry | 0.95 | 88 kcal / 2.6g | **94.3%** (94.3% / 88.6%) | **16.93 g** | 83.0g (93%) |
| 20 | `beetroot-kobari` | **Beetroot Kobari (Beetroot Coconut Fry)** | Veg Stir-Fry | 0.90 | 96 kcal / 2.0g | **82.6%** (82.6% / 73.9%) | **18.26 g** | 23.6g (31%) |
| 21 | `beetroot-poriyal` | **Beetroot Poriyal** | Veg Stir-Fry | 0.90 | 86 kcal / 1.8g | **100.0%** (100.0% / 84.6%) | **9.42 g** | 5.4g (11%) |
| 22 | `Bottle-gourd-curry` | **Bottle Gourd (Lauki / Sorekai) Curry** | Veg Gravy | 0.95 | 68 kcal / 1.4g | Trained (Katori / Seg Slot) | **13.35 g** | 10.0g (30%) |
| 23 | `cabbage-dry` | **Cabbage Dry Subzi / Palya** | Veg Stir-Fry | 0.90 | 78 kcal / 1.7g | **82.6%** (82.6% / 69.6%) | **18.20 g** | 13.9g (25%) |
| 24 | `channa-brinjal` | **Channa & Brinjal Curry** | Veg Curry | 0.95 | 122 kcal / 4.8g | **80.0%** (80.0% / 76.0%) | **15.67 g** | 32.3g (22%) |
| 25 | `dondakaya-fry` | **Dondakaya (Ivy Gourd / Tindora) Fry** | Veg Fry | 0.90 | 94 kcal / 1.6g | **80.0%** (80.0% / 50.0%) | **7.25 g** | 3.5g (10%) |
| 26 | `kakarakaya-fry` | **Kakarakaya (Bitter Gourd / Karela) Fry** | Veg Fry | 0.90 | 115 kcal / 2.2g | **70.0%** (70.0% / 40.0%) | **3.16 g** | 3.3g (20%) |
| 27 | `kofta-curry` | **Vegetable Kofta Curry** | Dumpling Gravy | 0.95 | 165 kcal / 4.1g | **91.2%** (91.2% / 88.2%) | **17.38 g** | 16.5g (15%) |
| 28 | `mirchi-ka-salan` | **Hyderabadi Mirchi ka Salan** | Spiced Gravy | 0.95 | 152 kcal / 4.5g | **100.0%** (100.0% / 73.3%) | **9.82 g** | 16.2g (12%) |
| 29 | `non-spicy-curry` | **Mild Mixed Vegetable Curry** | Veg Gravy | 0.95 | 98 kcal / 2.4g | **69.7%** (69.7% / 66.7%) | **19.44 g** | 26.1g (27%) |

### E. Dairy, Condiments, Accompaniments & Desserts (8 Classes)

| # | Trained Class Key (`WED-41`) | Human-Readable Dish Name | Category | Density ($\text{g/cm}^3$) | Nutrition per 100g (kcal / prot) | SigLIP-2 Clf Success Rate (Best / Gallery / Hybrid) | Locked Test Portion MAE (g) | Calibrated $\sigma_g$ / $\sigma_{\text{rel}}$ |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 30 | `curd` | **Plain Curd / Dahi (Yogurt)** | Dairy Bowl | 1.03 | 60 kcal / 3.1g | **100.0%** (100.0% / 99.1%) | **9.67 g** | 12.3g (7%) |
| 31 | `raita` | **Vegetable Raita (Spiced Yogurt)** | Dairy Bowl | 0.98 | 56 kcal / 2.7g | **100.0%** (100.0% / 93.3%) | **2.80 g** | 3.5g (2%) |
| 32 | `chutney` | **South Indian Chutney** | Condiment | 1.00 | 155 kcal / 3.2g | **88.9%** (77.8% / 88.9%) | **5.21 g** | 4.4g (29%) |
| 33 | `mango-pickle` | **Indian Mango Pickle (Avakaya)** | Condiment | 1.00 | 182 kcal / 1.5g | **87.9%** (87.9% / 87.9%) | **2.06 g** | 4.4g (21%) |
| 34 | `papad` | **Roasted / Fried Urad Papad** | Thin Crisp | 0.40 | 328 kcal / 18.5g | **79.0%** (79.0% / 62.9%) | **2.19 g** | 2.1g (24%) |
| 35 | `boondi` | **Spiced Gram-Flour Boondi** | Granular Crisp | 0.40 | 485 kcal / 11.2g | **85.7%** (85.7% / 57.1%) | **2.86 g** | 2.9g (22%) |
| 36 | `salad` | **Fresh Sliced Salad (Cucumber/Carrot/Onion)** | Raw Vegetable | 0.50 | 28 kcal / 0.9g | **86.5%** (70.2% / 86.5%) | **12.14 g** | 10.2g (26%) |
| 37 | `payasam` | **South Indian Payasam / Kheer** | Sweet Bowl | 1.05 | 142 kcal / 3.6g | **100.0%** (100.0% / 100.0%) | **7.71 g** | 10.0g (9%) |

### F. Fresh Fruits Served on Thali Plates (4 Classes)

| # | Trained Class Key (`WED-41`) | Human-Readable Dish Name | Category | Density ($\text{g/cm}^3$) | Nutrition per 100g (kcal / prot) | SigLIP-2 Clf Success Rate (Best / Gallery / Hybrid) | Locked Test Portion MAE (g) | Calibrated $\sigma_g$ / $\sigma_{\text{rel}}$ |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 38 | `Banana` | **Ripe Banana** | Whole Fruit | 0.94 | 89 kcal / 1.1g | **95.0%** (95.0% / 95.0%) | **5.80 g** | 6.3g (6%) |
| 39 | `Papaya` | **Sliced Ripe Papaya** | Cut Fruit | 0.95 | 43 kcal / 0.5g | **95.0%** (95.0% / 85.0%) | **10.58 g** | 34.9g (43%) |
| 40 | `Watermelon` | **Sliced Watermelon** | Cut Fruit | 0.92 | 30 kcal / 0.6g | **97.2%** (97.2% / 94.4%) | **27.13 g** | 22.2g (26%) |
| 41 | `Muskmelon` | **Sliced Muskmelon (Cantaloupe)** | Cut Fruit | 0.93 | 34 kcal / 0.8g | **87.5%** (87.5% / 62.5%) | **17.66 g** | 13.2g (15%) |

---

## 5. Tier 2: The 115 Expanded Regional Indian Dishes (`indb_ifct_nutrition_master.json`)

To ensure that **General Mode** users and canteen auditors can photograph South Indian tiffins (Dosas, Idlis, Vadas, Pongal, Upma, Rottis), North Indian breads & paneer gravies, street foods, and traditional sweets beyond the 41 WED thali classes, NutriSense includes a **Tier-2 Expanded Indian Food Gallery (`data/indian_food_expanded_gallery.npz`)** containing **1,206 SigLIP-2 visual prototypes** and **multilingual text embeddings (English, Kannada, Tamil, Telugu, Hindi)** across **115 Indian dishes**, paired with authoritative nutritional macros from **ICMR-NIN IFCT 2017 & INDB (`data/indb_ifct_nutrition_master.json`)**.

- **How Tier-2 Detection Works**: When a segmented food region's Tier-1 cosine similarity is below `0.80`, the classifier queries the 115-dish Tier-2 gallery using a fused score $S_{\text{fused}} = 0.70 \cdot S_{\text{visual}} + 0.30 \cdot S_{\text{text}}$. If $S_{\text{fused}} \ge 0.58$, the dish is recognized and its portion weight is computed by combining **3D Depth Anything V2 + ArUco metric volume integration** with the dish's **geometry class (`flatbread`, `granular_mound`, `liquid_bowl`, `solid_piece`, `semi_solid`)**, physical bulk density ($\text{g/cm}^3$), and empirical serving prior (`mean_g`, `std_g`).

### Table 5.1 — Complete List of 115 Indian Dishes in the Tier-2 Master Database

| # | Dish ID | Dish Name | Kannada Alias (`kn`) | Geometry Class | Density ($\text{g/cm}^3$) | Standard Serving Prior | Energy (kcal/100g) | Protein (g/100g) | Carbs / Fat (g/100g) |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | `akki_rotti` | **Akki Rotti (Karnataka Rice Bread)** | ಅಕ್ಕಿ ರೊಟ್ಟಿ | `flatbread` | 0.55 | $85 \pm 19\text{ g}$ | 264.0 | 3.49 | 24.2g / 16.9g |
| 2 | `aloo_bonda` | **Aloo Bonda (Batata Vada)** | ಆಲೂ ಬೋಂಡ | `fried_snack` | 0.62 | $179 \pm 39\text{ g}$ | 632.8 | 1.09 | 4.5g / 67.8g |
| 3 | `aloo_gobi` | **Aloo Gobi (Potato & Cauliflower)** | ಆಲೂ ಗೋಬಿ | `curry` | 0.95 | $176 \pm 39\text{ g}$ | 106.2 | 1.90 | 6.0g / 8.1g |
| 4 | `aloo_matar` | **Aloo Matar (Potato & Green Peas)** | ಆಲೂ ಮಟರ್ | `curry` | 0.95 | $89 \pm 20\text{ g}$ | 164.9 | 4.60 | 25.2g / 5.4g |
| 5 | `aloo_paratha` | **Aloo Paratha (Stuffed Potato Flatbread)** | ಆಲೂ ಪರೋಟ | `flatbread` | 0.55 | $93 \pm 20\text{ g}$ | 205.0 | 3.70 | 23.9g / 10.2g |
| 6 | `appam` | **Appam (Hoppers)** | ಆಪ್ಪಂ | `flatbread` | 0.55 | $153 \pm 34\text{ g}$ | 267.7 | 3.12 | 13.3g / 22.6g |
| 7 | `avial` | **Kerala Avial (Mixed Vegetables in Coconut Curd)** | ಅವಿಯಲ್ | `thick_gravy` | 0.98 | $335 \pm 74\text{ g}$ | 124.6 | 2.46 | 8.5g / 8.9g |
| 8 | `badam_halwa` | **Almond Badam Halwa** | ಬಾದಾಮಿ ಹಲ್ವಾ | `sweet` | 1.05 | $160 \pm 35\text{ g}$ | 225.7 | 2.16 | 24.7g / 13.4g |
| 9 | `baingan_bharta` | **Baingan Bharta (Smoky Roasted Eggplant)** | ಬದನೆಕಾಯಿ ಗೊಜ್ಜು | `thick_gravy` | 0.98 | $326 \pm 72\text{ g}$ | 65.1 | 1.38 | 4.4g / 4.5g |
| 10 | `beans_poriyal` | **Beans Poriyal (Green Beans Palya)** | ಬೀನ್ಸ್ ಪಲ್ಯ | `curry` | 0.95 | $97 \pm 21\text{ g}$ | 94.3 | 2.41 | 6.0g / 6.6g |
| 11 | `beetroot_poriyal` | **Beetroot Poriyal (Beetroot Palya)** | ಬೀಟ್ರೂಟ್ ಪಲ್ಯ | `curry` | 0.95 | $103 \pm 23\text{ g}$ | 527.7 | 1.91 | 12.3g / 52.2g |
| 12 | `benne_dosa` | **Benne Dosa (Butter Dosa)** | ಬೆಣ್ಣೆ ದೋಸೆ | `flatbread` | 0.55 | $210 \pm 46\text{ g}$ | 164.6 | 3.29 | 19.6g / 7.8g |
| 13 | `bhatura` | **Chole Bhatura Bread** | ಭಟೂರ | `flatbread` | 0.55 | $146 \pm 32\text{ g}$ | 793.2 | 1.63 | 10.7g / 82.6g |
| 14 | `bhel_puri` | **Bhel Puri (Chaat)** | ಬೇಲ್ ಪುರಿ | `snack_item` | 0.85 | $701 \pm 154\text{ g}$ | 509.9 | 3.52 | 16.5g / 47.9g |
| 15 | `bhindi_masala` | **Bhindi Masala (Okra Stir-Fry)** | ಬೆಂಡೆಕಾಯಿ ಪಲ್ಯ | `curry` | 0.95 | $166 \pm 37\text{ g}$ | 110.8 | 1.83 | 4.5g / 9.3g |
| 16 | `bisi_bele_bath` | **Bisi Bele Bath** | ಬಿಸಿ ಬೇಳೆ ಬಾತ್ | `grain_mound` | 0.78 | $91 \pm 20\text{ g}$ | 598.8 | 2.35 | 13.8g / 59.1g |
| 17 | `boondi_raita` | **Crispy Boondi Raita** | ಬೂಂದಿ ಮೊಸರು ಬಜ್ಜಿ | `thick_gravy` | 0.98 | $329 \pm 72\text{ g}$ | 687.7 | 2.19 | 4.0g / 73.8g |
| 18 | `butter_naan` | **Butter Naan** | ಬಟರ್ ನಾನ್ | `flatbread` | 0.55 | $53 \pm 12\text{ g}$ | 286.4 | 8.05 | 51.8g / 5.0g |
| 19 | `button_idli` | **Mini Ghee Sambar Idli** | ಮಿನಿ ತುಪ್ಪ ಸಾಂಬಾರ್ ಇಡ್ಲಿ | `steamed_cake` | 0.68 | $25 \pm 6\text{ g}$ | 137.5 | 4.64 | 28.2g / 0.3g |
| 20 | `cabbage_poriyal` | **Cabbage Poriyal (Cabbage Palya)** | ಎಲೆಕೋಸು ಪಲ್ಯ | `curry` | 0.95 | $466 \pm 102\text{ g}$ | 484.3 | 5.21 | 1.4g / 56.6g |
| 21 | `carrot_beans_palya` | **Carrot Beans Palya** | ಕ್ಯಾರೆಟ್ ಬೀನ್ಸ್ ಪಲ್ಯ | `curry` | 0.95 | $97 \pm 21\text{ g}$ | 214.1 | 5.30 | 29.1g / 9.1g |
| 22 | `chana_masala` | **Chana Masala (Spiced Chickpeas)** | ಚನ್ನಾ ಮಸಾಲ | `thick_gravy` | 0.98 | $358 \pm 79\text{ g}$ | 173.4 | 4.88 | 27.6g / 4.8g |
| 23 | `chapati` | **Chapati (Phulka/Roti)** | ಚಪಾತಿ | `flatbread` | 0.55 | $36 \pm 8\text{ g}$ | 202.3 | 5.88 | 35.6g / 3.6g |
| 24 | `chole_masala` | **Chole Masala (Amritsari Chole)** | ಕಡಲೆ ಕಾಳು ಮಸಾಲೆ | `thick_gravy` | 0.98 | $210 \pm 46\text{ g}$ | 164.6 | 3.29 | 19.6g / 7.8g |
| 25 | `coconut_chutney` | **Fresh White Coconut Chutney** | ಕಾಯಿ ಚಟ್ನಿ | `accompaniment` | 0.85 | $25 \pm 6\text{ g}$ | 265.9 | 3.59 | 8.3g / 25.0g |
| 26 | `cucumber_raita` | **Cucumber Curd Raita** | ಸೌತೆಕಾಯಿ ಮೊಸರು ಬಜ್ಜಿ | `thick_gravy` | 0.98 | $153 \pm 34\text{ g}$ | 59.1 | 4.04 | 6.3g / 2.1g |
| 27 | `curd_rice` | **Curd Rice (Mosaranna)** | ಮೊಸರನ್ನ | `grain_mound` | 0.78 | $216 \pm 48\text{ g}$ | 195.7 | 5.75 | 32.9g / 4.3g |
| 28 | `dabeli` | **Kutchi Dabeli** | ದಾಬೇಲಿ | `fried_snack` | 0.62 | $150 \pm 33\text{ g}$ | 165.0 | 4.50 | 26.0g / 5.0g |
| 29 | `dahi_puri` | **Dahi Puri (Sweet Curd Chaat)** | ದಹಿ ಪುರಿ | `snack_item` | 0.85 | $216 \pm 48\text{ g}$ | 195.7 | 5.75 | 32.9g / 4.3g |
| 30 | `dal_fry` | **Dal Fry** | ದಾಲ್ ಫ್ರೈ | `thick_gravy` | 0.98 | $403 \pm 89\text{ g}$ | 81.6 | 2.64 | 8.9g / 4.1g |
| 31 | `dal_makhani` | **Dal Makhani (Black Lentils)** | ದಾಲ್ ಮಖನಿ | `thick_gravy` | 0.98 | $353 \pm 78\text{ g}$ | 74.0 | 3.32 | 8.0g / 3.1g |
| 32 | `dal_tadka` | **Dal Tadka (Yellow Dal)** | ಬೇಳೆ ಸಾರು | `thick_gravy` | 0.98 | $226 \pm 50\text{ g}$ | 63.4 | 3.23 | 6.8g / 2.5g |
| 33 | `dhokla` | **Khaman Dhokla** | ಧೋಕ್ಲಾ | `steamed_cake` | 0.68 | $119 \pm 26\text{ g}$ | 54.7 | 1.92 | 5.4g / 2.8g |
| 34 | `dum_aloo` | **Kashmiri Dum Aloo** | ದಮ್ ಆಲೂ | `thick_gravy` | 0.98 | $671 \pm 148\text{ g}$ | 682.3 | 0.70 | 3.3g / 74.0g |
| 35 | `fried_rice` | **Vegetable Fried Rice** | ಫ್ರೈಡ್ ರೈಸ್ | `grain_mound` | 0.78 | $351 \pm 77\text{ g}$ | 120.6 | 4.05 | 13.4g / 5.4g |
| 36 | `gajar_halwa` | **Gajar Ka Halwa (Carrot Pudding)** | ಕ್ಯಾರೆಟ್ ಹಲ್ವಾ | `sweet` | 1.05 | $168 \pm 37\text{ g}$ | 172.6 | 3.11 | 18.5g / 9.7g |
| 37 | `garlic_naan` | **Garlic Naan** | ಗಾರ್ಲಿಕ್ ನಾನ್ | `flatbread` | 0.55 | $53 \pm 12\text{ g}$ | 286.4 | 8.05 | 51.8g / 5.0g |
| 38 | `ghee_rice` | **Neychoru (Ghee Rice)** | ತುಪ್ಪದನ್ನ | `grain_mound` | 0.78 | $278 \pm 61\text{ g}$ | 112.4 | 3.62 | 15.6g / 4.0g |
| 39 | `ghee_roast_dosa` | **Ghee Roast Dosa** | ತುಪ್ಪದ ರೋಸ್ಟ್ ದೋಸೆ | `flatbread` | 0.55 | $210 \pm 46\text{ g}$ | 164.6 | 3.29 | 19.6g / 7.8g |
| 40 | `gobi_paratha` | **Gobi Paratha (Cauliflower Paratha)** | ಗೋಬಿ ಪರೋಟ | `flatbread` | 0.55 | $102 \pm 22\text{ g}$ | 178.1 | 3.73 | 18.8g / 9.5g |
| 41 | `gulab_jamun` | **Gulab Jamun (Rose Syrup Dumplings)** | ಗುಲಾಬ್ ಜಾಮೂನ್ | `sweet` | 1.05 | $157 \pm 34\text{ g}$ | 586.1 | 2.03 | 26.1g / 53.2g |
| 42 | `idli` | **Steamed Idli** | ಇಡ್ಲಿ | `steamed_cake` | 0.68 | $25 \pm 6\text{ g}$ | 137.5 | 4.64 | 28.2g / 0.3g |
| 43 | `jalebi` | **Crispy Golden Jalebi** | ಜಿಲೇಬಿ | `sweet` | 1.05 | $283 \pm 62\text{ g}$ | 138.4 | 10.95 | 9.6g / 6.4g |
| 44 | `jeera_rice` | **Jeera Rice (Cumin Rice)** | ಜೀರಾ ರೈಸ್ | `grain_mound` | 0.78 | $278 \pm 61\text{ g}$ | 112.4 | 3.62 | 15.6g / 4.0g |
| 45 | `jolada_rotti` | **Jolada Rotti (Jowar Sorghum Roti)** | ಜೋಳದ ರೊಟ್ಟಿ | `flatbread` | 0.55 | $36 \pm 8\text{ g}$ | 202.3 | 5.88 | 35.6g / 3.6g |
| 46 | `kadai_paneer` | **Kadai Paneer (Bell Pepper Paneer)** | ಕಡಾಯಿ ಪನ್ನೀರ್ | `thick_gravy` | 0.98 | $89 \pm 20\text{ g}$ | 249.6 | 12.40 | 24.1g / 12.0g |
| 47 | `kaju_katli` | **Kaju Katli (Cashew Fudge)** | ಕಾಜು ಕತ್ಲಿ | `sweet` | 1.05 | $29 \pm 6\text{ g}$ | 421.7 | 5.47 | 37.9g / 28.5g |
| 48 | `karela_fry` | **Karela Fry (Crispy Bitter Gourd)** | ಹಾಗಲಕಾಯಿ ಫ್ರೈ | `curry` | 0.95 | $106 \pm 23\text{ g}$ | 217.7 | 1.29 | 2.5g / 22.4g |
| 49 | `kathi_roll` | **Paneer / Veg Kathi Roll (Frankie)** | ಕಾತಿ ರೋಲ್ | `flatbread` | 0.55 | $148 \pm 33\text{ g}$ | 285.9 | 6.92 | 20.1g / 19.6g |
| 50 | `kesari_bath` | **Kesari Bath (Suji Halwa)** | ಕೇಸರಿ ಬಾತ್ | `sweet` | 1.05 | $160 \pm 35\text{ g}$ | 225.7 | 2.16 | 24.7g / 13.4g |
| 51 | `khara_bath` | **Khara Bath (Vegetable Rava Upma)** | ಖಾರಾ ಬಾತ್ / ಉಪ್ಮಾ | `grain_mound` | 0.78 | $106 \pm 23\text{ g}$ | 147.9 | 3.30 | 16.3g / 7.5g |
| 52 | `kootu` | **South Indian Vegetable Kootu** | ಕೂಟು | `thick_gravy` | 0.98 | $68 \pm 15\text{ g}$ | 244.3 | 4.47 | 23.2g / 15.4g |
| 53 | `kulfi` | **Traditional Malai Kulfi** | ಕುಲ್ಫಿ | `sweet` | 1.05 | $270 \pm 59\text{ g}$ | 98.4 | 3.21 | 11.3g / 4.7g |
| 54 | `lemon_pickle` | **Tangy Lemon Pickle** | ನಿಂಬೆಕಾಯಿ ಉಪ್ಪಿನಕಾಯಿ | `accompaniment` | 0.85 | $180 \pm 40\text{ g}$ | 69.5 | 1.22 | 16.9g / 0.2g |
| 55 | `lemon_rice` | **Lemon Rice (Chitranna)** | ಚಿತ್ರಾನ್ನ | `grain_mound` | 0.78 | $319 \pm 70\text{ g}$ | 176.3 | 4.26 | 21.6g / 7.9g |
| 56 | `maddur_vada` | **Maddur Vada** | ಮದ್ದೂರು ವಡೆ | `fried_snack` | 0.62 | $172 \pm 38\text{ g}$ | 667.7 | 2.96 | 5.5g / 70.4g |
| 57 | `malabar_parotta` | **Malabar Parotta (Layered Parotta)** | ಪರೋಟ | `flatbread` | 0.55 | $150 \pm 33\text{ g}$ | 165.0 | 4.50 | 26.0g / 5.0g |
| 58 | `malai_kofta` | **Malai Kofta (Creamy Dumplings)** | ಮಲೈ ಕೋಫ್ತಾ | `thick_gravy` | 0.98 | $139 \pm 31\text{ g}$ | 125.6 | 1.75 | 6.3g / 10.3g |
| 59 | `mango_pickle` | **Spicy Indian Mango Pickle (Achar)** | ಮಾವಿನಕಾಯಿ ಉಪ್ಪಿನಕಾಯಿ | `accompaniment` | 0.85 | $180 \pm 40\text{ g}$ | 192.1 | 1.60 | 8.1g / 17.9g |
| 60 | `masala_dosa` | **Masala Dosa** | ಮಸಾಲೆ ದೋಸೆ | `flatbread` | 0.55 | $210 \pm 46\text{ g}$ | 164.6 | 3.29 | 19.6g / 7.8g |
| 61 | `masala_vada` | **Chana Dal Masala Vada** | ಮಸಾಲೆ ವಡೆ | `fried_snack` | 0.62 | $86 \pm 19\text{ g}$ | 703.8 | 4.32 | 9.9g / 71.6g |
| 62 | `matar_paneer` | **Matar Paneer (Peas and Paneer)** | ಮಟರ್ ಪನ್ನೀರ್ | `thick_gravy` | 0.98 | $89 \pm 20\text{ g}$ | 249.6 | 12.40 | 24.1g / 12.0g |
| 63 | `medu_vada` | **Medu Vada** | ಮೆದ್ದು ವಡೆ | `fried_snack` | 0.62 | $79 \pm 17\text{ g}$ | 745.5 | 4.39 | 9.7g / 76.3g |
| 64 | `methi_thepla` | **Methi Thepla** | ಮೆಂತೆ ಥೇಪ್ಲಾ | `flatbread` | 0.55 | $36 \pm 8\text{ g}$ | 346.2 | 8.98 | 41.3g / 15.9g |
| 65 | `mint_coriander_chutney` | **Green Mint Coriander Chutney** | ಪುದೀನಾ ಚಟ್ನಿ | `accompaniment` | 0.85 | $26 \pm 6\text{ g}$ | 102.6 | 2.81 | 21.2g / 0.5g |
| 66 | `mirchi_bajji` | **Menasinakai Bajji (Mirchi Bajji)** | ಮೆಣಸಿನಕಾಯಿ ಬಜ್ಜಿ | `fried_snack` | 0.62 | $150 \pm 33\text{ g}$ | 165.0 | 4.50 | 26.0g / 5.0g |
| 67 | `mixed_veg_curry` | **Mixed Vegetable Curry** | ಮಿಶ್ರ ತರಕಾರಿ ಸಾರು | `thick_gravy` | 0.98 | $372 \pm 82\text{ g}$ | 83.1 | 2.77 | 7.2g / 4.7g |
| 68 | `moong_dal` | **Yellow Moong Dal** | ಹೆಸರು ಬೇಳೆ ಸಾರು | `thick_gravy` | 0.98 | $277 \pm 61\text{ g}$ | 50.0 | 2.68 | 5.9g / 1.7g |
| 69 | `motichoor_laddu` | **Motichoor Laddu (Besan Laddu)** | ಮೋತಿಚೂರ್ ಲಡ್ಡು | `sweet` | 1.05 | $82 \pm 18\text{ g}$ | 216.5 | 5.54 | 21.4g / 12.1g |
| 70 | `mysore_pak` | **Authentic Mysore Pak** | ಮೈಸೂರು ಪಾಕ್ | `sweet` | 1.05 | $587 \pm 129\text{ g}$ | 403.4 | 1.64 | 3.6g / 42.6g |
| 71 | `onion_bhajji` | **Onion Bhajji (Kanda Bhaji)** | ಈರುಳ್ಳಿ ಬಜ್ಜಿ | `fried_snack` | 0.62 | $352 \pm 77\text{ g}$ | 55.6 | 11.41 | 4.3g / 14.4g |
| 72 | `onion_raita` | **Onion Tomato Raita** | ಈರುಳ್ಳಿ ಮೊಸರು ಬಜ್ಜಿ | `thick_gravy` | 0.98 | $178 \pm 39\text{ g}$ | 59.0 | 3.74 | 7.1g / 1.8g |
| 73 | `onion_uttapam` | **Onion Uttapam** | ಈರುಳ್ಳಿ ಉತ್ತಪ್ಪ | `flatbread` | 0.55 | $140 \pm 31\text{ g}$ | 462.0 | 1.91 | 11.3g / 45.3g |
| 74 | `pakora` | **Crispy Vegetable Pakora (Bhajiya)** | ಬಜ್ಜಿ / ಬೋಂಡ | `fried_snack` | 0.62 | $674 \pm 148\text{ g}$ | 673.8 | 1.94 | 5.1g / 71.9g |
| 75 | `palak_paneer` | **Palak Paneer (Spinach Cottage Cheese)** | ಪಾಲಕ್ ಪನ್ನೀರ್ | `thick_gravy` | 0.98 | $762 \pm 168\text{ g}$ | 606.0 | 1.43 | 2.9g / 65.4g |
| 76 | `paneer_butter_masala` | **Paneer Butter Masala** | ಪನ್ನೀರ್ ಬಟರ್ ಮಸಾಲ | `thick_gravy` | 0.98 | $157 \pm 34\text{ g}$ | 145.6 | 6.99 | 9.7g / 8.8g |
| 77 | `paneer_paratha` | **Paneer Paratha** | ಪನ್ನೀರ್ ಪರೋಟ | `flatbread` | 0.55 | $85 \pm 19\text{ g}$ | 263.0 | 7.98 | 24.3g / 14.6g |
| 78 | `paneer_tikka_masala` | **Paneer Tikka Masala** | ಪನ್ನೀರ್ ಟಿಕ್ಕಾ ಮಸಾಲ | `thick_gravy` | 0.98 | $439 \pm 96\text{ g}$ | 93.8 | 5.11 | 8.0g / 4.5g |
| 79 | `pani_puri` | **Pani Puri (Golgappa / Puchka)** | ಪಾನಿ ಪುರಿ | `fried_snack` | 0.62 | $339 \pm 75\text{ g}$ | 9.1 | 0.17 | 1.9g / 0.1g |
| 80 | `paniyaram` | **Paniyaram (Paddu/Gunta Ponganalu)** | ಪದ್ದು | `fried_snack` | 0.62 | $150 \pm 33\text{ g}$ | 165.0 | 4.50 | 26.0g / 5.0g |
| 81 | `papadum` | **Crispy Roasted / Fried Papad** | ಹಪ್ಪಳ | `fried_snack` | 0.62 | $58 \pm 13\text{ g}$ | 223.7 | 11.59 | 0.3g / 19.6g |
| 82 | `pav_bhaji` | **Mumbai Pav Bhaji** | ಪಾವ್ ಭಾಜಿ | `thick_gravy` | 0.98 | $1 \pm 0\text{ g}$ | 230.5 | 9.13 | 29.1g / 11.0g |
| 83 | `payasam` | **Semiya / Rice Payasam (Kheer)** | ಪಾಯಸ | `sweet` | 1.05 | $331 \pm 73\text{ g}$ | 136.5 | 3.13 | 14.4g / 7.7g |
| 84 | `peanut_chutney` | **Peanut Chutney (Shenga Chutney)** | ಶೇಂಗಾ ಚಟ್ನಿ | `accompaniment` | 0.85 | $21 \pm 5\text{ g}$ | 258.4 | 11.80 | 9.9g / 19.1g |
| 85 | `plain_dosa` | **Plain Dosa** | ಖಾಲಿ ದೋಸೆ | `flatbread` | 0.55 | $36 \pm 8\text{ g}$ | 380.9 | 10.34 | 64.1g / 8.4g |
| 86 | `plain_naan` | **Tandoori Naan** | ಪ್ಲೇನ್ ನಾನ್ | `flatbread` | 0.55 | $53 \pm 12\text{ g}$ | 286.4 | 8.05 | 51.8g / 5.0g |
| 87 | `poori_saagu` | **Poori Saagu** | ಪೂರಿ ಸಾಗು | `flatbread` | 0.55 | $701 \pm 154\text{ g}$ | 509.9 | 3.52 | 16.5g / 47.9g |
| 88 | `potato_fry` | **Crispy Potato Roast (Aloo Fry)** | ಆಲೂಗಡ್ಡೆ ರೋಸ್ಟ್ | `fried_snack` | 0.62 | $89 \pm 20\text{ g}$ | 164.9 | 4.60 | 25.2g / 5.4g |
| 89 | `puliyogare` | **Puliyogare (Tamarind Rice)** | ಪುಳಿಯೋಗರೆ | `grain_mound` | 0.78 | $128 \pm 28\text{ g}$ | 373.0 | 7.45 | 65.1g / 8.5g |
| 90 | `ragi_mudde` | **Ragi Mudde (Finger Millet Ball)** | ರಾಗಿ ಮುದ್ದೆ | `grain_mound` | 0.78 | $75 \pm 17\text{ g}$ | 458.6 | 4.03 | 52.7g / 25.8g |
| 91 | `ragi_rotti` | **Ragi Rotti (Finger Millet Flatbread)** | ರಾಗಿ ರೊಟ್ಟಿ | `flatbread` | 0.55 | $75 \pm 17\text{ g}$ | 458.6 | 4.03 | 52.7g / 25.8g |
| 92 | `rajma_masala` | **Rajma Masala (Kidney Beans Gravy)** | ರಾಜ್ಮಾ | `thick_gravy` | 0.98 | $120 \pm 26\text{ g}$ | 143.7 | 5.95 | 16.4g / 5.8g |
| 93 | `rasam` | **Tomato Rasam (Saaru)** | ಸಾರು | `thin_broth` | 1.02 | $390 \pm 86\text{ g}$ | 26.7 | 1.13 | 3.4g / 0.9g |
| 94 | `rasgulla` | **Spongy White Rasgulla** | ರಸಗುಲ್ಲಾ | `sweet` | 1.05 | $342 \pm 75\text{ g}$ | 118.6 | 1.38 | 25.8g / 1.8g |
| 95 | `rasmalai` | **Saffron Rasmalai** | ರಸಮಲೈ | `sweet` | 1.05 | $317 \pm 70\text{ g}$ | 135.6 | 1.61 | 29.2g / 2.1g |
| 96 | `rava_dosa` | **Rava Dosa** | ರವೆ ದೋಸೆ | `flatbread` | 0.55 | $73 \pm 16\text{ g}$ | 227.1 | 7.30 | 32.8g / 7.1g |
| 97 | `rava_idli` | **Rava Idli** | ರವೆ ಇಡ್ಲಿ | `steamed_cake` | 0.68 | $30 \pm 6\text{ g}$ | 206.4 | 9.34 | 33.7g / 3.5g |
| 98 | `sambar` | **Vegetable Sambar** | ಸಾಂಬಾರು | `thick_gravy` | 0.98 | $257 \pm 57\text{ g}$ | 96.9 | 3.35 | 10.6g / 4.4g |
| 99 | `sambar_rice` | **Rice Sambar Combination** | ಅನ್ನ ಸಾಂಬಾರು | `grain_mound` | 0.78 | $278 \pm 61\text{ g}$ | 112.4 | 3.62 | 15.6g / 4.0g |
| 100 | `samosa` | **Vegetable Potato Samosa** | ಸಮೋಸಾ | `fried_snack` | 0.62 | $141 \pm 31\text{ g}$ | 577.4 | 1.71 | 9.2g / 59.2g |
| 101 | `set_dosa` | **Set Dosa** | ಸೆಟ್ ದೋಸೆ | `flatbread` | 0.55 | $210 \pm 46\text{ g}$ | 164.6 | 3.29 | 19.6g / 7.8g |
| 102 | `sev_puri` | **Sev Puri (Chaat)** | ಸೇವ್ ಪುರಿ | `snack_item` | 0.85 | $232 \pm 51\text{ g}$ | 120.1 | 3.35 | 15.9g / 5.0g |
| 103 | `shahi_paneer` | **Shahi Paneer** | ಶಾಹಿ ಪನ್ನೀರ್ | `thick_gravy` | 0.98 | $259 \pm 57\text{ g}$ | 156.5 | 5.06 | 6.6g / 12.3g |
| 104 | `shrikhand` | **Cardamom Saffron Shrikhand** | ಶ್ರೀಖಂಡ್ | `sweet` | 1.05 | $305 \pm 67\text{ g}$ | 107.2 | 5.27 | 16.0g / 2.9g |
| 105 | `steamed_rice` | **Steamed White Rice** | ಅನ್ನ | `grain_mound` | 0.78 | $278 \pm 61\text{ g}$ | 112.4 | 3.62 | 15.6g / 4.0g |
| 106 | `sweet_pongal` | **Sakkarai Pongal (Sweet Pongal)** | ಸಿಹಿ ಪೊಂಗಲ್ | `sweet` | 1.05 | $442 \pm 97\text{ g}$ | 35.7 | 1.29 | 6.5g / 0.7g |
| 107 | `tandoori_roti` | **Tandoori Roti** | ತಂದೂರಿ ರೊಟ್ಟಿ | `flatbread` | 0.55 | $36 \pm 8\text{ g}$ | 202.3 | 5.88 | 35.6g / 3.6g |
| 108 | `thatte_idli` | **Thatte Idli (Plate Idli)** | ತಟ್ಟೆ ಇಡ್ಲಿ | `steamed_cake` | 0.68 | $25 \pm 6\text{ g}$ | 137.5 | 4.64 | 28.2g / 0.3g |
| 109 | `tomato_chutney` | **Spicy Red Tomato Chutney** | ಟೊಮೆಟೊ ಚಟ್ನಿ | `accompaniment` | 0.85 | $124 \pm 27\text{ g}$ | 125.0 | 11.48 | 2.5g / 7.6g |
| 110 | `tomato_uttapam` | **Tomato Uttapam** | ಟೊಮೆಟೊ ಉತ್ತಪ್ಪ | `flatbread` | 0.55 | $140 \pm 31\text{ g}$ | 462.0 | 1.91 | 11.3g / 45.3g |
| 111 | `vada_pav` | **Mumbai Vada Pav** | ವಡಾ ಪಾವ್ | `fried_snack` | 0.62 | $172 \pm 38\text{ g}$ | 667.7 | 2.96 | 5.5g / 70.4g |
| 112 | `veg_biryani` | **Vegetable Dum Biryani** | ತರಕಾರಿ ಬಿರಿಯಾನಿ | `grain_mound` | 0.78 | $302 \pm 66\text{ g}$ | 174.6 | 3.16 | 18.6g / 9.5g |
| 113 | `veg_kurma` | **South Indian Vegetable Kurma** | ವೆಜ್ ಕುರ್ಮಾ | `thick_gravy` | 0.98 | $68 \pm 15\text{ g}$ | 244.3 | 4.47 | 23.2g / 15.4g |
| 114 | `veg_pulao` | **Vegetable Pulao** | ಪುಲಾವ್ | `grain_mound` | 0.78 | $438 \pm 96\text{ g}$ | 113.0 | 2.72 | 17.5g / 3.3g |
| 115 | `ven_pongal` | **Ven Pongal (Khara Pongal)** | ಖಾರ ಪೊಂಗಲ್ | `grain_mound` | 0.78 | $180 \pm 40\text{ g}$ | 178.9 | 0.31 | 46.2g / 0.2g |

---

## 6. Explicit Out-of-Scope Items & Safety Abstention Guardrails

A key engineering requirement for government nutritional auditing is **knowing when not to guess**. The following items and capture conditions are explicitly **Out-of-Scope**, and NutriSense is programmed to abstain safely:

| Out-of-Scope Category | Examples | How NutriSense Detects & Handles It |
| :--- | :--- | :--- |
| **1. Non-Indian / Unmapped Western Foods** | Burgers, pizza, pasta, sushi, French fries, pastries, carbonated sodas | Both Tier-1 visual similarity ($< 0.80$) and Tier-2 fused similarity ($< 0.58$) fall below the confidence gate. The item is marked `unknown` / `unverified`, and compliance verdicts are withheld (`cannot_verify: unknown_dish`). |
| **2. Non-Food Clutter on or near the Plate** | Spoons, forks, steel rims, tissues, fingers, table texture | Filtered out by **LAB chroma/specular stainless-steel suppression**, **SAM 2.1 vessel-interior masking**, and **DeepLabV3 class 0 (background)** before classification. |
| **3. Opaque Packaged or Covered Foods** | Sealed biscuit packets, foil-wrapped rotis, closed tiffin boxes | Monocular RGB+Depth cannot see inside opaque containers. The pipeline only estimates visible food surfaces and flags missing/occluded components. |
| **4. Digitally Zoomed or Cropped Photographs** | Pinch-to-zoom camera captures (`EXIF DigitalZoomRatio > 1.0`) | Automatically intercepted by `utils/image_quality.py` (`reject_digital_zoom`). Zoom invalidates camera intrinsic focal length assumptions; the image is flagged before inference. |
| **5. Extreme Camera Tilt ($> 45^\circ$) or Missing Scale** | Side-profile photos ($> 45^\circ$ off-nadir) or photos without ArUco card or circular plate rim | ArUco perspective tilt gate flags `extreme_tilt` ($> 45^\circ$). If neither ArUco marker nor a circular plate boundary is detected, metric scale defaults to `unverified_scale` and blocks statutory `PASS`/`FAIL` verdicts. |
