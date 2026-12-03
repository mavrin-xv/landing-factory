# Build your own canon

This pack ships one team's taste as a working example: the warm paper palette and serif display font in the page skeleton, the banned word lists and word limits in the copy lint, the section order in the skeleton, the CRO weights and the grade lines. The scripts, the round loop and the gates are the part to keep. Everything in the table below is meant to be replaced with rules taken from your own pages and your own results.

## What is baked in

| File | What it holds | Slot that overrides it |
|---|---|---|
| `templates/page/css/site.css`, the `:root` block | colors, fonts, radius, base size, spacing step | a theme file (`templates/theme.example.json`), written in by `apply_theme.py` |
| `skills/landing-design/scripts/design_lint.py` | accent limit, font limit, eyebrow rule, what counts as a visual | `design_lint` in a canon file (`templates/canon.example.json`), `--config` |
| `skills/landing-design/references/design-canon.md` | design rules in prose | your own copy of the file; the numbers live in the canon file |
| `skills/landing-copy/scripts/copy_lint.py` | hype, urgency and promise lists, generic CTA labels, H1 and hero limits | `copy_lint` in the canon file, `--config` |
| `skills/landing-copy/references/copy-canon.md`, `copy-gate.md` | voice rules and the seven scoring anchors | your own copy of the files |
| `skills/landing-factory/references/skeleton.md`, `templates/page/index.html` | section order for a cold one-offer page | your order in `architecture.md`, then the template |
| `skills/cro-audit/scripts/cro_score.py`, `references/rubric.md` | 12 weights, the first-screen gate, grade lines | `cro_score` in the canon file, or `--weights` |
| `skills/cro-audit/references/page-jobs.md` | which dimensions matter per page job | your own copy of the file |

Precedence in every script: a command-line flag, then the canon file, then the built-in default. A key you leave out keeps its default. Keep one canon file and one theme file per brand, next to the project.

## Recipe: from a screenshot or URL to this pack's theme file

Inputs: 2 or 3 pages whose look you want, as URLs or saved HTML. Keep one more page aside for the test.

1. Run recon on each: `python3 skills/reference-recon/scripts/recon.py <url> out --name a` (then `b`, `c`). Each run writes `out/<name>-recon.json` with fonts, colors, backgrounds and radii counted per element.
2. Merge them into a draft: `python3 skills/reference-recon/scripts/recon_theme.py out/a-recon.json out/b-recon.json out/c-recon.json --out theme.json`. Pass `--accent "#hex"` or `--display "Family, serif"` to force your brand values over what was measured.
3. Open `out/a-390.png` next to `theme.json` and correct the draft by eye. The tokens are `ink` (text), `paper` (background), `card` (surface), `muted`, `line` (border), `accent`, `radius`, `display` and `text` (font families), `base` (body size) and `step` (spacing step; section paddings, card paddings and grid gaps are multiples of it).
4. Only a screenshot, no URL? Skip steps 1 and 2: copy `templates/theme.example.json` and fill the eleven tokens from the image.
5. Write it into the page: `python3 skills/landing-design/scripts/apply_theme.py theme.json site/css/site.css`.
6. Check: `python3 skills/landing-design/scripts/design_lint.py site/index.html --theme theme.json`. `theme-drift` fails when the CSS and the theme disagree; `off-theme` lists colors that bypass the tokens.

Not in the theme, edit by hand in `templates/page/css/site.css`: the heading and number sizes (`h1`, `h2`, `.price`, `.stat`, in px, mobile and the 820 block), the pill button (`.btn`, `border-radius: 999px`), the round step marker (`50%`) and the small fixed paddings inside buttons, tiles and logo cells. The two smaller radii (logo cells, quotes) follow `radius` as `calc(var(--radius) - 4px)` and `calc(var(--radius) - 8px)`. `examples/northwind-roasters/site/css/site.css` uses the same tokens and rules as the template.

