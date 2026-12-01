# Cross-Corpus Evaluation of 5G Flow Intrusion Detectors: Label Faults, Transfer, and Alert Burden

Code, configurations, experimental results, and Revision 2 verification scripts for the *IEEE Access* paper by **Adeel Ahmad, Arshad Ali, Eraj Khan, Gahangir Hossain, and Ali Akarma** (Islamic University of Madinah, Higher Colleges of Technology, and University of North Texas), manuscript **Access-2026-49092** (first submitted as *"What Held-Out Scores Predict About Deploying Intrusion Detection in O-RAN"*).

> [!NOTE]
> **Revision 2 (`revision-2` branch, November 2026).** Added matched-size in-target reference baselines (`EXP-076`), combined CORAL + importance-weighting domain adaptation (`EXP-077`), and the full `revision2/` verification suite (`R1-04b`, `R1-05`, `R1-08`, `R2-02`, `R2-03`, `R2-04`, `ED-02`). Manuscript LaTeX sources, compiled PDFs, figures, LaTeX tables, and peer-review reports are excluded from version control via `.gitignore` to keep this branch focused on reproducible code and experimental artifacts.

> **Revision 1 (November 2026, retained for the record).** Corrected 5G-NIDD byte accounting (Argus includes the 14-byte Ethernet header per packet; decision `D-035`), re-ran all shared-feature 5G-NIDD experiments (`EXP-064`–`EXP-075`), and archived corrected 5G-NIDD labels (281,529 rows of `Combined.csv`) in `results/EXP-072/corrected_labels/`.

---

## Table of Contents

