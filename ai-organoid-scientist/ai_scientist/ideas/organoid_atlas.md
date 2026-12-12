# Title: What Organoids Share and What Makes Them Organ-Specific: Controlled Analyses of a Multi-Organ Organoid Cell Atlas

## Keywords
organoids, single-cell RNA-seq, cell atlas, HEOCA, endoderm, cell identity, culture effects, study and protocol effects, reproducibility

## TL;DR
Use the Human Endoderm-derived Organoid Cell Atlas (21 organoid types, 57 studies, 200 donors) to ask careful, well-controlled
questions about organoids across organs: which features are shared by all organoids, which are organ-specific, and how much of
what looks like organ biology is really study, protocol, stem-cell source or time in culture.

## Abstract
Organoids from many endoderm-derived organs (intestine, lung, liver, pancreas, stomach, biliary system, salivary gland, prostate,
thyroid and others) are now profiled at single-cell resolution, and the HEOCA atlas brings 806,646 such cells from 57 studies
together. This makes it possible to study organoids as a class rather than one organ at a time. Open questions include: which
gene programs are common to organoids of all organs and may reflect culture itself; which programs separate organs and cell
types; how strongly study, protocol, stem-cell source (pluripotent, adult or fetal) and time in culture shape the cells, compared
with organ identity; whether matched cell types (for example stem, secretory or stromal cells) behave the same across organs;
and how reproducible findings are across independent studies of the same organ. Good projects use matched cell classes, hold
out whole studies, compare against chance-level controls, and report effect sizes with uncertainty. Besides the full organoid atlas, the project
has healthy human liver tissue (the HLiCA atlas with studies and donors, and a 357k-cell tissue atlas with fetal and adult
cells), a labelled liver/biliary organoid subset, and five bulk RNA-seq datasets of liver organoids from GEO, so questions can
also compare organoids with real tissue for the liver, or check single-cell findings in bulk data. A careful, well-controlled
answer on this data is preferred over a complicated new metric. The HEOCA paper (Nature Genetics 2025) already integrated these
organoids and compared them with primary tissue, so ideas must go beyond a straightforward re-analysis.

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
- heoca_all_organoids: HEOCA, all organoid cells from 21 organoid types (no sampling: all counts and proportions are real), genes detected in >= 50 cells. 806,646 cells x 21,153 genes.
    cell_type (40 values): stem cell (211159), epithelial cell (63324), pulmonary alveolar type 2 cell (50334), basal cell (45157), goblet cell (44884), pancreatic A cell (34779)
    level_1 (5 values): epithelial (694515), mesenchymal (105010), neural (6043), endothelial (933), immune (145)
    disease (1 values): normal (806646)
    tissue_type (1 values): organoid (806646)
    dataset_id (57 values): Augsornworawat_NatCellBio_2023 (65825), Yu_Cell_2021 (64603), He_Cell_2022 (61399), Holloway_CellStemCell_2021 (50753), Thispaper_Thispaper_2023 (45281), Kadur_Nat_2022 (32930)
    donor_id (200 values): H9 (90179), Zeve_NatCommun_2022_EEC_enriched_Organoids (14688), Kadur_Nat_2022_LO_Control (13017), Augsornworawat_NatCellBio_2023_GSM5979673_week2 (12080), Sarvestani_NatCommun_2021_NL33_iHNO (11428), Tran_iScience_2022_GSE164514_AEC_3D (10943)
    assay (8 values): 10x 3' v3 (424097), 10x 3' v2 (210560), 10x 5' v1 (92407), 10x multiome (65825), SORT-seq (5820), Seq-Well S3 (4261)
    development_stage (1 values): unknown (806646)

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

