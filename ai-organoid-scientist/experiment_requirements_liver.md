# Mandatory analysis requirements (liver organoid vs tissue)

Whatever the research idea, every comparison between organoid cells and tissue cells in this project must follow these
rules. Results that break them will be sent back by the science reviewer.

## Data facts (check them in the files and print the real counts; do not copy numbers from this text)
- `heoca_liver_labeled` (organoids): column `level_2` gives the cell class: "hepatocytes" (their `cell_type` is
  "hepatoblast"), "biliary cells", "stellate cells" and a few rare classes. Columns `publication` (source study) and
  `donor_id` allow per-study / per-donor analysis.
- `census_liver_tissue` (healthy tissue, all disease = normal, all single cells): `cell_type` has adult hepatocytes
  ("hepatocyte", "periportal region hepatocyte", "midzonal region hepatocyte", "centrilobular region hepatocyte"),
  "hepatoblast" (fetal), "cholangiocyte", "intrahepatic cholangiocyte", "hepatic stellate cell" and others.
  `development_stage` separates fetal (e.g. "Carnegie stage ...") from adult stages. It has NO donor or study column.
- `hlica_liver_primary` (healthy tissue): has study (`dataset_id`) and donor columns; use it for per-study tissue results.
- `heoca_liver_organoid` (older organoid sample) has no fine labels; do not use it for cell-type-matched comparisons.

## Rules
0. **Check the data before using it.** For every input matrix print: whether the values are whole numbers, the maximum
   value and the fraction of zeros. Normalize only raw counts; if values are already normalized or log-transformed,
   say so and do not normalize again.
1. **Like with like.** Compare matching cell classes only: organoid "hepatocytes" vs adult tissue hepatocytes, and
   separately vs fetal tissue hepatoblasts; organoid "biliary cells" vs tissue cholangiocytes; organoid "stellate cells"
   vs tissue stellate cells. Never compare all organoid epithelial cells with tissue hepatocytes. Print the number of
   cells in every group used.
2. **Same genes on both sides.** Use the genes present in both files (after any filtering) and print how many.
3. **Chance level (null).** Report what the score gives by chance: permute gene labels in one dataset (at least 200
   permutations) and also compute the score for a mismatched pair (e.g. organoid stellate cells vs tissue hepatocytes).
4. **Ceiling.** Report the best score achievable with this data: split the tissue group into two random halves (or two
   HLiCA studies) and score them against each other.
5. **Place the result between floor and ceiling.** Report observed, null and ceiling side by side, and
   (observed - null) / (ceiling - null).
6. **Per study.** Report organoid results per `publication` (groups with at least 200 cells) and leave one publication
   out at a time. Use HLiCA studies for per-study tissue results. Do not pool everything only.
7. **Thresholds.** Fix any threshold in advance and/or show the full curve over thresholds. Never "tune" a threshold by
   maximising a score that can only increase with it.
8. **Uncertainty.** Bootstrap over cells, donors or studies, never over gene pairs or other items that share data.
9. **Real numbers only.** Every number in results and figures must be printed by code that read the data files. No
   random, simulated or hard-coded values; no numbers copied from this text or the idea.
10. **Negative results are fine.** If the organoid score is no better than chance, say so plainly.

## Coding pitfalls seen in earlier attempts (avoid them)
- Organoid cell classes are in `level_2` (e.g. "hepatocytes"), not in `cell_type` (which says "hepatoblast").
- Select the shared genes FIRST, then subset every matrix to them, so all arrays have the same gene order and length.
- Compare datasets over GENES using pseudobulk means per group/donor/study; never correlate cell vectors from two
  different datasets (they have different numbers of cells).
- Convert sparse matrices to dense (`.toarray()`) or CSR after slicing; COO matrices cannot be indexed.
- Drop genes with zero variance in a group before computing correlations, and drop donors/groups with no cells of the
  needed type; print how many were dropped. Use NaN-aware functions and print the count of NaN values.
- A null model must change the thing being tested (e.g. shuffle gene labels of the expression data), so the null
  distribution actually differs from the observed value.
- Start every script with `import os, numpy as np, pandas as pd, torch` (the device line needs torch).
- Convert data columns to numbers before any math (`pd.to_numeric(..., errors="coerce")`, `.astype(float)`); arrays of
  dtype object cause errors.
- Before using a cell type, group, donor or study, check that it has cells; skip and report the ones that are missing
  instead of letting a whole column become NaN. Report "not computable" rather than NaN results.
