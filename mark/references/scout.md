# `/mark scout` — Rapid Metaphor Ideation & Contact Sheet

Surveys visual territory across 4 distinct conceptual angles. Dispatches 4 parallel subagents via `/img-gen` and compiles an automated numbered 2x2 contact sheet for instant visual triage.

---

## Philosophy

Never polish a single concept upfront. Great identity design requires rapid divergence across orthogonal physical metaphors before converging on geometry. `/mark scout` keeps exploration lightweight, low-stakes, and completely parallelized.

---

## 4-Step Execution Protocol

### Step 1: Real-World Metaphor Discovery
1. Read `BRAND.md` (if missing, prompt: *"Run `/mark anchor` first or specify brief"*).
2. Formulate 4 candidate real-world physical metaphors carrying immediate cognitive affordance (per `dmb-real-world-metaphors`):
   - Force / Dynamics (e.g. hydrofoil lift, centrifugal momentum, aerodynamic cut)
   - Tool / Instrument (e.g. lens, fulcrum, compass, prism)
   - Architectural / Structural (e.g. arch, keystone, interlocking beam)
   - Natural Phenomenon / Flow (e.g. cresting wave, solar corona, fault line)
3. **Ask the user for direction**: *"Which 2–3 metaphor territories do you want to explore?"* Halt for user confirmation.

### Step 1b: Lockup Set Check (required before drawing)
Each concept must be cut into a lockup set from one core shape (see `/Users/rodneylewis/Sprintz/brands/dialed/.claude/worktrees/dialed-logo-design-f54ecd/brand-assets/dialed/exemplars/NOTES.md`, Altitude Realtors):
- Declare `badge`, `stacked` and `horizontal` lockups. All use the core parts.
- Lockups add text only (wordmark placement and gutter). A lockup that needs new shapes fails: the core is too weak.
- A concept that cannot produce the set fails scout and is not sent to contact sheet.

### Step 2: Concurrent Subagent Fan-Out (`/img-gen`)
Spawn 4 background subagents concurrently via `invoke_subagent` (TypeName: `image-generator`, Model: `inherit`):
- Enforce strict Anti-Sludge prompt constraints:
  `"Flat 2D minimalist vector logo mark, solid black silhouette on pure white background (#FFFFFF), centered composition representing [metaphor], zero colors, zero gradients, zero 3D textures, zero shading, zero text, high contrast."`
- Each subagent explores a unique assigned quadrant:
  - Subagent 1: Metaphor A (Abstract / Geometric)
  - Subagent 2: Metaphor B (Dynamic / Kinetic)
  - Subagent 3: Metaphor C (Monoline / Negative Space)
  - Subagent 4: Metaphor D (Monolithic / Emblem)

### Step 3: Automated 2x2 Contact Sheet Compilation
When the 4 subagent images are delivered:
1. Run `python3 scripts/contact_sheet.py <img1> <img2> <img3> <img4> --out brand-assets/<brand>/variants/contact-sheet-2x2.jpg`.
2. Run fast silhouette triage and the lockup check (`build_mark.py` fails specs missing a required lockup format):
   - Fill density check ($20\% \le \text{fill} \le 55\%$).
   - 16px blur legibility check.

### Step 4: Interactive Branching Gate
Present the contact sheet with 1-line rationales per quadrant:
- **`select [N]`**: Promotes winning quadrant $\rightarrow$ `/mark forge [N]`.
- **`blend [A] + [B]`**: Synthesizes two quadrants $\rightarrow$ `/mark fuse [A] [B]`.
- **`re-roll [N] [feedback]`**: Iterates a specific quadrant with adjusted prompts.
- **`critique [N]`**: Audits candidate against Paterson's laws $\rightarrow$ `/mark critique [N]`.

---

## Completion Criterion
4 distinct conceptual sketches generated via background subagents, merged into `contact-sheet-2x2.jpg`, tested for fill density and 16px blur survival, and presented for user branch selection.
