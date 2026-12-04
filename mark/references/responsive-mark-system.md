# Responsive Mark System: 3-Tier Hierarchy (2026 Standard)

> *"A logo that only works at one size is not ready for 2026."* — Tom Cargill, Satori Graphics

Modern brand systems cannot rely on a single monolithic asset. A brand mark must scale from a 16-pixel browser tab icon up to a stadium jumbotron without losing recognition.

---

## The 3-Tier Delivery Model

```
┌────────────────────────────────────────────────────────────────────────┐
│                        RESPONSIVE MARK HIERARCHY                       │
├──────────────────┬─────────────────┬─────────────────┬─────────────────┤
│ Tier             │ Target Sizes    │ Components      │ Primary Context │
├──────────────────┼─────────────────┼─────────────────┼─────────────────┤
│ Tier 1: Lockup   │ > 240px width   │ Mark + Typeface │ Web headers,    │
│                  │                 │ + Tagline       │ decks, signage  │
├──────────────────┼─────────────────┼─────────────────┼─────────────────┤
│ Tier 2: Icon     │ 64px – 240px    │ Isolated Symbol │ App store icon, │
│                  │                 │ (clean geometry)│ social avatar   │
├──────────────────┼─────────────────┼─────────────────┼─────────────────┤
│ Tier 3: Micro    │ 16px – 32px     │ High-contrast   │ Favicon, status │
│                  │                 │ silhouette      │ dot, mobile nav │
└──────────────────┴─────────────────┴─────────────────┴─────────────────┘
```

---

## Tier Specifications

### 1. Tier 1: Full Lockup
- **Structure**: Horizontal and vertical arrangements of the primary mark paired with custom typographic wordmark.
- **Rules**:
  - Wordmark kerning must be locked to integer SVG coordinates.
  - Clear-space boundary: minimum $0.5 \times X$ (where $X$ is the height of the mark) around all sides.
  - Taglines must drop automatically below 160px width.

### 2. Tier 2: Primary Icon Mark
- **Structure**: Isolated geometric symbol centered on a square canvas (`viewBox="0 0 512 512"`).
- **Rules**:
  - Symbol must occupy between 65% and 80% of the bounding canvas.
  - Must remain completely readable inside both square and circular masks.
  - Maximum 180 vector path nodes.

### 3. Tier 3: Micro Mark (The 16px Favicon Test)
- **Structure**: Extreme reduction of the mark. Thin lines are eliminated, inner negative spaces are exaggerated, and outer boundaries are reinforced.
- **Rules**:
  - Minimum stroke weight: 2px when viewed at 16x16.
  - Must survive the **Gaussian Blur Test** ($\sigma=2.5$): when squinted at, the overall silhouette contour must remain uniquely identifiable.
  - Exported as both multi-resolution `.ico` (16, 32, 48) and modern SVG favicon.

---

## Monochrome & Dark-Mode Invariant

1. **100% Black on White (`#000000` on `#FFFFFF`)**: Base geometry verification.
2. **100% White on Black (`#FFFFFF` on `#000000`)**: Reverse silhouette check (verify negative space does not invert into unrecognizable shapes).
3. **Contrast Compliance**: Minimum 4.5:1 WCAG contrast against background before any accent color is introduced.
