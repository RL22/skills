---
name: mark
description: "Design, scout, forge, distill, fuse, critique, audit, hone, or mint production brand marks, app icons, and responsive vector identity systems. Trigger on brand mark, logo design, logo critique, SVG icon, vectorization, optical logo tuning, or /mark."
argument-hint: "[anchor|scout|forge|distill|fuse|critique|audit|hone|mint] [target]"
user-invocable: true
license: MIT
metadata:
  author: "Rodney Lewis"
  version: "2.0.0"
  category: "brand-and-design"
---

# `/mark`: The Impeccable for Logos

Architects, evaluates, and mints production-grade brand marks through customer tribe psychology, Paterson's 10 Optical Laws, and deterministic Tier 0 vector mathematics.

## Three Layers of Design Language

| Layer | Where | Holds | Loaded |
| :--- | :--- | :--- | :--- |
| **1. Router** | `SKILL.md` (this file) | Stance, invariants, command routing | Every run |
| **2. Reference** | `references/*.md` | Vocabulary (lexicon), optical laws, shape psychology, one file per command | When a command or branch needs it |
| **3. Brand spec** | `BRAND.md` (project root) | This brand's tribe, geometry, metaphors, bans | Every run after `anchor` |

---

## Preflight Setup Checklist

Before editing vector geometry or generating assets, verify these three gates:

| Gate | Verification Check | Action if Failed |
| :--- | :--- | :--- |
| **Context** | `BRAND.md` exists and defines customer tribe, dominant geometry, and anti-references. | Run `/mark anchor` to initialize project context before designing. |
| **Command** | The matching command reference in `references/` is loaded into active context. | Load the designated reference file before executing. |
| **Invariant** | Mark functions as a 100% flat monochrome silhouette before applying color. | Strip color fills; enforce the monochrome invariant. |

---

## Shared Mark Laws

Apply to every mark across all phases.

### 0. Designer Lexicon
**Lexicon:** draft every brief and critique in the terms of [`references/senior-designer-lexicon.md`](references/senior-designer-lexicon.md), loaded before any brief. Its vocabulary is the single source; do not restate it here.

### 1. The Monochrome Invariant
The mark must function in 100% solid flat black (`#000000`) on pure white (`#FFFFFF`). Color enhances; it never rescues a weak concept.

### 2. Responsive 3-Tier Mark Hierarchy
Every identity requires a 3-tier delivery system:
- **Tier 1 (Full Lockup)**: Primary mark + wordmark locked to an **8x8 harmonic modular grid** ($1024 \times 256$).
- **Tier 2 (Icon Mark)**: Primary symbol scaled for app icons, avatars, and headers (`512x512`).
- **Tier 3 (Micro Mark)**: Ultra-simplified silhouette engineered to survive at `16x16` (favicon) and thumb-speed mobile scrolling.

### 3. Customer Tribe Alignment
Design for the customer tribe, not personal preference. Geometry must match tribe expectations (circles = community/fluidity; sharp chevrons/triangles = velocity/attack; shields/squares = security/trust).

### 4. Anti-Cliché Discipline
Ban literal industry tropes (no teeth for dentists, no lightbulbs for ideas, no generic tech swooshes). Force abstract real-world metaphors with cognitive affordance (per `dmb-real-world-metaphors`).

### 5. Node Complexity Ceiling ($\le 180$ Nodes)
Strictly forbid AI vector sludge (micro-spline noise, jagged autotraces, overlapping unmerged contours). Corporate master marks average 30–80 nodes. Hard failure at $>180$ nodes.

### 6. Paterson's 10 Optical Laws & Retinal Invariants
Mathematical alignment produces optical distortion. Every mark must respect:
- **Irradiation Erosion**: White marks on dark fields bloom; apply `0.975x` (2.5% inset) contraction on dark-mode exports.
- **$G2$ Continuous Curvature (Anti-Boning)**: Never transition straight strokes to rounded ends via circular arcs ($G1$); use gradual bezier easing (squircles) to eliminate junction pinches.
- **The Hidden Anchor**: Multi-color palettes must feature at least one deep grounding tone ($Y \le 0.18$) with minimum tonal depth $dY \ge 0.35$.
- *(See complete laws in `references/optical-invariants.md`).*

---

## Absolute Bans & Positive Targets

