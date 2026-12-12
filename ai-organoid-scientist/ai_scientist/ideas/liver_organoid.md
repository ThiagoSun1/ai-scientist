# Title: Computational Analysis of Public Liver Organoid Datasets

## Keywords
liver organoids, hepatocyte-like cells, maturation, transcriptomics, GEO, NCBI, reproducibility

## TL;DR
Using only public NCBI GEO expression datasets, can we find reproducible computational signals of liver organoid maturation or protocol quality, and do they hold across independent studies?

## Abstract
Liver organoid culture protocols differ widely in medium composition, differentiation duration and cell source, and public GEO datasets are rarely compared against one another. This project asks computational questions that can be answered with public data alone: for example, whether a small gene panel predicts differentiation or maturation state in one study and transfers to another, how strongly batch and platform effects limit cross-study comparison, or which culture factors recorded in sample metadata are associated with hepatocyte marker expression. Every experiment must run on real, downloaded public datasets (no synthetic substitutes), report held-out or cross-study results with all baselines actually executed, and state clearly what the small sample sizes can and cannot support.

## Constraints for proposed experiments
- Data: only real public datasets retrievable from NCBI (GEO series matrix or processed count tables). Do not invent accessions or dataset names.
- Compute: single GPU or CPU, minutes to a few hours per experiment, small models (regularized linear models, tree ensembles, small MLPs).
- Evaluation: use leave-one-study-out or leave-one-batch-out splits where possible; report uncertainty (repeated splits or bootstrap), not a single number.
- Honesty: every baseline or comparison reported in the paper must have been run by the experiment code. Never report numbers that were not produced by it.

<!-- DATA-SECTION-START -->

## Available data (already downloaded; propose ONLY experiments these datasets can answer)

PRIMARY data: single-cell RNA-seq (use these first)
- heoca_liver_organoid: HEOCA v1.0 human liver/biliary organoid cells. 40,000 cells x 8,000 genes.
    cell_type (18 values): epithelial cell (23667), hepatic stellate cell (9610), hepatoblast (6420), endothelial cell (105), stem cell (62), enteroendocrine cell (56)
    level_1 (3 values): epithelial (30259), mesenchymal (9636), endothelial (105)
    disease (1 values): normal (40000)
    tissue_type (1 values): organoid (40000)
    dataset_id (14 values): Sampaziotis_Science_2021 (4788), Guan_NatCommun_2021 (4763), Blutt_LiverPhys_2021 (4759), Zhang_JH_2023 (4735), Velazquez_CellSyst_2021 (4717), Wesley_NatCellBio_2022 (4066)
    donor_id (32 values): Guan_NatCommun_2021_Control_C24 (4763), Thispaper_Thispaper_2023_fetal_liver_organoids (3435), Ouchi_CellMet_2019_Human_liver_organoids (3396), Velazquez_CellSyst_2021_GSM4830979_DesLO_D17 (2425), Ogawa_NatCommun_2021_GSM5335529_3D_cholangiocyte (2394), Velazquez_CellSyst_2021_GSM4830978_FeLO_D17 (2292)
    assay (4 values): 10x 3' v3 (20040), 10x 3' v2 (17013), CEL-seq2 (2811), Smart-seq (136)
    development_stage (1 values): unknown (40000)
- hlica_liver_primary: HLiCA v1.0 healthy human liver tissue cells (primary tissue, scRNA and snRNA). 40,000 cells x 8,000 genes.
    cell_type (38 values): hepatocyte (6208), periportal region hepatocyte (4730), natural killer cell (3384), CD8-positive, alpha-beta T cell (3350), classical monocyte (2359), centrilobular region hepatocyte (2180)
    author_cell_type (48 values): Periportal Hepatocyte (4730), Ribosomal+ Hepatocyte (4668), CD8 T Cell (3350), Classical Monocytes (2359), Pericentral Hepatocyte (2180), Periportal LSEC (1911)
    disease (1 values): normal (40000)
    tissue_type (1 values): tissue (40000)
    dataset_id (8 values): Watson_2025 (5000), Narmada_2024 (5000), Thomann_2026 (5000), Henderson_unpublished (5000), Guilliams_2022 (5000), MacParland_2018 (5000)
    donor_id (110 values): C41 (4386), H02 (4101), MA_2022_2 (1857), MA_2022_1 (1683), C70 (1536), C72 (1252)
    assay (3 values): 10x 3' v3 (24438), 10x 3' v2 (13920), 10x 5' v1 (1642)
    development_stage (49 values): prime adult stage (4796), 41-year-old stage (4386), adult stage (4101), 52-year-old stage (3540), seventh decade stage (2752), young adult stage (2218)
