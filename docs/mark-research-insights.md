# /mark: consolidated insights from five logo-skill repos

Sources: kaankiziltug/logo-design-skill, Inkloom-art/inkloom, neonwatty/logo-designer-skill, fatihaydost/brand-identity-skill, and the kaankiziltug blog.

Ranked by impact ÷ effort. Items 1–3 depend on `explore`, which is not built yet. Item 13 depends on a lockup step, which is also not built.

## Adopt (ranked)

1. **Proof sheet.** One image: large mark, lockup, true 64/32/16 px strip, reverse. Extend `contact_sheet.py`. Feeds every later gate. (kaan, neonwatty, blog) — High impact, Med effort
2. **Stop-for-pick checkpoint.** At `explore` → `forge`, show greyscale concepts with one recommendation and stop until the user picks. `scout` and `fuse` present options and stop too. (kaan, blog, fatih) — High, Low
3. **Geometry gate** in `audit_silhouette.py`: near-miss angles (0.3–3° off clean), sub-shapes under 1/48 of canvas, fake white knockouts over colour, junction slivers. Deterministic, so it can fail a build. (kaan) — High, Med
4. **Critique format.** Fatal-flaw first: one fatal flaw outweighs any score, and each symptom maps to a cause and a fix. Each assertion carries a label: `measured`, `judgement`, or `research`. Include a borrowed-shape test: does the mark carry a true fact about the brand, or a generic shape? (kaan, fatih, inkloom, blog) — Med, Low
5. **Scripted peer test.** Render the mark beside 3–4 real exemplars at equal size, as a script step in `critique.md`. Use licence-safe paths only. (kaan) — Med-High, Med
6. **SVG hygiene gate** in `audit`: reject script, style, foreignObject, animate, external href or url(), data URIs, editor metadata. Require a viewBox with no fixed width or height. (neonwatty) — Med, Low
7. **Mint export.** Emit `logo.svg` and `icon.svg` from a stable `#icon` group, with `icon-16/32/64` PNGs. Use stable `icon` and `wordmark` group IDs so iterations diff cleanly. Gate a kept file's sha256 across builds in `distill` and `mint`. (neonwatty, fatih) — Med, Med
8. **One-defect-per-round cap** in `hone`: name one defect per mark per round, max two rounds. (fatih, blog) — Med, Low
9. **Negative trigger evals.** Add a `should_trigger` set with near-miss negatives (favicon 404, app UI colours) so the router stops over-firing. Add `evals/`. Confirm a CI exists to run it in first. (fatih, kaan) — Med, Med-High
10. **Dated cliché list** with brief-grounded reasons. Flags, not bans. Using a flagged item needs a `why` tied to the brief. Feeds `SKILL.md` section 4. Copy the mechanism and expiry rule, not the list. (fatih, blog) — Med, Med
11. **Status line** in `SKILL.md`: which steps are deterministic checks and which are judgement. (inkloom) — Low, Low
12. **Leave unknowns null.** Never invent CMYK or Pantone values in `mint` colour tokens. (fatih) — Low, Low
13. **Wordmark rule.** One ownable detail plus a designed small mark, never plain type with a letter favicon. Defer until a lockup step exists. (fatih) — Med, Med
14. **Shared radii.** Name it as a rule in the lexicon, cross-linked from `hone.md`. (inkloom) — Low, Low

## Avoid

- **Third-party logos and library statistics.** Do not ship trademarked logo files. Reference external libraries by path or env var. Kaan's p95 anchors and colour-count warnings come from a tech-skewed library; keep them as info only.
- **Subjective scores and mental checks.** Kaan's /50 scorecard, Fatih's numeric critique, and Neonwatty's "test this mentally" add false precision. Keep scripted pass/fail gates, including the 16px blur gate.
- **Colour-first and gradients.** Gradients on request and palette roles break the monochrome invariant.
- **Subagent fan-out and protocol sprawl.** Neonwatty runs parallel agents with `bypassPermissions` and pastes full SVGs into prompts; check `/mark scout`'s permission mode. Its about 3,000 lines of receipt and lock machinery is not to be ported.
- **Unverified citations and model-specific data.** Fatih's arXiv references and "IntroSVG, CVPR 2026" were not checked. His cliché list was measured on named models.
- **Marketing copy as spec, and documenting unbuilt commands.** Inkloom's construction rules live only in README and page text; keep rules in `references/` where scripts can test them. Do not document `/mark explore` or `/mark refine` as working until they exist. Mockup boards and traffic pipelines (Kaan's `presentation_board.py`) are scope creep.

## Where /mark is already ahead

- Hard gates: 180-node cap, monochrome invariant, 16px blur (σ=2.5), fill ratio.
- Paterson's 10 laws and 0.975x dark-surface erosion, with no equivalent in any other repo.
- BRAND.md tribe layer, lexicon, and three-tier 8x8 lockup system.
- WCAG and luminance solver in `color_tokens.py`.
- Positive targets paired with every ban.
