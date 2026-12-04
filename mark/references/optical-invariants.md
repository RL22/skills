# Optical Invariants & Illusion Compensation in Logo Design

Based on Will Paterson's 2025 optical masterclass and visual perception science.

---

## 1. Irradiation Compensation (Dark Mode Optical Erosion)

### The Biological Illusion
Human retinal rods and cones overcompensate when processing high-luminance light against dark backgrounds. Light spills into adjacent photoreceptors ("bloom").
- **Effect**: A pure white (`#FFFFFF`) or high-saturation mark placed on a dark background (`#101B24`) appears **10–15% thicker, heavier, and clunkier** than the exact same shape rendered in black on white.
- **Defensive Rule**: Never perform a naive color inversion.
- **Deterministic Fix**: Apply an **optical erosion / contraction factor** of `0.975x` (2.5% inset) centered on the mark's bounding box when generating dark-surface variants. This ensures the dark-mode mark matches the perceived stroke weight of the light-mode baseline.

---

## 2. The "Boning" Effect (Junction Pinch)

### The Geometric Illusion
When a straight line or rectangular stroke meets a rounded terminal or corner using a purely tangential circular arc, the junction appears to narrow or "bow inward" like a humerus bone.
- **Cause**: The human eye detects rapid changes in curvature ($G1$ continuity has an abrupt second derivative $\kappa''$).
- **Defensive Rule**: Avoid strict circular arcs at straight-to-curve transitions.
- **Deterministic Fix**: Use **$G2$ curvature continuity** (gradual bezier easing / squircle curvature) so the curve radius tapers smoothly into the straight line without a visual pinch.

---

## 3. The Poggendorff Illusion (Collinear Shift)

### The Geometric Illusion
When a thin angled line or diagonal stroke intersects a thicker vertical/horizontal band or is interrupted by an overlapping shape, the eye perceives the continuing segment as misaligned or offset.
- **Defensive Rule**: Do not rely on mathematical collinearity when diagonal ribbons cross solid shapes.
- **Deterministic Fix**: Visually nudge the emerging segment 1–2 pixels opposite the acute angle to restore perceived alignment.

---

## 4. The Hidden Anchor (Luminance Grounding)

### The Color Illusion
In multi-color marks or icon + wordmark combinations, having all elements at similar medium or high luminance makes the mark feel "ungrounded", floaty, and difficult for the eye to focus on.
- **Defensive Rule**: In any multi-hue palette, at least one core visual element must provide a deep, desaturated anchor.
- **Deterministic Standard**:
  - Anchor Luminance: $Y \le 0.18$ (e.g., `#101B24` or `#0A2540`).
  - Minimum Tonal Delta: $dY = Y_{\text{brightest}} - Y_{\text{anchor}} \ge 0.35$.
  - Validated deterministically via `color_tokens.py`.

---

## 5. Harmonic 8x8 Modular Gridding

### Spatial Harmony Standard
Freeform element positioning produces subtle visual tension and scaling breakdown at responsive breakpoints.
- **Grid Architecture**:
  - Base Unit: $8\text{px}$ modular grid ($U=8$).
  - Full Lockup Canvas: $1024 \times 256$ ($128U \times 32U$).
  - Icon Bounds: $192 \times 192$ ($24U \times 24U$), centered at $Y=32$ ($4U$).
  - Icon-to-Wordmark Gap: $48\text{px}$ ($6U$).
  - Wordmark Start: $X=272$ ($34U$), Baseline: $Y=152$ ($19U$).
- **Benefit**: Pixel-crisp rasterization at $16\text{px}$, $32\text{px}$, $64\text{px}$, and $128\text{px}$ without subpixel blurring.
