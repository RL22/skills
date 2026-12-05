# `/mark hone` — Optical Tuning & Retinal Compensation

Applies micro-geometric and biological optical corrections to an approved vector mark before master delivery export.

---

## Philosophy

In precision bladecraft, *honing* is the final pass with an ultra-fine oilstone to eliminate microscopic burrs. In mark design, honing takes an already structurally sound vector and applies retinal compensations: smoothing curves to $G2$ continuity, eliminating boning pinches, and eroding dark-mode paths to counter human ocular bloom.

---

## 3 Core Honing Operations

### 1. Dark-Mode Retinal Irradiation Erosion
- **The Biological Illusion**: High-luminance white shapes bleed into adjacent retinal rods on dark backgrounds, causing dark-mode marks to look 10%–15% fatter.
- **The Correction**: Apply the erosion factor in SKILL.md §6 to all light-on-dark surface exports.
- **Engine**: Handled automatically in `scripts/export_matrix.py --erode 0.975`.

### 2. G2 Continuous Curvature Smoothing (Anti-Boning)
- **The Geometric Illusion**: When a straight line transitions into a rounded end cap via a tangential circular arc ($G1$ continuity), the junction appears to pinch inward like a bone waist.
- **The Correction**: Replace circular radii with $G2$ curvature continuity (Euler spiral / squircle curvature easing), where curvature accelerates gradually from zero to peak.

### 3. Crotch Crowding Relief & Ink Traps
- **The Optical Defect**: Converging strokes meeting at acute angles ($<45^\circ$) visually clog and accumulate perceived weight at small scales.
- **The Correction**: Mill subtle internal relief cutaways ($2\text{px}-4\text{px}$) into sharp inner apexes to keep counter-forms crisp.

---

## Execution
Run `python3 scripts/export_matrix.py <svg_file> <brand_name> <output_dir> --erode 0.975 --dark-bg "#101B24" --dark-mark "#88CBD0"`.

---

## Completion Criterion
G2 curvature continuity verified at curve junctions, and dark-mode variant generated with the erosion factor (SKILL.md §6) to eliminate retinal light bloom.

---

### Next Handoff
$\rightarrow$ Run `/mark mint <svg>` to package the 8x8 harmonic modular lockup and responsive asset suite.
