# Fuls corpus transcription (Corpus of Indus Inscriptions, pages 28-453)

Current version: `fuls_corpus_v3.csv`. It is v2 plus 26 corrections on pages 28-70, made from sharp recaptures (`data/recap_28_70/`). It has 5,723 inscription lines from 4,617 artefacts at 76 sites, in printed book order.

## Columns

- `signs`: the reading, hyphen-separated Wells/Fuls sign numbers, left to right as printed. The book prints them for right-to-left reading.
  - `000` marks an eroded (hatched) block; `999` marks a gap.
  - `1`-`18` are short-stroke numerals; `31`-`37` are full-height strokes.
- `line`: the line number within the ID, in book order.
- `line_src`: the line number the readers gave.
- `source`:
  - `verify`: pages 28-176; every row was checked against the sharp Wells chart.
  - `agreed`: two independent readers agreed.
  - `adjudicated`: a third reader settled a dispute.
  - `+review`: corrected in the final review.

## How it was made

1. Two independent readers read each page.
2. A third reader settled each dispute.
3. Pages read with the old blurry chart got a full re-check against the sharp chart.
4. A grid sweep confirmed 37 sign-617 pairs.
5. A coded template checker (`scripts/signcheck/signcheck.py`) ran with settings frozen on pages 177-236. Its accuracy on those pages was 98.4%.
6. Reviewers checked the checker's flags against the page images (`decisions_A.csv`, `decisions_B.csv`).

Build: `scripts/assemble_corpus.py`, then `scripts/apply_review.py`.

## Final checker run on v2 (`signcheck_v2/`)

- Coverage: pages 101-453.
- Agreement: the checker's best-matching drawing equals the reading for 97.6% of signs.
- Remaining flags: 20.
  - 13 are stroke numerals, where the checker is weak. Each was confirmed by counting pixel columns.
  - 7 are signs a reviewer judged the checker wrong on.
- Pages 28-70 were recaptured sharp. The checker ran on them: 96.6% of signs match, and the 7 remaining flags were each reviewed on the page and found wrong. Pages 71-100 come from the original captures. Every row there was checked by eye against the sharp chart.

## Known gaps

- The five rows that were cut off the original captures (IDs 860, 1291, 1340, 1755 and 1810, on pages 137, 177, 182, 221 and 228) were confirmed on full recaptures.
- Page 311 was read from separate images.
