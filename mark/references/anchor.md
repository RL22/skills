# `/mark anchor` — Brand Context & DNA Ingestion

Establishes the immutable constitutional context for the identity in `BRAND.md`. Every `/mark` command reads `BRAND.md` before generating geometry or executing code.

---

## Philosophy

A logo cannot be evaluated without knowing who it is for and what it must stand against. Skipping context produces generic, sterile marks that look like stock vector libraries. `/mark anchor` interrogates the brand's customer tribe, emotional promise, and category anti-clichés before a single Bézier curve is drawn.

---

## Execution Protocol

### Step 1: Discovery Interview
Conduct a focused, 3-question intake interview (adapting based on answers):
1. **The Customer Tribe**: Who is the specific customer tribe? (Not "users" or "everyone"—what do they value, what are their tribal symbols? e.g., technical precision, velocity, quiet luxury).
2. **The Core Real-World Metaphors**: What physical phenomena, tools, natural forces, or architectural structures represent the company's unique value? (e.g., hydrodynamic lift, fulcrum, lens, compass).
3. **The Anti-References & Tropes**: What are the tired category clichés to strictly ban? (e.g., no lightbulbs, no gears, no puzzle pieces, no generic swooshes).

### Step 2: Jev Semantic Screening
Run `python3 scripts/jev_gates.py anti-cliche --concept "<concept>" --industry "<industry>"`:
- Rejects literal tropes before AI image generation.
- Validates tribe geometry fit (`scripts/jev_gates.py tribe-fit`).

### Step 3: Write `BRAND.md`
Persist context to the project root (or `.agents/context/BRAND.md`):

```markdown
# Brand Identity Context: [Brand Name]

## 1. Identity Foundation
- **Brand Name**: [Name]
- **Core Industry**: [Category]
- **Customer Tribe**: [Tribe persona, values, aesthetic expectations]
- **Primary Emotional Promise**: [e.g. Unwavering velocity, quiet permanence]

## 2. Dominant Geometry
- **Primary Shape Language**: [Circles = community, Triangles = velocity, Shields = trust]
- **Stroke Economy**: [Monoline, heavy geometric silhouette, dynamic asymmetric cut]

## 3. Real-World Metaphors
- **Metaphor 1**: [Description & physical intuition]
- **Metaphor 2**: [Description & physical intuition]

## 4. Category Anti-References (Absolute Bans)
- [Banned trope 1]
- [Banned trope 2]
```

---

## Completion Criterion
`BRAND.md` is written to the project root with confirmed customer tribe, dominant geometry, at least 2 real-world metaphors, and category anti-clichés verified via Jev semantic gate.

---

### Next Handoff
$\rightarrow$ Run `/mark scout` to explore visual metaphors on a 2x2 contact sheet.
