# Indus script: step-by-step structural analysis

## Data
`data/25_Undeciphered(Indus).csv` and `data/Keylist_Undeciphered_Indus.pdf` come unmodified from the S2 Data archive of
Ashraf, Md. I., & Sinha, S. (2018). The "handedness" of language: Directional symmetry breaking of sign usage in words. *PLOS ONE* 13(1): e0190735. https://doi.org/10.1371/journal.pone.0190735 (S2 Data: https://doi.org/10.1371/journal.pone.0190735.s010).
Licence: Creative Commons Attribution 4.0. The sequences derive from the ICIT database of Bryan K. Wells and Andreas Fuls; sign numbers follow Wells.
SHA-256 of the downloaded archive: 7b5e7d5243ef34fe3a5990be879c02f24664bf8b07fe427b2942e6611005f688
SHA-256 of the CSV: 140a61e57dfaccd15867d9a00141f180a38080141b0ad18bb4262c782024f186

1,837 complete single-line texts, 8,359 sign occurrences, 568 sign types.

## Step 2a: position and context
`python3 scripts/step2_structure.py "data/25_Undeciphered(Indus).csv" results/step2a`

Texts are reversed into reading order (right to left) before analysis; pass `--as-stored` to skip that.
Outputs: `position_profile.csv`, `variant_candidates.csv`, `summary.json`.

## Step 2b: Kober-style ending alternations
`python3 scripts/step2b_kober.py "data/25_Undeciphered(Indus).csv" results/step2b_full 2000 1 full`
(and `... results/step2b_k2 2000 1 2`, `... results/step2b_k1 2000 1 1`).
Stem = all signs before the closing sign (full) or only the 2 or 1 signs just before it. 2,000 shuffles of closing signs across texts give the chance baseline.

Caveat (independent check): the `full` stem mode is degenerate. The corpus has no duplicate texts, so any full stem seen twice must carry two different endings; the alternation count there equals its maximum by construction. Use `k2` and `k1` only. Surviving pairs after Bonferroni correction (20,000-shuffle check): k2 400/621, 90/679; k1 140/590.
Supporting statistic: uncertainty of the closing sign given the sign before it is 1.60 bits in the real texts vs 2.65 bits when closing signs are shuffled (4.63 bits with no context).

## Step 2c: known writing systems as controls
`data/controls/` holds the other 24 word lists from the same PLOS ONE S2 archive (CC BY 4.0, unmodified).
Run: copy the Indus CSV into `data/controls/` too, then `python3 scripts/step2c_controls.py data/controls results/step2c`.
Each control is sampled to match the Indus length distribution (2 to 13 signs). Caveat: controls are single words; Indus rows are whole texts. No non-linguistic sign system is included yet.

Independent check of 2c (all values reproduced within sampling noise):
- Indus subsampled to 1,300 texts keeps alternation_ratio 0.76 to 0.81, so sample size does not drive the result.
- Sign 740 (the jar) closes 647 of 1,837 texts. Without those texts, Indus alternation_ratio is 0.913, inside the control range; closing_lock stays 0.62.
- alternation_ratio is uninformative for alphabets (25 to 40 signs): it sits at or near 1.000 by construction.
- Controls are single words; Indus rows are whole formulaic texts. A text-level control is needed before reading these as linguistic structure.

## Step 2d: text-level control, Mesopotamian seal legends
Source: CDLI bulk data (github.com/cdli-gh/data, August 2022), files not committed (87 MB and 155 MB):
cdliatf_unblocked.atf SHA-256 2896ec253767fa07fcaa5424af6fc25d6a047dc30b99c95f99d57ce75384d836
cdli_cat.csv SHA-256 2e3232f75325b61c4d1e788d4d8c074c6230a947aed422110f9f35a6e353d09c
Download: https://media.githubusercontent.com/media/cdli-gh/data/master/<file>
Run: `python3 scripts/step2d_seal_control.py cdliatf_unblocked.atf cdli_cat.csv "data/25_Undeciphered(Indus).csv" results/step2d`

Independent check of 2d: counts and Indus values reproduce; seal lock and alternation come out about 0.01 lower. The headline match (0.60 vs 0.60) is an artifact of sample size and length matching: plug-in conditional entropy is biased by sample size. Like for like (n=705, both on the seal length profile): closing_lock Indus 0.509 vs seals 0.554; alternation 0.785 vs 0.731. The robust difference is the commonest closing sign's share: Indus 0.44 (sign 740) vs seals 0.05. Caveats: seal tokens are syllable readings, so the seal "lock" mostly reflects spelling within the final name or title; 96% of complete seals are Ur III.