- [Overview](#overview)
- [Key Capabilities](#key-capabilities)
- [Main Findings](#main-findings)
  - [Core & Revision 1 Findings](#core--revision-1-findings)
  - [Revision 2 Verification Outcomes](#revision-2-verification-outcomes)
- [Repository Layout](#repository-layout)
- [Installation & Environment Setup](#installation--environment-setup)
- [Data Setup & Provenance](#data-setup--provenance)
- [Reproducibility & Experimental Workflow](#reproducibility--experimental-workflow)
- [Configuration & Methodological Guardrails](#configuration--methodological-guardrails)
- [Limitations & Scope](#limitations--scope)
- [Citation & Authors](#citation--authors)

---

## Overview

Network intrusion detectors for 5G and O-RAN traffic are frequently reported above 99% accuracy on random splits of a single dataset. This repository measures what held-out single-corpus accuracy actually predicts about deployment. It evaluates a unified pipeline—six supervised architectures (`LR`, `DT`, `RF`, `XGB`, `HGB`, `MLP`) alongside input-blind and nearest-neighbor baselines—across three public 5G/O-RAN corpora (**NetsLab-5GORAN-IDD**, **5G-NIDD**, and the **DLTeamTUC 5G core datasets**) along an evaluation ladder moving progressively closer to deployment:

1. **Random vs. group-disjoint splits** (capture session, source address, capture file).
2. **Temporal drift and held-out benign sessions**.
3. **Target-corpus label auditing** and re-evaluation of a published 5G-NIDD pipeline.
4. **Cross-corpus transfer and domain adaptation** (`CORAL`, `DANN`, `IW`, `CORAL+IW`, and label-efficient fine-tuning).
5. **Operational deployability testing** combining generalization gap, minimum recall, and alert burden at realistic attack prevalence ($\pi = 0.002$) plus sensitivity surfaces across bounds.
6. **Inference and RIC control-loop latency profiling** via ONNX Runtime and an emulated FlexRIC C xApp.

---

## Key Capabilities

- **Source-only preprocessing & leakage guards:** Normalization and model selection are fitted strictly on source data; reads of target corpora (`D_B`, `D_C`) are audited in [`results/EXP-026/logs/target_access.log`](results/EXP-026/logs/target_access.log).
- **Group-disjoint splitting (`src/oran_ids/splits/grouped.py`):** Enforces zero group overlap across capture sessions, source IP addresses, and capture files with explicit overlap assertions.
- **Unified feature space (`src/oran_ids/features/shared.py`):** Harmonizes Zeek (`D_A`), Argus (`D_B`), and NFStream (`D_C`) flow records into a shared feature specification (`configs/features/shared_space.yaml`), accounting for link-layer byte offsets.
- **Pooled operating-point statistics (`analysis/`):** Computes operational precision, false-positive rate, and alert burden from pooled confusion counts with cluster-bootstrap confidence intervals (`2,000` replicates) instead of inflated per-fold averages.
- **Complete per-split artifacts (`results/EXP-000`–`EXP-077`):** Ships aggregated metrics, grouped threshold counts, provenance metadata, and Revision 2 verification scripts in [`revision2/`](revision2/README.md).

---

## Main Findings

### Core & Revision 1 Findings

| Question | Result | Paper |
|---|---|---|
| Does a random split inflate scores? | Radio-layer macro-F1 rises by 0.13 over a session-disjoint split (95% corrected interval -0.01 to 0.27, not significant for any single architecture); for two sequence models the gain is 0.16 to 0.19 and significant. A nearest-neighbor lookup gains about as much, consistent with the recognition of capture sessions. | VI-A |
| Do detectors drift over time? | The radio capture is ordered by scenario, so a time split hides attack categories. With categories covered, the design cannot separate time order from session-to-session variation. A held-out benign session draws a false positive rate between 0.00 and 0.98. | VI-B |
| Are 5G-NIDD's labels consistent? | No. 59% of its benign flows are content copies of UDP-flood records labeled as attacks in the other base station's capture, and their addresses point to that station's attacker. No classifier reading the record can exceed balanced accuracy 0.766 (0.753 in the shared feature space). | VI-C |
| Does a published 99.9% survive? | The dataset authors' pipeline reproduces (99.87% to 99.96% accuracy) but rests on two record-position fields; without them it scores 76.9%, lower again on held-out capture files and base stations. | VI-C |
| Does a detector transfer between corpora? | Balanced accuracy on 5G-NIDD is 0.53 to 0.63 on all flows and 0.61 to 0.78 on flows with consistent labels, below what the target itself allows; on those flows the loss against held-out source data is significant for one of six architectures. | VI-D |
| Is it usable at a realistic base rate? | At a declared attack prevalence of 0.002, no transferred detector exceeds an operational precision of 0.092 at any threshold keeping recall above 10% (0.063 on 5G-NIDD with consistent labels). No transferred architecture passes the deployability test. Within 5G-NIDD, the published pipeline passes on its own random split and, once the benign copies are removed, also without the record-position fields; it never passes with capture files held out. | VI-G, VII-B |
| Does it hold on a third corpus? | Largely. On a 5G core testbed with nearly consistent labels (NFStream flows), detectors find the SYN flood (recall 1.00 from NetsLab, 0.71 to 1.00 from 5G-NIDD) but flag 16% to 81% of normal flows; balanced accuracy 0.60 to 0.74 from NetsLab, 0.42 to 0.85 from 5G-NIDD, against 0.99 in-target on a random split and 0.66 to 0.83 when an attack type is held out; the loss against source data is not significant from NetsLab. | VI-F |
| Is the exporter the cause? | Not on its own. Re-extracting 5G-NIDD from its captures with Zeek, the exporter of NetsLab, leaves transfer no better: balanced accuracy 0.43 to 0.56 on all flows (lower for all six models) and 0.41 to 0.79 without the copies. Traffic composition, or differences from the undocumented Zeek configuration of NetsLab, remain as explanations. | VI-E |
| Does it meet the latency budget in a RIC? | For window-level (radio) detectors, yes on one host: as a C xApp in FlexRIC with an emulated E2 node, a decision and its control message take 4.45 to 4.95 ms at the 99th percentile (10 ms reports), mostly in the RIC path. The flow-level latency term was not measured (no path for flow records to the xApp). | VI-I |
| How should precision be estimated? | Averaging precision over folds inflates the best-to-worst ratio between architectures from 1.45 (pooled counts) to 16.0. | VI-G |

### Revision 2 Verification Outcomes

Details, scripts, and generated CSV/JSON logs live in [`revision2/`](revision2/README.md):

- **Combined `CORAL+IW` adaptation (`EXP-077`, `revision2/R1-04b/`):** Across 20 transfer splits, combining CORAL alignment with importance weighting reaches at best `0.81` balanced accuracy on clean flows (`MLP`, `0.48`–`0.55` for trees), below `source+1` target adaptation on identical held-out files.
- **20-capture PCAP byte-accounting check (`revision2/R1-05/`):** Scanning all 20 raw 5G-NIDD captures (`6,298,626` frames; `6,298,299` IPv4) confirms `94.76%` standard 14-byte Ethernet framing (`2.56%` 18-byte VLAN, `2.44%` IP-length artifact). Flow-level minima across all `1,179,566` `D_B` flows and `39,425` `D_C` flows show `0` flows below protocol IP minimums after correction.
- **Deployability verdict surface (`revision2/R1-08/`):** Sweeping `11,025` threshold/prevalence combinations ($\delta \in [0.05, 0.40]$, $r_{\min} \in [0.1, 0.9]$, $A_{\max} \in [20, 10000]$, $\rho \in [0.01, 0.5]$, $\pi \in [0.0005, 0.05]$) across 6 models and 3 views yields **0 passing combinations** (`passing_cells.csv`).
- **Matched training-size references (`EXP-076`, `revision2/R2-02/`, `R2-04/`):** Matching in-target reference training sizes (`142,824`–`212,205` flows) to each paired transfer split leaves the reference-vs-transfer significance conclusions unchanged.
- **Matched-flow label-efficient adaptation (`revision2/R2-03/`):** Re-evaluating `k=0` transfer against label-efficient draws on identical held-out target files (`n_eval` asserted equal across all 384 rows) with 95% $t$-intervals confirms paired gains excluding 0 only for `HGB` and `MLP`.

---

## Repository Layout

```text
.
├── src/oran_ids/        # Core package: data loaders, shared features, models, splits, metrics
├── experiments/         # Per-experiment runners (run_*.py), including EXP-076 & EXP-077
├── analysis/            # Statistical aggregation, deployability tests, asset scripts
├── revision2/           # Revision 2 verification scripts, CSV/JSON summaries, logs, README.md
├── results/             # Experiment outputs (EXP-000..EXP-077), provenance JSONs, access logs
├── configs/             # base.yaml, experiment_registry.yaml, decisions.md (D-001..D-038), specs
├── docs/                # claims.yaml, IMPLEMENTATION_PLAN.md, REPRODUCING.md, literature gap matrix
├── reports/             # Technical experiment reports & audits (EXP-000..EXP-034, status audits)
├── reproducibility/     # Expected output hashes/manifests for verification
├── scripts/             # reproduce.py, guards (check_withdrawn_claims.py), FlexRIC & Zeek helpers
├── tests/               # Unit tests (tests/unit/)
├── data/provenance/     # SHA-256 checksums and pinned environment manifests
├── EXPERIMENTS.md       # Project experiment catalog and withdrawn-claims log
├── REPRODUCE.md         # Detailed multi-level reproduction guide
├── MEMORY.md            # Chronological engineering decision and change log
├── pyproject.toml       # Package metadata (oran-ids-deployability, Python >=3.11)
├── environment.yml      # Conda environment definition (Python 3.11 + dev extras)
└── requirements.lock    # Pinned dependency versions used to generate all results
```

> [!NOTE]
> `paper/`, `tables/`, `figures/`, and manuscript/peer-review reports are intentionally excluded from this branch via `.gitignore`.

---

## Installation & Environment Setup

**Requirements:** Python `>=3.11` (all shipped results were produced with Python `3.11.9` and the pinned versions in [`requirements.lock`](requirements.lock)). Approximately `8 GB` of free RAM is recommended for re-running full corpus experiments.

### Option A: `venv` + `pip` (Recommended for exact reproduction)

**Linux / macOS:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
pip install -e .
```

**Windows (PowerShell):**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock
pip install -e .
```

### Option B: Conda

```bash
conda env create -f environment.yml
conda activate oran-ids
pip install -r requirements.lock
```

### Optional Extras

- **Sequence models (`EXP-050`, PyTorch GRU / 1D-CNN):**
  ```bash
  pip install -e ".[seq]"
  ```
- **Development tools (`pytest`, `ruff`, `hypothesis`, `pre-commit`):**
  ```bash
  pip install -e ".[dev]"
  ```
  *(Note: `pytest==8.4.2` is also included in `requirements.lock`.)*

---

## Data Setup & Provenance

The raw corpora are public and are **not** redistributed in this repository (`data/raw/` is gitignored). Download and place them in the locations below:

| Symbol | Corpus | Role | Exporter | Download | Local Path | Checksum File |
|---|---|---|---|---|---|---|
| `D_A` | NetsLab-5GORAN-IDD (CC-BY-4.0) | Source (training) | Zeek | https://zenodo.org/records/18923275 | `data/raw/d_a/` | [`d_a_files.json`](data/provenance/d_a_files.json) |
| `D_B` | 5G-NIDD (CC-BY-4.0) | Target (transfer), audited | Argus | https://etsin.fairdata.fi/dataset/9d13ef28-2ca7-44b0-9950-225359afac65 | `data/raw/d_b/` | [`d_b_files.json`](data/provenance/d_b_files.json) |
| `D_C` | DLTeamTUC 5GDatasets (no upstream license stated) | Second target | NFStream | https://github.com/DLTeamTUC/5GDatasets (`e71267c`) | `data/raw/d_c/` | [`d_c_files.json`](data/provenance/d_c_files.json) |

For raw PCAP verification (`revision2/R1-05/`) and Zeek re-extraction (`EXP-063`), place the 20 raw 5G-NIDD captures under `data/raw/d_b/pcap/`.

Verify environment and dataset SHA-256 checksums:

```bash
python scripts/reproduce.py check
```

Every programmatic read of `D_B` and `D_C` is appended to [`results/EXP-026/logs/target_access.log`](results/EXP-026/logs/target_access.log).

---

## Reproducibility & Experimental Workflow

Full step-by-step instructions are documented in [`REPRODUCE.md`](REPRODUCE.md) and [`revision2/README.md`](revision2/README.md).

### 1. Run Unit Tests

```bash
python -m pytest -q
```

### 2. Inspect & Re-Run Core Experiments (Requires Raw Corpora)

```bash
python scripts/reproduce.py list                 # list registered experiments & commands
python scripts/reproduce.py experiment EXP-055   # re-run a single experiment from raw data
```

> [!IMPORTANT]
> `python scripts/reproduce.py paper` and the `Makefile` `paper` target attempt to regenerate `tables/generated/` and compile `paper/main.pdf`. Because `paper/`, `tables/`, and `figures/` are gitignored on `revision-2`, run `scripts/reproduce.py check` / `list` / `experiment` or the standalone `analysis/` and `revision2/` scripts below on a clean clone.

### 3. Re-Run Revision 2 Experiments & Verification Analyses

All commands below run from the repository root with the pinned environment active:

```bash
# EXP-076: matched-size in-target references (R2-02, R2-04)
python experiments/run_target_reference_r2_matched.py --design lofo --labels clean --shard 0/2
python experiments/run_target_reference_r2_matched.py --design lofo --labels clean --shard 1/2
python experiments/run_target_reference_r2_matched.py --design lofo --labels relab --shard 0/2
python experiments/run_target_reference_r2_matched.py --design lofo --labels relab --shard 1/2
python experiments/run_target_reference_r2_matched.py --design random --seeds 20
python experiments/run_target_reference_r2_matched.py --design station --seeds 10
python experiments/run_target_reference_r2_matched.py --design station --labels relab --seeds 5
python revision2/R2-02/reference_stats_matched.py . revision2/R2-02

# EXP-077: combined CORAL + IW domain adaptation (R1-04b)
python experiments/run_transfer_r2_combined.py --exp EXP-077 --source a --targets b --adapt coral+iw --sweeps
python revision2/R1-04b/combined_arm.py . revision2/R1-04b

# R2-03 & R2-05: label-efficient adaptation on identical held-out files
python revision2/R2-03/label_efficient_matched.py . revision2/R2-03

# R1-08: deployability verdict surface (11,025 combinations)
python revision2/R1-08/verdict_surface.py . revision2/R1-08
python revision2/R1-08/one_at_a_time.py revision2/R1-08

# R1-05: 20-capture PCAP framing & flow-level minimum byte checks (requires data/raw/d_b/pcap)
python revision2/R1-05/pcap_all_captures.py data/raw/d_b/pcap revision2/R1-05 1
python revision2/R1-05/pcap_all_captures.py data/raw/d_b/pcap revision2/R1-05 2
python revision2/R1-05/pcap_summary.py revision2/R1-05
python revision2/R1-05/flow_level_check.py . revision2/R1-05
```

---

## Configuration & Methodological Guardrails

- **Root configuration ([`configs/base.yaml`](configs/base.yaml)):** Defines split seeds (`101`–`105`), model seeds (`11, 22, 33`), windowing (`16` records, short-flow drop policy), primary normalization (`source`), and operational sweep parameters ($\pi_{\text{primary}} = 0.002$, $\lambda_B = 240{,}000$ flows/h).
- **Decision log ([`configs/decisions.md`](configs/decisions.md)):** Records methodological decisions `D-001` through `D-038`.
- **Experiment catalog ([`EXPERIMENTS.md`](EXPERIMENTS.md) & [`configs/experiment_registry.yaml`](configs/experiment_registry.yaml)):** Documents experiment questions, commands, outputs, and claims retired after measurement (`scripts/check_withdrawn_claims.py`).
- **Project invariants:**
  1. Fit normalization, feature selection, and thresholds strictly on source data; log target reads.
  2. Enforce group-disjoint splits whenever a group key exists (`session`, `source IP`, `capture file`).
  3. Report precision and alert burden from pooled confusion counts with cluster-bootstrap intervals rather than unweighted per-fold precision averages.
  4. Retain and report negative results; withdraw contradicted claims explicitly.

---

## Limitations & Scope

- **Latency measurement scope:** RIC decision-loop timings (`EXP-061`) were measured on a single host using FlexRIC with an emulated E2 node (no physical radio and no real E2 node). Flow-level feature-to-xApp transport latency was not measured.
- **5G-NIDD label validation scope:** Corrected 5G-NIDD labels (`results/EXP-072/`) cover all 20 capture files via flow-record/capture correspondence without per-flow packet-level payload reconstruction.
- **Excluded manuscript files:** LaTeX manuscript files (`paper/`), generated `.tex` tables (`tables/`), and rendered figures (`figures/`) are ignored in `.gitignore` on `revision-2` and must be restored from submission archives if building the PDF locally.

---

## Citation & Authors

**Paper:** *Cross-Corpus Evaluation of 5G Flow Intrusion Detectors: Label Faults, Transfer, and Alert Burden*  
**Venue:** *IEEE Access* (Manuscript ID: `Access-2026-49092`)  
**Authors:** Adeel Ahmad, Arshad Ali, Eraj Khan, Gahangir Hossain, and Ali Akarma
