# `/mark fuse` — Weighted Visual Synthesis

Synthesizes multiple disparate visual references into a cohesive, single-stroke vector mark using explicit percentage weightings.

---

## Philosophy

A blend is not a lazy Photoshop overlay or an awkward collage. In identity design, fusion represents atomic structural bonding: taking the stroke discipline of one reference and grafting it onto the kinetic geometry of another, producing a singular, harmonious vector topology.

---

## 4-Step Execution Protocol

### Step 1: Reference Decomposition & Weighting
Define the visual DNA strands and explicit weight distribution:
- **Reference A (e.g. 60% Weight)**: The dominant stylistic benchmark (e.g. line weight, stroke economy, generous negative space, terminal radii).
- **Reference B (e.g. 20% Weight)**: The primary dynamic gesture (e.g. upward-rolling circular wave swell, kinetic spiral).
- **Reference C (e.g. 20% Weight)**: The core subject/focal entity (e.g. modern cutting motor yacht replacing historical schooner).

### Step 2: Synthesis Brief Formulation
Construct a highly constrained synthesis brief enforcing the exact weight ratio:
- Explicitly dictate which attributes are borrowed from which reference.
- Enforce the stroke language: *"Render Subject C in the exact stroke weight and rounded terminal style of Benchmark A."*
- Forbid conflicting aesthetic details (e.g. woodcut hatching from B colliding with monoline minimalism from A).

### Step 3: Subagent Generation & Potrace Trace
1. Dispatch synthesis prompt via `/img-gen` (subagent `image-generator`).
2. Run `python3 scripts/vectorize.py <generated_image> <output_svg>`.
3. Check silhouette node count with `scripts/audit_silhouette.py`.

### Step 4: Verification of Visual Unity
Evaluate whether the fused mark looks like a single artist drew it in one continuous breath:
- Are stroke weights uniform across the mark?
- Does the focal vessel/subject sit naturally within the wave/gesture?
- Is the node count under the cap (SKILL.md §5)?

---

## Completion Criterion
Fused mark vectorized into a unified compound path matching the declared percentage weights, verified with uniform stroke weights and node count under the cap (SKILL.md §5).

---

### Next Handoff
$\rightarrow$ Run `/mark critique <svg>` for Paterson optical law scoring, or `/mark hone <svg>` for production tuning.