- census_liver_tissue: Primary human liver tissue cells from CELLxGENE Census (liver cell types, provided 357k-cell file). It may share source studies with hlica_liver_primary, so check dataset_id before treating the two as independent.. 38,691 cells x 8,000 genes.
    cell_type (17 values): hepatic stellate cell (2700), intrahepatic cholangiocyte (2700), cholangiocyte (2700), centrilobular region hepatocyte (2700), Kupffer cell (2700), endothelial cell of pericentral hepatic sinusoid (2700)
    disease (1 values): normal (38691)
    assay (4 values): 10x 3' v2 (19781), 10x 3' v3 (8963), 10x 5' v1 (6757), 10x 5' v2 (3190)
    development_stage (41 values): prime adult stage (10842), young adult stage (7308), unknown (5093), juvenile stage (5-14 yo) (2269), late adult stage (1866), 36-year-old stage (1538)
- heoca_liver_labeled: HEOCA liver / bile duct / gallbladder organoid cells with level_1/level_2 annotation (hepatocyte-like, biliary, stellate), donor and publication. 33,421 cells x 8,000 genes.
    cell_type (19 values): epithelial cell (18523), hepatic stellate cell (8237), hepatoblast (6166), endothelial cell (224), stem cell (83), enteroendocrine cell (56)
    level_1 (3 values): epithelial (24914), mesenchymal (8283), endothelial (224)
    disease (1 values): normal (33421)
    tissue_type (1 values): organoid (33421)
    dataset_id (11 values): Zhang_JH_2023 (5275), Velazquez_CellSyst_2021 (5123), Guan_NatCommun_2021 (4838), Ouchi_CellMet_2019 (4297), Wesley_NatCellBio_2022 (3237), Sampaziotis_Science_2021 (3046)
    donor_id (23 values): Guan_NatCommun_2021_Control_C24 (4838), Ouchi_CellMet_2019_Human_liver_organoids (4297), Thispaper_Thispaper_2023_fetal_liver_organoids (3000), Velazquez_CellSyst_2021_GSM4830979_DesLO_D17 (2856), Velazquez_CellSyst_2021_GSM4830978_FeLO_D17 (2267), Wesley_NatCellBio_2022_Hepatoblast_organoids_treated_with_hepatozyme (1802)
    assay (4 values): 10x 3' v3 (16399), 10x 3' v2 (15418), CEL-seq2 (1432), Smart-seq (172)
    development_stage (1 values): unknown (33421)

Beyond these files, the agent may query CELLxGENE Census for more human cells (other tissues or cell types) through a provided helper. Ideas may therefore also use Census data, but nothing else.

SECONDARY data: bulk expression tables from GEO (use after the primary data)
- GSE126798: Human liver organoids; a patient-derived primary model for HBV Infection, Replication and Related Hepatocellul. 25 samples, 5000 genes (raw counts).
    label 'tissue': nan (n=16); liver (n=9)
- GSE317876: A multi-stage transcriptomic resource of Artemisitene (ATT) for enhancing liver organoid functionality and tre. 21 samples, 5000 genes (raw counts).
    label 'group_from_title': FFA_ConCtrl (n=3); FFA_FFAonly (n=3); FFA_FFA_ATT (n=3); HBorg_CON (n=3); HBorg_ATT (n=3); PHep_CON (n=3); PHep_ATT (n=3)