### heoca_all_organoids (806,646 cells)
HEOCA, all organoid cells from 21 organoid types (no sampling: all counts and proportions are real), genes detected in >= 50 cells
Annotation columns: `cell_type` (40 values), `level_1` (5 values), `level_2` (48 values), `tissue` (21 values), `detail_tissue` (12 values), `tissue_type` (1 values), `disease` (1 values), `assay` (8 values), `donor_id` (200 values), `publication` (57 values), `sample_id` (218 values), `batch` (218 values), `sex` (1 values), `development_stage` (1 values), `suspension_type` (2 values), `protocol` (2 values), `derive` (3 values), `time` (34 values), `is_primary_data` (2 values), `dataset_id` (57 values)
- Cell classes in `level_2`: stem cells 211,159; biliary cells 62,010; alveolar type 2 (AT2) cells 50,334; basal cells 45,157; goblet cells 44,884; alpha cells 34,779; enterocytes 31,239; club cells 30,960; beta cells 28,730; alveolar type 1 (AT1) cells 26,977; stellate cells 26,220; Interstitial cells of Cajal (ICC) 16,576; stromal 2 (NPY) 16,214; colonocytes 14,094; neuroendocrine cells 13,917; airway secretory cells 12,086; hepatocytes 11,546; pancreatic cells 10,845; acinar cells 10,535; smooth muscle cells (SMC) 9,839; Microfold cells 8,673; cycling stromal cells 8,125; mesoderm 1 (HAND1) 8,029; mesoderm 2 (ZEB2) 8,010; ductal cells 7,523
- Cells per `level_2` x `publication` (only classes with >= 200 cells in total):
  - Interstitial cells of Cajal (ICC): 16,576 cells in 13 publication value(s); 4 with >= 200 cells (Capeling_CellRep_2022 2,561, Holloway_DevCell_2020 5,565, Thispaper_Thispaper_2023 1,524, Yu_Cell_2021 6,689)
  - Microfold cells: 8,673 cells in 22 publication value(s); 6 with >= 200 cells (Elmentaite_DevCell_2020 562, Holloway_CellStemCell_2021 256, Holloway_DevCell_2020 610, Sung_NO_2020 4,278, Triana_MSB_2021b 318, Yu_Cell_2021 1,976)
  - acinar cells: 10,535 cells in 11 publication value(s); 3 with >= 200 cells (Li_StemCR_2020 1,546, Wiedenmann_NatBME_2021 839, Yoon_NatCommun_2022 8,026)
  - airway secretory cells: 12,086 cells in 10 publication value(s); 5 with >= 200 cells (Hein_Dev_2022 4,282, Kadur_Nat_2022 2,636, Lamers_EMBOJ_2021 1,849, Miller_DevCell_2020 2,621, Suzuki_STARProt_2021 630)
  - alpha cells: 34,779 cells in 4 publication value(s); 1 with >= 200 cells (Augsornworawat_NatCellBio_2023 34,732)
  - alveolar type 1 (AT1) cells: 26,977 cells in 20 publication value(s); 7 with >= 200 cells (Hein_Dev_2022 3,437, Kadur_Nat_2022 3,830, Lamers_EMBOJ_2021 574, Lim_CellStemCell_2023 8,237, Rosado_BioRxiv_2021 3,801, Salahudeen_Nat_2020 407, Tran_iScience_2022 6,591)
  - alveolar type 2 (AT2) cells: 50,334 cells in 8 publication value(s); 6 with >= 200 cells (Hoffmann_CommunBiol_2022 1,166, Kadur_Nat_2022 26,316, Lamers_EMBOJ_2021 1,507, Lim_CellStemCell_2023 5,698, Miller_DevCell_2020 10,881, Salahudeen_Nat_2020 4,597)
  - basal cells: 45,157 cells in 26 publication value(s); 10 with >= 200 cells (Chan_NatCommun_2022 4,017, He_Cell_2022 9,762, Hoffmann_CommunBiol_2022 8,476, McCray_AJCEU_2019 269, Romitti_NatCommun_2022 593, Salahudeen_Nat_2020 423, Suzuki_STARProt_2021 4,433, Tran_iScience_2022 4,259, Yoon_NatCommun_2022 7,753, Yu_Cell_2021 4,546)
  - beta cells: 28,730 cells in 6 publication value(s); 3 with >= 200 cells (Augsornworawat_NatCellBio_2023 24,233, Li_StemCR_2020 4,241, Wiedenmann_NatBME_2021 253)
  - biliary cells: 62,010 cells in 36 publication value(s); 13 with >= 200 cells (Aizarani_Nat_2019 1,284, Blutt_LiverPhys_2021 11,365, Guan_NatCommun_2021 1,748, Hu_Cell_2018B 234, Ogawa_NatCommun_2021 3,030, Ouchi_CellMet_2019 2,491, Romitti_NatCommun_2022 247, Roos_CellStemCell_2022 1,838, Sampaziotis_Science_2021 29,386, Thispaper_Thispaper_2023 4,428, Velazquez_CellSyst_2021 1,664, Wesley_NatCellBio_2022 1,736, Zhang_JH_2023 2,207)
  - cardiovascular cells: 467 cells in 3 publication value(s); 1 with >= 200 cells (Romitti_NatCommun_2022 464)
  - chief cells: 5,839 cells in 2 publication value(s); 2 with >= 200 cells (Aguilar_NatCommun_2022 1,344, Thispaper_Thispaper_2023 4,495)
  - ciliated cells: 6,846 cells in 14 publication value(s); 7 with >= 200 cells (Capeling_CellRep_2022 897, Chan_NatCommun_2022 281, Hein_Dev_2022 746, Holloway_DevCell_2020 1,631, Miller_DevCell_2020 302, Mithal_NatCommun_2020 2,048, Rosado_BioRxiv_2021 677)
  - club cells: 30,960 cells in 15 publication value(s); 5 with >= 200 cells (Chan_NatCommun_2022 3,341, He_Cell_2022 3,870, Hoffmann_CommunBiol_2022 10,232, Salahudeen_Nat_2020 11,204, Suzuki_STARProt_2021 2,258)
  - colonocytes: 14,094 cells in 18 publication value(s); 7 with >= 200 cells (Holloway_DevCell_2020 2,982, McCauley_CMGH_2023 785, Palikuqi_Nat_2020 402, Thispaper_Thispaper_2023 537, Triana_MSB_2021 1,184, Yan_Gut_2020 5,533, Yu_Cell_2021 2,503)
  - cycling stromal cells: 8,125 cells in 15 publication value(s); 5 with >= 200 cells (Capeling_CellRep_2022 2,253, Elmentaite_DevCell_2020 516, Holloway_DevCell_2020 1,504, Thispaper_Thispaper_2023 464, Yu_Cell_2021 3,340)
  - delta cells: 4,942 cells in 2 publication value(s); 1 with >= 200 cells (Augsornworawat_NatCellBio_2023 4,936)
  - ductal cells: 7,523 cells in 7 publication value(s); 3 with >= 200 cells (Augsornworawat_NatCellBio_2023 228, Li_StemCR_2020 3,422, Wiedenmann_NatBME_2021 3,869)
  - enterocytes: 31,239 cells in 24 publication value(s); 13 with >= 200 cells (Beumer_CellRep_2022 587, Charlie_JCI_2023 2,426, Elmentaite_DevCell_2020 613, He_CellStemCell_2022 453, Holloway_CellStemCell_2021 5,341, Kilik_BioRxiv_2021 1,093, McCauley_CMGH_2023 1,938, Sung_NO_2020 2,377, Thispaper_Thispaper_2023 7,536, Triana_MSB_2021 746, Triana_MSB_2021b 4,978, Yu_Cell_2021 2,416, Zeve_NatCommun_2022 270)
  - enteroendocrine cells: 5,609 cells in 24 publication value(s); 5 with >= 200 cells (Beumer_Cell_2020 2,635, Kilik_BioRxiv_2021 289, McCauley_CMGH_2023 423, Thispaper_Thispaper_2023 795, Zeve_NatCommun_2022 514)
  - epsilon cells: 1,107 cells in 6 publication value(s); 2 with >= 200 cells (Li_StemCR_2020 666, Wiedenmann_NatBME_2021 433)
  - goblet cells: 44,884 cells in 30 publication value(s); 12 with >= 200 cells (Beumer_CellRep_2022 983, Beumer_Cell_2020 406, Fujii_CellStemCell_2018 462, Han_Nat_2021 216, He_CellStemCell_2022 556, He_Cell_2022 31,312, Holloway_CellStemCell_2021 635, McCauley_CMGH_2023 2,311, Thispaper_Thispaper_2023 1,397, Triana_MSB_2021b 601, Yu_Cell_2021 5,027, Zeve_NatCommun_2022 270)
  - hepatocytes: 11,546 cells in 8 publication value(s); 2 with >= 200 cells (Velazquez_CellSyst_2021 8,109, Wesley_NatCellBio_2022 3,265)
  - luminal cells: 2,180 cells in 1 publication value(s); 1 with >= 200 cells (McCray_AJCEU_2019 2,180)
  - lymphatic endothelium: 933 cells in 13 publication value(s); 1 with >= 200 cells (Holloway_DevCell_2020 320)
  - mesoderm 1 (HAND1): 8,029 cells in 5 publication value(s); 3 with >= 200 cells (Capeling_CellRep_2022 2,699, Holloway_DevCell_2020 2,982, Yu_Cell_2021 2,346)
  - mesoderm 2 (ZEB2): 8,010 cells in 13 publication value(s); 5 with >= 200 cells (Capeling_CellRep_2022 777, Holloway_DevCell_2020 683, Sarvestani_NatCommun_2021 320, Thispaper_Thispaper_2023 2,563, Yu_Cell_2021 3,496)
  - mesothelial cells: 4,690 cells in 24 publication value(s); 4 with >= 200 cells (Capeling_CellRep_2022 1,152, Holloway_DevCell_2020 687, Sarvestani_NatCommun_2021 1,348, Yu_Cell_2021 1,156)
  - neck cells: 1,609 cells in 2 publication value(s); 1 with >= 200 cells (Thispaper_Thispaper_2023 1,564)
  - neuroendocrine cells: 13,917 cells in 18 publication value(s); 1 with >= 200 cells (He_Cell_2022 13,556)
  - neuron: 3,423 cells in 9 publication value(s); 3 with >= 200 cells (Capeling_CellRep_2022 1,110, Sarvestani_NatCommun_2021 1,374, Yu_Cell_2021 595)
  - pancreatic cells: 10,845 cells in 7 publication value(s); 3 with >= 200 cells (Augsornworawat_NatCellBio_2023 1,588, Li_StemCR_2020 1,705, Wiedenmann_NatBME_2021 7,544)
  - paneth cells: 435 cells in 7 publication value(s); 1 with >= 200 cells (McCauley_CMGH_2023 275)
  - pericytes: 4,374 cells in 11 publication value(s); 4 with >= 200 cells (Capeling_CellRep_2022 940, Holloway_DevCell_2020 283, Thispaper_Thispaper_2023 214, Yu_Cell_2021 2,649)
  - pit cells: 5,532 cells in 6 publication value(s); 3 with >= 200 cells (Aguilar_NatCommun_2022 686, Lee_NatCommun_2021A 2,254, Thispaper_Thispaper_2023 2,587)
  - quiescent cells: 847 cells in 1 publication value(s); 1 with >= 200 cells (McCray_AJCEU_2019 847)
  - schwann cell: 2,620 cells in 6 publication value(s); 3 with >= 200 cells (Capeling_CellRep_2022 2,051, Holloway_DevCell_2020 238, Yu_Cell_2021 323)
  - smooth muscle cells (SMC): 9,839 cells in 6 publication value(s); 2 with >= 200 cells (Thispaper_Thispaper_2023 2,329, Yu_Cell_2021 7,331)
  - stellate cells: 26,220 cells in 13 publication value(s); 4 with >= 200 cells (Guan_NatCommun_2021 7,591, Ouchi_CellMet_2019 1,593, Velazquez_CellSyst_2021 337, Zhang_JH_2023 16,276)
  - stem cells: 211,159 cells in 52 publication value(s); 27 with >= 200 cells (Bein_FPhar_2021 4,132, Beumer_Cell_2020 1,045, Capeling_CellRep_2022 3,236, Charlie_JCI_2023 5,821, Elmentaite_DevCell_2020 14,391, Fujii_CellStemCell_2018 6,085, Han_Nat_2021 4,972, He_CellStemCell_2022 1,872, He_Cell_2022 2,890, Hein_Dev_2022 6,998, Holloway_CellStemCell_2021 44,312, Holloway_DevCell_2020 6,843, Kilik_BioRxiv_2021 4,481, Lee_NatCommun_2021B 1,846, McCauley_CMGH_2023 2,810, McCray_AJCEU_2019 2,079, Miller_DevCell_2020 9,747, Mithal_NatCommun_2020 2,624, Rosado_BioRxiv_2021 3,976, Sarvestani_NatCommun_2021 23,395, Sung_NO_2020 6,462, Thispaper_Thispaper_2023 10,084, Triana_MSB_2021 1,466, Triana_MSB_2021b 2,489, Yan_Gut_2020 11,486, Yu_Cell_2021 11,377, Zeve_NatCommun_2022 13,551)
  - stromal 1 (ADAMDEC1): 2,217 cells in 4 publication value(s); 2 with >= 200 cells (Thispaper_Thispaper_2023 1,181, Yu_Cell_2021 1,029)
  - stromal 2 (NPY): 16,214 cells in 12 publication value(s); 5 with >= 200 cells (Capeling_CellRep_2022 1,511, Elmentaite_DevCell_2020 408, Holloway_DevCell_2020 5,244, Thispaper_Thispaper_2023 2,205, Yu_Cell_2021 6,822)
  - stromal 3 (C7): 716 cells in 2 publication value(s); 1 with >= 200 cells (Thispaper_Thispaper_2023 710)
  - thyrocytes: 1,592 cells in 2 publication value(s); 1 with >= 200 cells (Romitti_NatCommun_2022 1,591)
  - tuft cells: 1,873 cells in 13 publication value(s); 1 with >= 200 cells (McCauley_CMGH_2023 1,794)
