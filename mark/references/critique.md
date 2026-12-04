# `/mark critique` — Optical Review & Heuristic Scoring

Evaluates a vector logo mark against Will Paterson's 10 Optical Laws, tribe-shape psychology, and perceptual balance. Produces a scored diagnostic report with actionable correction steps.

---

## Philosophy

"The Crit" is the sacred evaluation ritual of elite design studios. Mathematical alignment frequently produces optical distortion. `/mark critique` examines the mark through the biological lens of human visual perception, catching optical illusions before the client or public sees them.

---

## The 10 Optical Laws Diagnostic Rubric

| # | Optical Law | Evaluation Question | Pass Condition |
|---|---|---|---|
| **01** | **Circle Overshoot** | Do curved apexes extend beyond flat boundaries? | Circles/curves overshoot cap/baseline by 1.5%–3.5%. |
| **02** | **Horizontal Thinning** | Are horizontal bars thinner than verticals? | Horizontals thinned by 5%–12% relative to vertical stems. |
| **03** | **Visual Centroid** | Is visual mass centered, or sunken? | Center of mass sits 2%–4% above mathematical midpoint. |
| **04** | **Irradiation Bloom** | Does the white mark look fatter on dark fields? | Mark contracts 2.5% (`0.975x`) on dark surfaces. |
| **05** | **Anti-Boning ($G2$)** | Do straight-to-curve junctions pinch inward? | Curvature transitions are continuous (G2 squircle easing). |
| **06** | **Poggendorff Shift** | Do broken diagonals look misaligned? | Emerging segments offset 1–2px against acute angle. |
| **07** | **Crotch Crowding** | Do acute stroke intersections accumulate ink blobs? | Converging angles $<45^\circ$ have subtle inner radius relief. |
| **08** | **Hidden Anchor** | Does multi-color palette float without weight? | At least one core element has $Y \le 0.18$ ($dY \ge 0.35$). |
| **09** | **Müller-Lyer Chevron** | Do inward/outward fins distort perceived length? | Shaft lengths optically compensated for terminal angles. |
| **10** | **Optical Horizon** | Do horizontal dividing waists look sunken? | Waistlines raised to optical horizon ($52\%-54\%$). |

---

## Output Format

1. **Overall Craft Score**: Calculated out of 100 (weighted across Optical Laws, Silhouette Invariant, and Tribe Fit).
2. **Perceptual Strengths**: Top 3 optical assets of the mark.
3. **Optical Defect Heatmap**: Specific junctions, lines, or colors that violate human perception laws.
4. **Prescription**: Exact commands to run next (e.g. `/mark hone --anti-bone` or `/mark audit`).

---

## Completion Criterion
All 10 Optical Laws evaluated, overall craft score computed out of 100, specific optical defects located on the mark, and remediation handoffs declared.