- GSE120145: Robust, long-term culture of endoderm derived hepatic organoids (eHEPOs) for disease modeling. 24 samples, 5000 genes (linear scale).
    label 'tissue': endoderm derived hepatic organoids (eHEPOs) (n=12); Endoderm (n=6); iPSC (n=6)
    label 'differentiation_status': eHEPO EM (n=6); eHEPO DM (n=6); Endoderm progenitor (n=6); iPSC (n=6)
    label 'genotype': ASS1 mutant (n=12); WT (n=12)
- GSE298576: Mass generation and long-term expansion of hepatocyte organoids from adult primary hepatocytes. 24 samples, 5000 genes (raw counts).
    label 'characteristics_0': tissue: Hepato-Biliary Organoids in Maturation Medium (n=6); tissue: Hepato-Biliary Organoids in Expansion Medium (n=6); tissue: Spheroids derived from Primary Human Hepatocytes (n=3); cell type: Primary human hepatocytes (n=3); tissue: Intrahepatic Cholangiocyte Organoids in Expansion Medium (n=3); tissue: Intrahepatic Cholangiocyte Organoids in Maturation Medium (n=3)
- GSE302458: Generation of expandable hepatocyte organoids with multipolar organization from human embryonic stem cells. 21 samples, 5000 genes (raw counts).
    label 'sample_group': G-heporg (n=3); S-heporg (n=3); with GA017 (n=3); with IL6 (n=3); with OSM (n=3); mature Day 6 (n=3); mature Day 12 (n=3)
    label 'group_from_title': G-heporg biol (n=3); S-heporg biol (n=3); with GA017 biol (n=3); with IL6 biol (n=3); with OSM biol (n=3); mature Day 6 biol (n=3); mature Day 12 biol (n=3)

Notes for the proposal:
- Single cells from one donor or dataset are not independent. Evaluate generalization by holding out whole donors or whole datasets (for example train on organoid cells and test on primary tissue), never random cells. In the bulk tables, all replicates of a condition must stay on the same side of a split.
- Label sets differ between studies. Cross-study questions need a label that can be mapped (for example cell type names, or organoid versus primary tissue), not an assumed shared label.
- The novelty of the idea will be checked against PubMed. The HEOCA paper (Nature Genetics 2025) already compared organoid and primary cell states, so propose something that goes beyond a straightforward re-analysis.
- No lab experiments and no data other than the above.

<!-- DATA-SECTION-END -->
<!-- CONSTRAINTS-START -->

## Ambition and feasibility (read before proposing)

BE BOLD AND ORIGINAL
- Do not propose a routine re-analysis, a standard benchmark, or a small tweak of a known method. Invent a surprising, high-risk, high-reward computational question that these specific data make possible, one a liver-organoid researcher would be excited to see answered.
- Look at what is unusual about this data (organoid cells and primary tissue measured side by side, many donors and datasets, many cell states) and build the idea around something only this combination allows. Think of new analyses, new ways to measure how organoid cells differ from or resemble real tissue, new methods, or new questions nobody has asked.
- Prefer ideas where either outcome (it works, or it clearly fails) is informative.

STILL FEASIBLE (an idea that cannot run is worthless)
- Purely computational: no lab work, no new data collection, no clinical outcomes.
- One GPU and about 9 hours for the whole project, so each experiment must run in minutes. Data are at most ~40,000 cells and ~8,000 genes per file.
- Available libraries: numpy, pandas, scipy, scikit-learn, torch, matplotlib, anndata, scanpy. No scvi-tools, no pretrained foundation models, no internet except the provided Census helper.
- Only these labels exist: cell_type, donor_id, dataset_id, disease, tissue_type (organoid vs tissue), assay. There is no time course, perturbation, spatial, protein, chromatin, or outcome data.
- Different studies name cell types differently. Any cross-study idea must define an explicit mapping and report how many cells it covers.
- Cells from one donor or dataset are not independent. Hold out whole donors or datasets and report the spread across them, not one number.