Match-and-refuse. Enforce the positive target whenever a banned pattern is encountered:
- **AI Sludge**: Banned (gradients, drop shadows, 3D bevels, embedded raster textures). $\rightarrow$ **Target**: 100% flat monochrome silhouette in pure black and white.
- **Unmerged Contours**: Banned (overlapping disjointed shapes masquerading as a mark). $\rightarrow$ **Target**: Single unified compound path with `fill-rule="evenodd"`.
- **Floating Palettes**: Banned (all colors having high luminance $Y > 0.18$). $\rightarrow$ **Target**: Grounded palette with at least one deep anchor ($Y \le 0.18$, $dY \ge 0.35$).
- **Naive Inversion**: Banned (flipping `#000` to `#FFF` without retinal compensation). $\rightarrow$ **Target**: Optically eroded dark-surface path (`0.975x` contraction).
- **Off-Grid Lockups**: Banned (arbitrary floating pixel offsets). $\rightarrow$ **Target**: Deterministic 8x8 harmonic modular grid ($1024 \times 256$, $U=8\text{px}$).

---

## Command Routing Table

| Command | Category | Role | Reference |
| :--- | :--- | :--- | :--- |
| **`anchor [brand]`** | Setup | Ingest brand DNA, tribe geometry, anti-clichés into `BRAND.md` | [`references/anchor.md`](references/anchor.md) |
| **`scout [brief]`** | Explore | Metaphor discovery + 4-subagent sketch fan-out + 2x2 contact sheet | [`references/scout.md`](references/scout.md) |
| **`forge [target]`** | Build 0-1 | Vectorize sketch into clean 512x512 SVG via `potrace` | [`references/forge.md`](references/forge.md) |
| **`distill [target]`** | Evolve | Modernize legacy mark (strip sludge, reduce nodes $\le 180$) | [`references/distill.md`](references/distill.md) |
| **`fuse [a] [b]`** | Blend | Weighted multi-reference visual synthesis (e.g. 60/40 blend) | [`references/fuse.md`](references/fuse.md) |
| **`critique [target]`** | Evaluate | Design review scored against Paterson's 10 Optical Laws | [`references/critique.md`](references/critique.md) |
| **`audit [target]`** | Gate | Deterministic tests (node cap $\le 180$, monochrome, 16px blur) | [`references/audit.md`](references/audit.md) |
| **`hone [target]`** | Refine | Optical tuning: G2 curvature, anti-boning & dark erosion (`0.975x`) | [`references/hone.md`](references/hone.md) |
| **`mint [target]`** | Ship | 8x8 modular lockup, 512px icon, 32px favicon, CSS tokens | [`references/mint.md`](references/mint.md) |

---

## Routing Rules

1. **No Argument**: Render the command matrix above as an interactive menu grouped by category (Setup, Explore, Build, Evaluate, Refine, Ship). Prompt user for intent.
2. **First Word Matches a Command**: Load its reference file in `references/` and execute that phase. Remaining words are passed as arguments.
3. **First Word Doesn't Match**: General invocation. Run preflight setup, verify `BRAND.md`, and route into `/mark scout` or `/mark forge`.

---

## Tool & Script Reference

| Script | Purpose | Engine / Dependency |
| :--- | :--- | :--- |
| `scripts/contact_sheet.py` | 2x2 numbered concept contact sheet for `/mark scout` | Python PIL |
| `scripts/vectorize.py` | Converts raster AI sketches into clean SVGs | Python PIL + `potrace` |
| `scripts/audit_silhouette.py` | Node cap ($\le 180$), monochrome invariant, fill density | Python SVG parser + geometry math |
| `scripts/audit_scale.py` | 16px Favicon & thumb-speed blur simulation ($\sigma=2.5$) | Python PIL Gaussian blur + edge variance |
| `scripts/color_tokens.py` | WCAG contrast, Hidden Anchor audit ($Y \le 0.18$), tokens | Python sRGB relative luminance solver |
| `scripts/export_matrix.py` | 8x8 harmonic lockup, dark erosion (`0.975x`), XML DOM | Python XML / QuickLook / PIL exporter |
| `scripts/jev_gates.py` | Semantic gates: anti-cliché, tribe fit, router | TypeSafe Jev API / jev-router (with fallback) |
