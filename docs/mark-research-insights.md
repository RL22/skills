# /mark: actionable insights from five logo-skill repos

Sources: kaankiziltug/logo-design-skill, Inkloom-art/inkloom, neonwatty/logo-designer-skill, fatihaydost/brand-identity-skill, and the kaankiziltug blog.

## Adopt (ranked)

1. **Hard concept checkpoint.** Show greyscale concepts with one recommendation, then stop until the user picks. Add it between `explore` and `forge`. (kaan, blog, fatih)
2. **Concept sheet script.** One image: mark at large size, lockup, true 64/32/16 px renders, one-line idea per concept. Extend `contact_sheet.py`. (kaan, neonwatty)
3. **Scripted peer test.** Render the mark beside 3–4 real exemplars at equal size. Put it in `critique.md` as a script step, not prose. (kaan)
4. **Letter test and junction check** in `audit`: customised letters must read as intended; junctions free of notches and slivers. (kaan)
5. **Geometry checks** added to `audit_silhouette.py`: near-miss angles (0.3–3° off clean), sub-shapes under 1/48 of canvas, fake white knockouts over colour. (kaan)
6. **Fatal-flaw rule** in `critique.md`: one fatal flaw outweighs any score; each symptom maps to a cause and a fix. (kaan)
7. **Negative trigger evals.** Add a `should_trigger` set with near-miss negatives (favicon 404, app UI colours) so the router stops over-firing. Add `evals/` and a CI smoke test. (fatih, kaan)
8. **Dated cliché list with brief-grounded reasons.** Flags, not bans. Using a flagged item needs a `why` tied to the brief. Feeds `SKILL.md` section 4. (fatih, blog)
9. **Claim labels** on `critique` output: each assertion is `measured`, `judgement`, or `research`. (fatih)
10. **One-defect-per-round cap** in `hone`: name one defect per mark per round, max two rounds. (fatih, blog)
11. **Hand over, don't pick,** in `scout` and `fuse`: present options and stop. (fatih)
12. **Shared radii** as a named rule in the lexicon, cross-linked from `hone.md`. (inkloom)
13. **Borrowed-shape test** in `critique.md`: does the mark carry a true fact about the brand, or a generic shape? (inkloom, blog)
14. **Status line** in `SKILL.md`: which steps are deterministic checks and which are judgment. (inkloom)
15. **Icon family split at export** in `mint`: `logo.svg` plus `icon.svg` from a stable `#icon` group, with `icon-16/32/64` PNGs. (neonwatty)
16. **Favicon strip** in every proof: 64/32/16 px renders next to the mark, in `critique` and `hone`. (neonwatty, blog)
17. **SVG hygiene gate** in `audit`: reject script, style, foreignObject, animate, external href or url(), data URIs, editor metadata. Require a viewBox with no fixed width/height. (neonwatty)
18. **Stable group IDs** (`icon`, `wordmark`) so iterations diff cleanly. Enforce in `hone` and `mint`. (neonwatty)
19. **Kept-asset gate** in `distill` and `mint`: a kept file's sha256 must not change across a build. (fatih)
20. **Leave unknowns null.** Never invent CMYK or Pantone values in `mint` colour tokens. (fatih)
21. **Wordmark rule**: one ownable detail plus a designed small mark, never plain type with a letter favicon. (fatih)

## Avoid

- **Shipping third-party logos.** Kaan's repo bundles about 1,400 trademarked files. Reference external libraries by path or env var only.
- **Library statistics as targets.** Kaan's p95 anchors and colour-count warnings come from a tech-skewed library. Keep them as info only.
- **Summed subjective scores.** Kaan's /50 scorecard and Fatih's numeric critique add false precision. Keep pass/fail gates.
- **Mental legibility checks.** Neonwatty's "test this mentally" is vibes. Keep the scripted 16px blur gate.
- **Gradients on request.** Neonwatty permits them; that breaks the monochrome invariant.
- **Colour-first marks.** Fatih's palette roles conflict with the invariant.
- **Bypass-permission subagent fan-out.** Neonwatty runs parallel agents with `bypassPermissions` and pastes full SVGs into prompts. Check `/mark scout`'s permission mode.
- **Protocol sprawl.** Neonwatty's about 3,000 lines of receipt and lock machinery. Do not port.
- **Unverified citations.** Fatih's arXiv references and "IntroSVG, CVPR 2026" were not checked. Do not import them.
- **Model-specific data.** Fatih's cliché list was measured on named models. Copy the mechanism and its expiry rule, not the list.
- **Marketing copy as spec.** Inkloom's construction rules live only in README and page text. Keep rules in `references/` where scripts can test them.
- **Documenting unbuilt commands as working.** Applies to `/mark explore` and `/mark refine` until they exist.
- **Mockup boards and traffic pipelines.** Kaan's `presentation_board.py` and traffic workflow are scope creep.

## Where /mark is already ahead

- Hard gates: 180-node cap, monochrome invariant, 16px blur (σ=2.5), fill ratio.
- Paterson's 10 laws and 0.975x dark-surface erosion, with no equivalent in any other repo.
- BRAND.md tribe layer, lexicon, and three-tier 8x8 lockup system.
- WCAG and luminance solver in `color_tokens.py`.
- Positive targets paired with every ban.