EVIDENCE
- State one precise hypothesis and one primary metric. Include at least one baseline that can really be run in a few lines of code.
- The idea must be testable in four stages: simple working version, tuned version, the novel part, ablations.
- Novelty is checked against PubMed; the HEOCA paper already compared organoid and primary cell states, so go well beyond that.
- Every number must be computed by code that ran. Never hand-type results.

RIGOR REQUIREMENTS FOR THE PROPOSAL
- State the evaluation unit: held-out datasets (dataset_id) or held-out donors, never random cells, and include a null model (shuffled labels or shuffled genes) so every score can be compared with chance.
- Avoid metrics that are guaranteed by their own definition (for example a score that is just the cumulative distribution of the quantity it measures). Say what result would count as failure.
- Compare like with like: use specific cell-type labels (level_1, level_2, author_cell_type) and say how organoid and tissue labels are matched; do not compare a generic epithelial cell label with hepatocytes.
- Do not state cell, gene or donor counts in the idea; the experiment code will compute them.
- Everything must be answerable with the listed files and the small libraries available.

<!-- CONSTRAINTS-END -->

<!-- DATA_FACTS_START -->
## DATA FACTS (computed from the files; ideas must fit these)
Every idea must be computable with these files and columns. If an analysis needs a column, a cell class, a number of studies or donors that is not listed here, it is NOT possible: do not propose it. Prefer ideas whose first working version is simple (one clear comparison on matched cell classes, with a chance-level control) over ideas that need many derived scores. Novelty can come from a careful, well-controlled question on this data; it does not require a complicated new metric.

### heoca_liver_organoid (40,000 cells)
HEOCA v1.0 human liver/biliary organoid cells
Annotation columns: `cell_type` (18 values), `level_1` (3 values), `level_2` (20 values), `tissue` (4 values), `tissue_type` (1 values), `disease` (1 values), `assay` (4 values), `donor_id` (32 values), `dataset_id` (14 values), `publication` (14 values), `sex` (1 values), `development_stage` (1 values), `derive` (3 values), `protocol` (1 values), `time` (3 values), `batch` (32 values), `is_primary_data` (1 values)
- Cell classes in `level_2`: biliary cells 23,665; stellate cells 9,610; hepatocytes 6,420; lymphatic endothelium 105; stem cells 62; enteroendocrine cells 56; kupffer cells 19; mesoderm 2 (ZEB2) 16; goblet cells 14; mesothelial cells 8; tuft cells 7; neuroendocrine cells 6; basal cells 3; epsilon cells 2; cardiovascular cells 2; paneth cells 1; stromal 2 (NPY) 1; airway secretory cells 1; cycling stromal cells 1; colonocytes 1
- Cells per `level_2` x `publication` (only classes with >= 200 cells in total):
  - biliary cells: 23,665 cells in 14 publication value(s); 11 with >= 200 cells (Aizarani_Nat_2019 1,020, Blutt_LiverPhys_2021 4,759, Guan_NatCommun_2021 889, Ogawa_NatCommun_2021 2,367, Ouchi_CellMet_2019 1,970, Roos_CellStemCell_2022 1,478, Sampaziotis_Science_2021 4,770, Thispaper_Thispaper_2023 3,435, Velazquez_CellSyst_2021 765, Wesley_NatCellBio_2022 1,353, Zhang_JH_2023 604)
  - hepatocytes: 6,420 cells in 5 publication value(s); 2 with >= 200 cells (Velazquez_CellSyst_2021 3,749, Wesley_NatCellBio_2022 2,542)
  - stellate cells: 9,610 cells in 8 publication value(s); 3 with >= 200 cells (Guan_NatCommun_2021 3,832, Ouchi_CellMet_2019 1,263, Zhang_JH_2023 4,114)
