# `/mark mint` — Master Delivery Matrix & Asset Packaging

Exports the complete, production-grade brand engineering suite locked to an 8x8 harmonic modular grid with WCAG-compliant design tokens.

---

## Philosophy

In numismatics and state guilds, *minting* is the terminal, irreversible act of stamping an approved design into currency for public circulation. In digital brand engineering, `/mark mint` transforms the approved vector into an immutable, multi-tier delivery system.

---

## The 3-Tier Responsive Delivery Package

```
dist/
├── lockups/
│   ├── full-lockup-light.svg      # 1024x256 locked to 8x8 harmonic grid (U=8)
│   ├── full-lockup-dark.svg       # 1024x256 with 0.975x optical erosion on dark ground
│   └── full-lockup-monochrome.svg # Pure 100% black silhouette baseline
├── icons/
│   ├── icon-512x512.svg           # Master unmasked primary icon (512x512)
│   ├── favicon-32x32.svg          # High-contrast micro mark for browser tabs
│   └── avatar-circle.svg          # Social profile circular mask preview
└── tokens/
    ├── tokens.css                 # CSS variables with WCAG contrast & Hidden Anchor audit
    └── color-tokens-audit.txt     # Luminance grounding report (Y <= 0.18, dY >= 0.35)
```

---

## The 8x8 Harmonic Modular Lockup Grid

- **Base Module**: $U = 8\text{px}$.
- **Canvas Dimension**: $1024 \times 256\text{px}$ ($128U \times 32U$).
- **Symbol Bounds**: $192 \times 192\text{px}$ ($24U \times 24U$), centered vertically at $Y = 32\text{px}$ ($4U$).
- **Symbol-to-Wordmark Gap**: $48\text{px}$ ($6U$).
- **Wordmark Start**: $X = 272\text{px}$ ($34U$), Baseline: $Y = 152\text{px}$ ($19U$).
- **Mathematical Benefit**: Eliminates subpixel rendering jitter across all standard responsive display ratios ($16\text{px}$, $32\text{px}$, $64\text{px}$, $128\text{px}$, $256\text{px}$).

---

## Execution
```bash
python3 scripts/export_matrix.py <svg_file> "<Brand Name>" <output_dir> \
  --dark-bg "#101B24" \
  --dark-mark "#88CBD0" \
  --erode 0.975
```
And generate tokens:
```bash
python3 scripts/color_tokens.py "#101B24" "#88CBD0" > <output_dir>/color-tokens-audit.txt
```

---

## Completion Criterion
3-tier responsive asset bundle written to destination directory: Tier 1 lockup locked to 8x8 modular grid, Tier 2 512px icon, Tier 3 32px favicon, dark card with 0.975x optical erosion, and `tokens.css` with Hidden Anchor luminance verified ($Y \le 0.18$).