- Donors: 200 (Aguilar_NatCommun_2022 3, Aizarani_Nat_2019 1, Augsornworawat_NatCellBio_2023 10, Bein_FPhar_2021 1, Beumer_CellRep_2022 1, Beumer_Cell_2020 3, Blutt_LiverPhys_2021 3, Camp_Nat_2017 1, Capeling_CellRep_2022 6, Chan_NatCommun_2022 2, Charlie_JCI_2023 2, Elmentaite_DevCell_2020 6, Fujii_CellStemCell_2018 2, Guan_NatCommun_2021 1, Han_Nat_2021 1, He_CellStemCell_2022 2, He_Cell_2022 8, Hein_Dev_2022 8, Hoffmann_CommunBiol_2022 6, Holloway_CellStemCell_2021 20, Holloway_DevCell_2020 6, Hu_Cell_2018A 1, Hu_Cell_2018B 1, Kadur_Nat_2022 3, Kilik_BioRxiv_2021 2, Lamers_EMBOJ_2021 1, Lee_NatCommun_2021A 1, Lee_NatCommun_2021B 1, Li_StemCR_2020 3, Lim_CellStemCell_2023 2, McCauley_CMGH_2023 2, McCray_AJCEU_2019 1, Miller_DevCell_2020 3, Mithal_NatCommun_2020 2, Ogawa_NatCommun_2021 1, Ouchi_CellMet_2019 1, Palikuqi_Nat_2020 1, Romitti_NatCommun_2022 2, Roos_CellStemCell_2022 2, Rosado_BioRxiv_2021 1, Salahudeen_Nat_2020 12, Sampaziotis_Science_2021 12, Sarvestani_NatCommun_2021 3, Sung_NO_2020 2, Suzuki_STARProt_2021 4, Thispaper_Thispaper_2023 8, Tran_iScience_2022 1, Triana_MSB_2021 2, Triana_MSB_2021b 7, Velazquez_CellSyst_2021 2, Wesley_NatCellBio_2022 3, Wiedenmann_NatBME_2021 8, Yan_Gut_2020 4, Yoon_NatCommun_2022 2, Yu_Cell_2021 1, Zeve_NatCommun_2022 1, Zhang_JH_2023 6)
  - donors with >= 50 'stem cells' cells: 90 (of 200)
  - donors with >= 50 'biliary cells' cells: 35 (of 200)
  - donors with >= 50 'alveolar type 2 (AT2) cells' cells: 23 (of 200)
- `assay`: 10x 3' v3 424,097; 10x 3' v2 210,560; 10x 5' v1 92,407; 10x multiome 65,825; SORT-seq 5,820; Seq-Well S3 4,261; CEL-seq2 3,504; Smart-seq 172
- `suspension_type`: cell 714,294; nucleus 92,352
- `disease`: normal 806,646
- `tissue`: intestine 174,036; alveolar sac 116,946; pancreas 90,618; lung 86,939; duodenum 72,077; liver 63,319; ileum 53,810; colon 53,217

<!-- DATA_FACTS_END -->