- Donors: 32 (Aizarani_Nat_2019 1, Blutt_LiverPhys_2021 3, Camp_Nat_2017 1, Guan_NatCommun_2021 1, Hu_Cell_2018A 1, Hu_Cell_2018B 1, Ogawa_NatCommun_2021 1, Ouchi_CellMet_2019 1, Roos_CellStemCell_2022 2, Sampaziotis_Science_2021 8, Thispaper_Thispaper_2023 1, Velazquez_CellSyst_2021 2, Wesley_NatCellBio_2022 3, Zhang_JH_2023 6)
  - donors with >= 50 'biliary cells' cells: 26 (of 32)
  - donors with >= 50 'stellate cells' cells: 11 (of 32)
  - donors with >= 50 'hepatocytes' cells: 6 (of 32)
- `assay`: 10x 3' v3 20,040; 10x 3' v2 17,013; CEL-seq2 2,811; Smart-seq 136
- `disease`: normal 40,000
- `tissue`: liver 29,808; biliary system 5,404; intrahepatic bile duct 2,587; common bile duct 2,201

### hlica_liver_primary (40,000 cells)
HLiCA v1.0 healthy human liver tissue cells (primary tissue, scRNA and snRNA)
Annotation columns: `cell_type` (38 values), `author_cell_type` (48 values), `tissue` (4 values), `tissue_type` (1 values), `disease` (1 values), `assay` (3 values), `donor_id` (110 values), `dataset_id` (8 values), `research_centre` (6 values), `sex` (2 values), `development_stage` (49 values), `donor_age` (49 values), `suspension_type` (2 values), `sample_preservation_method` (4 values), `condition` (1 values), `is_primary_data` (2 values)
- Cell classes in `cell_type`: hepatocyte 6,208; periportal region hepatocyte 4,730; natural killer cell 3,384; CD8-positive, alpha-beta T cell 3,350; classical monocyte 2,359; centrilobular region hepatocyte 2,180; endothelial cell of periportal hepatic sinusoid 1,911; mucosal-associated invariant T cell 1,522; endothelial cell of pericentral hepatic sinusoid 1,442; endothelial cell of artery 1,329; conventional dendritic cell 1,322; helper T cell 1,067; Kupffer cell 954; vascular associated smooth muscle cell 915; exhausted T cell 889; non-classical monocyte 688; hepatic stellate cell 603; B cell, CD19-positive 566; monocyte 532; lymphocyte 471; endothelial cell of hepatic portal vein 410; cholangiocyte 343; intrahepatic cholangiocyte 342; IgG memory B cell 328; blood vessel endothelial cell 315
- Cells per `cell_type` x `dataset_id` (only classes with >= 200 cells in total):
  - B cell, CD19-positive: 566 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - CD8-positive, alpha-beta T cell: 3,350 cells in 8 dataset_id value(s); 4 with >= 200 cells (Guilliams_2022 2,022, MacParland_2018 394, Narmada_2024 517, Thomann_2026 265)
  - IgA memory B cell: 304 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - IgG memory B cell: 328 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - Kupffer cell: 954 cells in 8 dataset_id value(s); 1 with >= 200 cells (MacParland_2018 217)
  - blood vessel endothelial cell: 315 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - centrilobular region hepatocyte: 2,180 cells in 6 dataset_id value(s); 2 with >= 200 cells (Andrews_2022 907, Watson_2025 1,008)
  - cholangiocyte: 343 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - classical monocyte: 2,359 cells in 8 dataset_id value(s); 5 with >= 200 cells (Andrews_2024 228, Guilliams_2022 313, Henderson_unpublished 309, MacParland_2018 409, Thomann_2026 729)
  - conventional dendritic cell: 1,322 cells in 8 dataset_id value(s); 2 with >= 200 cells (Guilliams_2022 343, Thomann_2026 546)
  - endothelial cell of artery: 1,329 cells in 8 dataset_id value(s); 1 with >= 200 cells (Henderson_unpublished 1,151)
  - endothelial cell of hepatic portal vein: 410 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - endothelial cell of pericentral hepatic sinusoid: 1,442 cells in 8 dataset_id value(s); 2 with >= 200 cells (Andrews_2022 212, Henderson_unpublished 537)
  - endothelial cell of periportal hepatic sinusoid: 1,911 cells in 8 dataset_id value(s); 3 with >= 200 cells (Andrews_2022 270, Henderson_unpublished 830, MacParland_2018 213)
  - exhausted T cell: 889 cells in 8 dataset_id value(s); 1 with >= 200 cells (Narmada_2024 573)
  - helper T cell: 1,067 cells in 8 dataset_id value(s); 3 with >= 200 cells (Guilliams_2022 243, Narmada_2024 420, Thomann_2026 233)
  - hepatic portal fibroblast: 239 cells in 6 dataset_id value(s); 0 with >= 200 cells
  - hepatic stellate cell: 603 cells in 8 dataset_id value(s); 1 with >= 200 cells (Watson_2025 258)
  - hepatocyte: 6,208 cells in 8 dataset_id value(s); 4 with >= 200 cells (Andrews_2022 1,177, Andrews_2024 2,705, MacParland_2018 1,547, Watson_2025 625)
  - intrahepatic cholangiocyte: 342 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - lymphocyte: 471 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - mature neutrophil: 258 cells in 6 dataset_id value(s); 0 with >= 200 cells
  - monocyte: 532 cells in 8 dataset_id value(s); 1 with >= 200 cells (Thomann_2026 265)
  - mucosal-associated invariant T cell: 1,522 cells in 8 dataset_id value(s); 3 with >= 200 cells (Guilliams_2022 464, Narmada_2024 603, Thomann_2026 202)
  - natural killer cell: 3,384 cells in 8 dataset_id value(s); 4 with >= 200 cells (Guilliams_2022 486, MacParland_2018 687, Narmada_2024 1,185, Thomann_2026 752)
  - non-classical monocyte: 688 cells in 8 dataset_id value(s); 1 with >= 200 cells (Thomann_2026 440)
  - periportal region hepatocyte: 4,730 cells in 7 dataset_id value(s); 3 with >= 200 cells (Andrews_2022 1,564, Andrews_2024 790, Watson_2025 1,984)
  - plasma cell: 231 cells in 8 dataset_id value(s); 0 with >= 200 cells
  - vascular associated smooth muscle cell: 915 cells in 8 dataset_id value(s); 1 with >= 200 cells (Henderson_unpublished 859)
