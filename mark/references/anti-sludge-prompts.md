# Anti-Sludge Prompt Engineering for fal.ai & /img-gen

> *"AI does not have restraint. It will happily keep adding and refining and decorating until the soul of the idea is gone."* — Tom Cargill, Satori Graphics

Standard image models default to decorative sludge: 3D glassy bevels, chromatic aberration, complex gradient meshes, and illustrative noise. These prompt templates enforce flat, high-contrast silhouettes optimized for mathematical vectorization via `potrace`.

---

## 1. Core Prompt Invariant Rules

### Mandatory Keywords (Include Always)
- `flat 2d minimalist vector logo mark`
- `solid black silhouette on clean pure white background`
- `bold graphic design, high contrast`
- `isolated symbol, centered composition`
- `geometric precision, negative space logo`

### Banned Negative Terms (Exclude Always)
- `photorealistic, 3d render, glossy, glassmorphism, reflections, shadows`
- `gradient, drop shadow, lighting effects, volumetric lighting`
- `sketches, pencil lines, texture, noise, grunge, watercolor`
- `complex details, tiny lines, micro-textures, photorealism`

---

## 2. Model-Specific Prompt Formats

### Engine A: GPT Image / Codex (14-Part Structured Schema)
```markdown
Use case: Brand Identity Mark
Asset type: Minimalist Vector Symbol
Primary request: Solid black minimalist logo mark of [ABSTRACT METAPHOR] for [TRIBE / INDUSTRY].
Geometry: Bold [CIRCLE / SHIELD / CHEVRON] silhouette, sharp mathematical lines, negative space cutout.
Background: Solid pure white (#FFFFFF), zero shadows, zero gradients.
Style: International Typographic Style, Paul Rand, Saul Bass minimalism.
Color mode: 100% monochrome black on white.
Avoid: Text, letters, words, photorealism, gradients, bevels, 3D effects, gray tones.
```

### Engine B: Nano Banana / Gemini (5-Component Flowing Formula)
```markdown
Subject: A bold minimalist vector brand mark depicting an abstract [METAPHOR] gesture.
Action: Standing isolated in sharp contrast with clean negative space cuts.
Location: Centered on an unblemished, solid pure white studio canvas.
Composition: Symmetrical square framing, bold graphic geometry, crisp vector edges, flat silhouette.
Style: High-contrast 2D modern corporate identity, stark black glyph, zero gradients, zero shadows.
```

---

## 3. Directional Exploration Prompting

Instead of asking AI for "a finished logo", use AI as an exploration sketchbook:
- *"Show 10 distinct ways a chevron can suggest forward velocity without drawing literal arrows."*
- *"Explore 8 negative space interactions between a shield and an open archway."*
- *"Generate 6 minimalist geometric abstractions of a vault door emphasizing stability."*
