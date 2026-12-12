# Mandatory analysis requirements (multi-organ organoid atlas)

Whatever the research idea, every analysis in this project must follow these rules. Results that break them will be sent back
by the science reviewer.

## Data facts (check them in the files and print the real counts; do not copy numbers from this text)
- `heoca_all_organoids`: organoid cells from all HEOCA organoid types. Organ in `tissue` (21 values) and `detail_tissue`;
  study in `publication`; donor in `donor_id`; cell classes in `level_1` (5 values) and `level_2`, and `cell_type`; stem-cell
  source in `derive` (PSC, ASC, FSC); culture time in `time`; transplanted organoids marked in `protocol`; technology in `assay`.
  This is the whole atlas (about 806,000 cells, no sampling), so cell counts and cell-type proportions are real everywhere.
  It is large: load it once per script, then subset.
- The liver files (`heoca_liver_labeled`, `hlica_liver_primary`, `census_liver_tissue`) are available only for liver questions;
  primary tissue exists only for liver.
- Five GEO bulk RNA-seq datasets of liver organoids (listed in the topic with their sample labels and scale) can be used to
  check single-cell findings; their scale (raw counts or log) is stated there, so check it before normalizing.

## Rules
0. **Check the data before using it.** For every input matrix print: whether the values are whole numbers, the maximum
   value and the fraction of zeros. Normalize only raw counts; if values are already normalized or log-transformed,
   say so and do not normalize again.
1. **Like with like.** When comparing organs, compare matching cell classes (the same `level_1`/`level_2`/`cell_type`), not
   whole organoids with different cell mixtures. Print the number of cells in every group used.
2. **Separate organ from study.** Organ, study, protocol, `derive` and `time` are entangled (most organs come from few
   studies). Show how many studies support each organ-level claim, use only organs with at least 2 studies for organ-level
   conclusions, and hold out whole studies (leave one publication out) when testing whether a finding generalizes.
3. **Chance level (null).** Report what the score gives by chance: permute the label being tested (organ, cell class) within
   the appropriate blocks (for example within study), at least 200 permutations.
4. **Ceiling where possible.** Report the best achievable score, for example agreement between two halves of the same study.
5. **Proportions.** Cell-type proportions are real, but they differ between studies for technical reasons (dissociation,
   protocol, sorting). Compare proportions per study or donor (one value per study or donor), not over pooled cells.
6. **Thresholds.** Fix any threshold in advance and/or show the full curve over thresholds. Never "tune" a threshold by
   maximising a score that can only increase with it.
7. **Uncertainty.** Bootstrap over studies, donors or cells, never over gene pairs or other items that share data.
8. **Real numbers only.** Every number in results and figures must be printed by code that read the data files. No
   random, simulated or hard-coded values; no numbers copied from this text or the idea.
9. **Negative results are fine.** If an effect is no larger than chance or than study-to-study differences, say so plainly.

## Coding pitfalls seen in earlier attempts (avoid them)
- Start every script with `import os, numpy as np, pandas as pd, torch` (the device line needs torch).
- The file is large (about 806,000 cells): keep matrices sparse (CSR); subset to the needed cells and genes BEFORE any
  `.toarray()`; never densify the whole matrix.
- Select the shared genes FIRST, then subset every matrix to them, so all arrays have the same gene order and length.
- Compare groups over GENES using pseudobulk means per group/study/donor; never correlate cell vectors from different groups.
- Convert data columns to numbers before any math (`pd.to_numeric(..., errors="coerce")`, `.astype(float)`); arrays of
  dtype object cause errors. Columns such as `time` contain text like "14day", "late" or "nan".
- Before using a cell class, organ, study or donor, check that it has cells; skip and report missing ones instead of letting
  a column become NaN. Drop zero-variance genes before correlations; use NaN-aware functions and print NaN counts.
  Report "not computable" rather than NaN results.
- A null model must change the thing being tested, so the null distribution actually differs from the observed value.