- Donors: 110 (Andrews_2022 4, Andrews_2024 21, Guilliams_2022 19, Henderson_unpublished 17, MacParland_2018 5, Narmada_2024 23, Thomann_2026 4, Watson_2025 23)
  - donors with >= 50 'hepatocyte' cells: 19 (of 110)
  - donors with >= 50 'periportal region hepatocyte' cells: 32 (of 110)
  - donors with >= 50 'natural killer cell' cells: 19 (of 110)
- `assay`: 10x 3' v3 24,438; 10x 3' v2 13,920; 10x 5' v1 1,642
- `suspension_type`: cell 31,036; nucleus 8,964
- `disease`: normal 40,000
- `tissue`: liver 20,000; caudate lobe of liver 15,000; left lobe of liver 2,920; right lobe of liver 2,080

### census_liver_tissue (38,691 cells)
Primary human liver tissue cells from CELLxGENE Census (liver cell types, provided 357k-cell file). It may share source studies with hlica_liver_primary, so check dataset_id before treating the two as independent.
Annotation columns: `cell_type` (17 values), `tissue` (4 values), `tissue_general` (1 values), `disease` (1 values), `assay` (4 values), `development_stage` (41 values), `suspension_type` (1 values)
- No study column: per-study analysis is NOT possible with this file.
- No donor column: per-donor analysis is NOT possible with this file.
- Cell classes in `cell_type`: hepatic stellate cell 2,700; intrahepatic cholangiocyte 2,700; cholangiocyte 2,700; centrilobular region hepatocyte 2,700; Kupffer cell 2,700; endothelial cell of pericentral hepatic sinusoid 2,700; endothelial cell of periportal hepatic sinusoid 2,700; endothelial cell of hepatic sinusoid 2,700; hepatocyte 2,700; hepatoblast 2,700; midzonal region hepatocyte 2,700; periportal region hepatocyte 2,700; hepatic pit cell 2,700; fibroblast 1,872; liver dendritic cell 1,441; myofibroblast cell 272; pericyte 6
- Fetal cells (development_stage): 2,918; adult/other: 35,773. Keep them apart.
  - fetal cell classes: Kupffer cell 1,027; hepatocyte 891; fibroblast 722; myofibroblast cell 272; pericyte 6
