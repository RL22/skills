# `/mark distill` — Modernize & Reduce Existing Marks

Purifies legacy or overly complex vector logos. Strips decorative AI sludge, simplifies redundant nodes, and extracts the invariant geometric core while preserving brand equity.

---

## Philosophy

Great brand evolutions (e.g., Starbucks dropping typography, Mastercard simplifying to intersecting spheres, Apple moving from rainbow lines to monochrome silhouette) are acts of chemical distillation. You vaporize extraneous ornamentation and micro-textures to isolate the single indelible recognizer.

---

## 4-Step Execution Protocol

### Step 1: Legacy Asset Intake & Audit
1. Ingest existing SVG or high-res raster mark.
2. Run `python3 scripts/audit_silhouette.py <svg>`:
   - Identify current node count (frequently 500–2,000+ nodes in unoptimized AI vectors).
   - Detect non-monochrome fills, drop shadows, or embedded raster segments.

### Step 2: Core Equity Identification
Before pruning, identify the **1 or 2 visual anchors** that carry historical recognition:
- Is it the silhouette profile?
- The rhythm of negative space?
- A specific geometric gesture?
- Write a 1-sentence Equity Constraint: *"Retain the circular wave swell; eliminate internal woodcut hatching and text."*

### Step 3: Subtractive Simplification
1. Re-vectorize or simplify geometry with `scripts/vectorize.py` using aggressive speckle suppression (`--turdsize 10`).
2. Merge overlapping paths into a unified boolean compound path (`fill-rule="evenodd"`).
3. Force the monochrome invariant: convert all multi-tone shades into pure solid black vs. transparent negative voids.

### Step 4: Verification Gate
- Verify node count is under the node cap (SKILL.md §5).
- Run `python3 scripts/audit_scale.py <svg>` to confirm 16px blur test passes.

---

## Completion Criterion
Legacy vector simplified to a single compound path with node count under the cap (SKILL.md §5), monochrome invariant enforced, and 16px blur test passing.

---

### Next Handoff
$\rightarrow$ Run `/mark hone <svg>` to apply G2 curvature smoothing and dark-mode erosion.