Test: build one section with the new theme, screenshot it at 390 with `shot.py`, and put it next to the page you kept aside. If a person cannot say the two share a brand, fix the tokens, not the layout. On a reskin of someone else's page, take their order and jobs only; the theme comes from your own brand.

## Recipe: your voice and banned list

Inputs: 5 to 10 pages or emails that sold for you, and 3 drafts you rejected. Keep 2 of the good ones aside.

1. Copy `templates/canon.example.json` to `canon.json` in the project.
2. Read the rejected drafts and mark every word you would cut. Add them to `copy_lint.hype`. Entries are whole-word patterns, so `"turbo\\w*"` catches every ending. Remove shipped entries your market uses plainly.
3. Count the H1 and the first paragraph of each good page. Set `h1_max_words` and `hero_sub_max_words` to the longest that still worked.
4. Add the unit words your numbers carry to `number_units` (for example `"kg"`, `"seats"`), so the facts check reads them as one number.
5. Rewrite `skills/landing-copy/references/copy-canon.md` in your words: who is speaking, sentence length, what a claim needs. For a full voice profile from samples, the `voice-extractor` skill in the `anti-slop-kit` pack does this step.
6. Run `python3 skills/landing-copy/scripts/copy_lint.py site/index.html --facts facts.md --config canon.json`.

Test: lint the 2 pages you kept aside. Good pages should pass with at most a warning; the rejected drafts should fail. If a good page fails, the list is too strict.

## Recipe: section order from your best pages

Inputs: 3 to 5 of your pages with known results, at least one weak. Keep one aside.

1. Run `recon.py` and then `python3 skills/reference-recon/scripts/ref_map.py out/<name>-recon.json --out <name>-map.md` on each.
2. Put the maps side by side. Write down the order of jobs the strong pages share and the block the weak page lacks or misplaces.
3. Replace the table in `skills/landing-factory/references/skeleton.md` with that order, one job per row, and reorder the sections in `templates/page/index.html` to match.
4. If your pages label sections with small text above headings more often, raise or lower `design_lint.eyebrow_per_sections`. If your visuals use other class names, add them to `design_lint.visual_classes`.

Test: map the page you kept aside against the new skeleton. Every block should land on a row. A block with no row is either a missing job in your skeleton or a block to cut.

## Recipe: audit weights and grade lines

Inputs: 6 or more pages you have run traffic to, with their conversion rates from one traffic source. Keep 2 aside.

1. Score each page with the anchors in `skills/cro-audit/references/rubric.md` and run `python3 skills/cro-audit/scripts/cro_score.py cro-scores.json`.
2. Rank the pages by total and by real conversion rate. Where the two orders disagree, find the dimension that explains it and move weight toward it in `cro_score.weights`.
3. Set `gate` to the dimensions your failed pages had in common, and `gate_share` to the share your worst acceptable page earned on them.
4. Set `grades` so the pages you would ship again sit at B or above.
5. Update the weight column in `rubric.md` to match; the script reads the JSON, the Markdown is for the reviewer.
6. Run with `--config canon.json`.

Test: score the 2 pages you kept aside before looking at their numbers. The order by total should match the order by conversion rate. Six pages is a small sample; treat the weights as a working guess and say so in reports.

## When to recalibrate

- A rebrand, a new font or a new accent: rebuild the theme file and run `apply_theme.py`.
- A new traffic source or page job: check the section order and the gate dimensions again.
- The lint fails copy the owner approved, or passes copy the owner rejected, twice in a row: fix the list that same day.
- Every 10 shipped pages, or once a quarter: rerun the weights recipe with the new results.
- A new market or language: the hype list and the word limits do not carry over. Add your language's hype words with the voice recipe above. The proof finder in `first_screen.py` (`PROOF_RX`) and the generic CTA list are English too: on another language read the proof check as a manual judgement, or add your words to `PROOF_RX` in the installed copy.

## The shared method

The loop behind every recipe here (collect, extract, write the slot, test on held-out samples, recalibrate) is described once for all packs: https://github.com/mavrin-xv/agent-skill-packs/blob/main/docs/build-your-own-canon.md
