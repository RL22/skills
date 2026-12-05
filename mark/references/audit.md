# `/mark audit` — Deterministic Technical Quality Gates

Executes Tier 0 mechanical verification tests on an SVG mark. Emits binary PASS/FAIL status codes with zero subjectivity.

---

## Philosophy

Where `/mark critique` evaluates qualitative visual perception, `/mark audit` enforces uncompromising, machine-verified physical engineering gates. A mark that fails these gates cannot be deployed to production.

---

## 4 Deterministic Audit Gates

```
[SVG Mark] ──► [Gate 1: Node Cap ≤ 180] ──► [Gate 2: Monochrome Invariant] ──► [Gate 3: Fill Ratio 15-60%] ──► [Gate 4: 16px Blur Retained] ──► [PASS / FAIL]
```

### Gate 1: Node Complexity Ceiling ($\le 180$ Nodes)
- **Script**: `python3 scripts/audit_silhouette.py <svg_file>`
- **Standard**: World-class corporate marks average 30–80 nodes (Apple: ~42, Nike: ~28). Marks with $>180$ nodes contain AI auto-trace sludge, micro-spline chatter, or unmerged geometry.
- **Action on Fail**: Reject and route to `/mark distill` for node reduction.

### Gate 2: Monochrome Contrast Invariant
- **Script**: `python3 scripts/audit_silhouette.py <svg_file>`
- **Standard**: The mark must function in 100% solid flat black (`#000000`) on white (`#FFFFFF`). Zero gradients, zero drop shadows, zero multi-colored crutches. Color enhances; it must never rescue weak geometry.
- **Action on Fail**: Strip all color fills and filter elements.

### Gate 3: Solid-to-Void Fill Density ($15\% \le \text{Fill} \le 60\%$)
- **Standard**: Ratio of solid black pixel area to total bounding canvas area.
  - $< 15\%$: Frail, hairline marks that vanish at distance or low DPI.
  - $> 60\%$: Leaden, heavy blobs that turn into dark rectangles under reduction.
- **Action on Fail**: Adjust stroke weight or enlarge internal counter-forms.

### Gate 4: 16px Thumb-Speed Mobile Scroll Test ($\sigma = 2.5$)
- **Script**: `python3 scripts/audit_scale.py <svg_file>`
- **Standard**: Renders mark at $16\times 16\text{px}$, applies Gaussian blur ($\sigma = 2.5$), and computes edge contrast variance. Simulates rapid mobile scrolling and peripheral browser-tab recognition.
- **Pass Threshold**: Contrast variance spread $\ge 10.0$ (micro-mark ready $\ge 20.0$).
- **Action on Fail**: Exaggerate negative space or thicken fine strokes.

---

## Completion Criterion
All 4 mechanical gates tested with binary pass status: node count $\le 180$, monochrome invariant 100%, fill ratio within $15\%-60\%$, and 16px contrast variance $\ge 10.0$ (exit code 0 emitted).

---

### Next Handoff
- If all 4 gates pass: $\rightarrow$ Run `/mark hone <svg>` or `/mark mint <svg>`.
- If any gate fails: $\rightarrow$ Halt and report exact failure parameters.