- `assay`: 10x 3' v2 19,781; 10x 3' v3 8,963; 10x 5' v1 6,757; 10x 5' v2 3,190
- `suspension_type`: cell 38,691
- `disease`: normal 38,691
- `tissue`: caudate lobe of liver 24,139; liver 13,714; right lobe of liver 834; intrahepatic bile duct 4

### heoca_liver_labeled (33,421 cells)
HEOCA liver / bile duct / gallbladder organoid cells with level_1/level_2 annotation (hepatocyte-like, biliary, stellate), donor and publication
Annotation columns: `cell_type` (19 values), `level_1` (3 values), `level_2` (21 values), `tissue` (2 values), `tissue_type` (1 values), `disease` (1 values), `assay` (4 values), `donor_id` (23 values), `dataset_id` (11 values), `publication` (11 values), `sex` (1 values), `development_stage` (1 values), `suspension_type` (1 values), `protocol` (1 values), `derive` (3 values), `time` (3 values), `detail_tissue` (2 values), `is_primary_data` (1 values)
- Cell classes in `level_2`: biliary cells 18,521; stellate cells 8,237; hepatocytes 6,166; lymphatic endothelium 224; stem cells 83; enteroendocrine cells 56; kupffer cells 47; mesoderm 2 (ZEB2) 26; mesothelial cells 15; goblet cells 14; basal cells 9; neuroendocrine cells 7; epsilon cells 4; cycling stromal cells 4; cardiovascular cells 2; paneth cells 1; club cells 1; stromal 2 (NPY) 1; beta cells 1; airway secretory cells 1; colonocytes 1
- Cells per `level_2` x `publication` (only classes with >= 200 cells in total):
  - biliary cells: 18,521 cells in 11 publication value(s); 8 with >= 200 cells (Aizarani_Nat_2019 1,284, Blutt_LiverPhys_2021 3,000, Guan_NatCommun_2021 1,748, Ouchi_CellMet_2019 2,491, Sampaziotis_Science_2021 3,000, Thispaper_Thispaper_2023 3,000, Velazquez_CellSyst_2021 1,664, Zhang_JH_2023 2,207)
  - hepatocytes: 6,166 cells in 5 publication value(s); 2 with >= 200 cells (Velazquez_CellSyst_2021 3,000, Wesley_NatCellBio_2022 3,000)
  - lymphatic endothelium: 224 cells in 4 publication value(s); 0 with >= 200 cells
  - stellate cells: 8,237 cells in 7 publication value(s); 4 with >= 200 cells (Guan_NatCommun_2021 3,000, Ouchi_CellMet_2019 1,593, Velazquez_CellSyst_2021 337, Zhang_JH_2023 3,000)
- Donors: 23 (Aizarani_Nat_2019 1, Blutt_LiverPhys_2021 3, Camp_Nat_2017 1, Guan_NatCommun_2021 1, Hu_Cell_2018A 1, Ouchi_CellMet_2019 1, Sampaziotis_Science_2021 4, Thispaper_Thispaper_2023 1, Velazquez_CellSyst_2021 2, Wesley_NatCellBio_2022 2, Zhang_JH_2023 6)
  - donors with >= 50 'biliary cells' cells: 19 (of 23)
  - donors with >= 50 'stellate cells' cells: 12 (of 23)
  - donors with >= 50 'hepatocytes' cells: 6 (of 23)
- `assay`: 10x 3' v3 16,399; 10x 3' v2 15,418; CEL-seq2 1,432; Smart-seq 172
- `suspension_type`: cell 33,421
- `disease`: normal 33,421
- `tissue`: liver 30,375; intrahepatic bile duct 3,046

<!-- DATA_FACTS_END -->
