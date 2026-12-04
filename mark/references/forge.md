# `/mark forge` — Zero-to-One Vector Construction

Transforms a selected raster concept sketch or thumbnail into a mathematically clean, normalized SVG vector mark.

---

## Philosophy

A sketch is an intention; a vector mark is an engineered instrument. `/mark forge` eliminates unvectorized pixel noise, binarizes geometry with precise contrast thresholds, and traces the outline through `potrace` into an unblemished Bézier contour.

---

## 4-Step Execution Protocol

### Step 1: Input Resolution
- Target: A raster image path (from `/mark scout` or user upload).
- Pre-flight check: Verify image is readable and high contrast.

### Step 2: Deterministic Vectorization (Tier 0)
Execute `python3 scripts/vectorize.py <input_raster> [output_svg]`:
1. **Preprocessing (PIL)**: Converts image to grayscale, applies Otsu adaptive thresholding to eliminate speckles.
2. **Potrace Tracing**: Passes 1-bit bitmap to `potrace -s --turdsize 4 --alphamax 1.0`.
3. **Coordinate Normalization**: Wraps paths into a clean `512x512` square viewBox with `fill-rule="evenodd"` and centered margins.

### Step 3: Immediate Silhouette Audit
Run `python3 scripts/audit_silhouette.py <output_svg>`:
- **Node Complexity**: Must pass the node cap in SKILL.md, Shared Mark Laws §5.
- **Monochrome Invariant**: Validates 100% black fill, zero gradients, zero non-monochrome hex values.
- **Fill Density**: Validates solid-to-void balance ($15\% \le \text{fill} \le 60\%$).

---

## Completion Criterion
Clean 512x512 normalized SVG generated via `vectorize.py` with `fill-rule="evenodd"`, passing `audit_silhouette.py` under the node cap (SKILL.md §5) and the monochrome invariant (SKILL.md §1).

---

### Next Handoff
- If mark passes: $\rightarrow$ Run `/mark hone <svg>` for optical curvature tuning.
- If mark fails node cap: $\rightarrow$ Re-trace with higher `--threshold` or hand off to `/mark distill`.
