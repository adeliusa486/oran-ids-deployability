<div align="center">

# 📡 Cross-Corpus Evaluation of 5G Flow Intrusion Detectors
### *Label Faults, Transfer, and Alert Burden*

[![IEEE Access](https://img.shields.io/badge/IEEE%20Access-Access--2026--49092-00629B?style=flat-square&logo=ieee&logoColor=white)](#citation--authors)
[![Revision](https://img.shields.io/badge/Branch-Revision%202-2EA44F?style=flat-square&logo=git&logoColor=white)](#revision-status)
[![Python](https://img.shields.io/badge/Python-%E2%89%A5%203.11-3776AB?style=flat-square&logo=python&logoColor=white)](#installation--environment-setup)
[![Experiments](https://img.shields.io/badge/Experiments-EXP--000%E2%80%93EXP--077-6F42C1?style=flat-square)](#reproducibility--experimental-workflow)
[![Reproducibility](https://img.shields.io/badge/Pinned%20Env-requirements.lock-orange?style=flat-square)](#installation--environment-setup)

**Adeel Ahmad** · **Arshad Ali** · **Eraj Khan** · **Gahangir Hossain** · **Ali Akarma**  
*Islamic University of Madinah · Higher Colleges of Technology · University of North Texas*

---

[Overview](#overview) •
[Findings](#main-findings) •
[Layout](#repository-layout) •
[Setup](#installation--environment-setup) •
[Data](#data-setup--provenance) •
[Reproduce](#reproducibility--experimental-workflow) •
[Guardrails](#configuration--methodological-guardrails) •
[Citation](#citation--authors)

</div>

---

<a id="revision-status"></a>
## 📌 Revision Status

> [!NOTE]
> **Revision 2 (`revision-2` branch, November 2026).** Added matched-size in-target reference baselines (`EXP-076`), combined CORAL + importance-weighting domain adaptation (`EXP-077`), and the [`revision2/`](revision2/README.md) verification suite (`R1-04b`, `R1-05`, `R1-08`, `R2-02`, `R2-03`, `R2-04`, `ED-02`). Manuscript LaTeX sources, compiled PDFs, figures, LaTeX tables, and peer-review reports are excluded from version control via [`.gitignore`](.gitignore) so this branch serves as a clean, code-and-results reproducibility repository.

> [!TIP]
> **Revision 1 (November 2026, retained for the record).** Corrected 5G-NIDD byte accounting (Argus counts the 14-byte Ethernet header per packet; decision `D-035`), re-ran all shared-feature 5G-NIDD experiments (`EXP-064`–`EXP-075`), and archived corrected 5G-NIDD labels (`281,529` rows of `Combined.csv`) in [`results/EXP-072/corrected_labels/`](results/EXP-072/corrected_labels).

---

<a id="overview"></a>
## 🧭 Overview

Network intrusion detectors for 5G and O-RAN traffic are frequently reported above 99% accuracy on random splits of a single dataset. This repository measures what held-out single-corpus accuracy actually predicts about deployment. It evaluates a unified pipeline—six supervised architectures (`LR`, `DT`, `RF`, `XGB`, `HGB`, `MLP`) alongside input-blind and nearest-neighbor baselines—across three public 5G/O-RAN corpora (**NetsLab-5GORAN-IDD**, **5G-NIDD**, and the **DLTeamTUC 5G core datasets**):

```mermaid
flowchart LR
    A["📂 Source Corpus<br/>D_A (NetsLab, Zeek)"] --> B["🔒 Split Ladder<br/>Random → Session / IP / File"]
    B --> C["⚖️ Shared Feature Space<br/>Byte-Corrected (D-035)"]
    C --> D["🔁 Cross-Corpus Transfer<br/>D_B (5G-NIDD) & D_C (NFStream)"]
    D --> E["🧪 Adaptation Arms<br/>CORAL · DANN · IW · CORAL+IW · k-Shot"]
    E --> F["🚨 Deployability Gate<br/>π = 0.002 · Pooled Counts"]
    F --> G["⏱️ Latency Profiling<br/>ONNX Runtime & FlexRIC xApp"]
```

---

## ✨ Key Capabilities

| Capability | Implementation | Purpose |
|---|---|---|
| 🔒 **Source-Only Fitting** | [`src/oran_ids/data.py`](src/oran_ids/data.py) | Fits normalization, feature selection, and thresholds strictly on source data; logs every target read to [`target_access.log`](results/EXP-026/logs/target_access.log). |
| 🧩 **Group-Disjoint Splits** | [`src/oran_ids/splits/grouped.py`](src/oran_ids/splits/grouped.py) | Enforces zero overlap across capture sessions, source IP addresses, and capture files with runtime assertions. |
| ⚖️ **Shared Feature Space** | [`src/oran_ids/features/shared.py`](src/oran_ids/features/shared.py) | Harmonizes Zeek (`D_A`), Argus (`D_B`), and NFStream (`D_C`) flows under [`shared_space.yaml`](configs/features/shared_space.yaml). |
| 📐 **Pooled Statistics** | [`analysis/`](analysis) | Computes operational precision, false-positive rate, and alert burden from pooled confusion counts with `2,000`-replicate cluster-bootstrap CIs. |
| 🧾 **Full Artifact Traceability** | [`results/`](results) & [`revision2/`](revision2/README.md) | Ships per-split runs, grouped threshold counts, provenance JSONs (`EXP-000`–`EXP-077`), and Revision 2 audit scripts. |

---

<a id="main-findings"></a>
## 📊 Main Findings

### Core & Revision 1 Findings

| Question | Key Result | Paper |
|---|---|---|
| 🎲 **Does a random split inflate scores?** | Radio-layer macro-F1 rises by `0.13` over a session-disjoint split (95% corrected CI `-0.01` to `0.27`, not significant for any single architecture); for two sequence models the gain is `0.16`–`0.19` and significant. A nearest-neighbor lookup gains about as much, consistent with capture-session recognition. | `VI-A` |
| ⏳ **Do detectors drift over time?** | The radio capture is ordered by scenario, so a time split hides attack categories. With categories covered, time order cannot be separated from session variation. A held-out benign session draws an FPR between `0.00` and `0.98`. | `VI-B` |
| 🏷️ **Are 5G-NIDD's labels consistent?** | **No.** `59%` of benign flows are content copies of UDP-flood records labeled as attacks in the other base station's capture, with addresses pointing to that station's attacker. No record-level classifier exceeds balanced accuracy `0.766` (`0.753` in the shared space). | `VI-C` |
| 📈 **Does a published 99.9% survive?** | The authors' pipeline reproduces (`99.87%`–`99.96%` accuracy) but relies on two record-position fields; without them it drops to `76.9%`, and lower again on held-out capture files and base stations. | `VI-C` |
| 🔀 **Does a detector transfer between corpora?** | Balanced accuracy on 5G-NIDD is `0.53`–`0.63` on all flows and `0.61`–`0.78` on consistent-label flows, below in-target bounds; on consistent flows the loss vs. held-out source data is significant for one of six architectures. | `VI-D` |
| 🚨 **Is it usable at a realistic base rate?** | At declared prevalence $\pi = 0.002$, no transferred detector exceeds operational precision `0.092` while keeping recall above `10%` (`0.063` on consistent 5G-NIDD flows). **Zero** transferred architectures pass the deployability test. | `VI-G, VII-B` |
| 🧪 **Does it hold on a third corpus?** | Largely. On 5G core NFStream flows (`D_C`), detectors find the SYN flood (recall `1.00` from NetsLab, `0.71`–`1.00` from 5G-NIDD) but flag `16%`–`81%` of normal flows (`BA 0.60–0.74` from NetsLab, `0.42–0.85` from 5G-NIDD, vs. `0.99` random-split in-target). | `VI-F` |
| 🔧 **Is the exporter the cause?** | **Not on its own.** Re-extracting 5G-NIDD with Zeek yields no better transfer (`BA 0.43–0.56` on all flows, `0.41–0.79` without copies), pointing to traffic composition or undocumented NetsLab Zeek settings. | `VI-E` |
| ⏱️ **Does it meet the RIC latency budget?** | For radio window detectors, **yes on one host**: as a C xApp in FlexRIC with an emulated E2 node, decision + control takes `4.45`–`4.95 ms` at p99 (`10 ms` reports), mostly in the RIC path. Flow-level transport latency was not measured. | `VI-I` |
| 🧮 **How should precision be estimated?** | Averaging precision over folds inflates the best-to-worst ratio between architectures from `1.45` (pooled counts) to `16.0`. | `VI-G` |

### Revision 2 Verification Outcomes

All Revision 2 verification scripts, inputs, and logs are archived in [`revision2/`](revision2/README.md):

| Item | Verification | Observed Outcome | Location |
|---|---|---|---|
| **R1-04b** | Combined `CORAL+IW` adaptation (`EXP-077`, 20 splits) | Best clean BA is `0.81` (`MLP`; trees `0.48`–`0.55`), trailing `source+1` target adaptation on identical held-out files. | [`revision2/R1-04b/`](revision2/R1-04b) |
| **R1-05** | All 20 raw 5G-NIDD PCAPs (`6,298,626` frames) & flow minima | `94.76%` 14-byte Ethernet, `2.56%` VLAN, `2.44%` IP-len artifact; `0` flows below IP minimum across `1,179,566` `D_B` and `39,425` `D_C` flows. | [`revision2/R1-05/`](revision2/R1-05) |
| **R1-08** | Deployability verdict surface across `11,025` bound/prevalence combos | **0 passing combinations** across all 6 models and 3 views ($\delta \in [0.05, 0.40]$, $r_{\min} \in [0.1, 0.9]$, $A_{\max} \in [20, 10000]$, $\rho \in [0.01, 0.5]$, $\pi \in [0.0005, 0.05]$). | [`revision2/R1-08/`](revision2/R1-08) |
| **R2-02 / R2-04** | Matched training-size references (`EXP-076`, `142,824`–`212,205` flows) | Reference-vs-transfer statistical significance outcomes remain unchanged vs. fixed `240k` references. | [`revision2/R2-02/`](revision2/R2-02) |
| **R2-03 / R2-05** | Label-efficient arm vs. `k=0` on identical held-out files | Equal `n_eval` asserted across all 384 rows; 95% $t$-intervals confirm paired gains excluding `0` only for `HGB` and `MLP`. | [`revision2/R2-03/`](revision2/R2-03) |
| **ED-02** | Registry verification of all 58 manuscript references | Verified with zero bibliography entry additions/removals (`verification_report.md`). | [`revision2/ED-02/`](revision2/ED-02) |

---

<a id="repository-layout"></a>
## 🗂️ Repository Layout

```text
.
├── src/oran_ids/        # Core library: data loaders, shared features, models, splits, metrics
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
> `paper/`, `tables/`, `figures/`, and manuscript/peer-review reports are intentionally excluded from `revision-2` via [`.gitignore`](.gitignore).

---

<a id="installation--environment-setup"></a>
## ⚙️ Installation & Environment Setup

**Requirements:** Python `>=3.11` (all shipped results were produced with Python `3.11.9` and the exact pinned versions in [`requirements.lock`](requirements.lock)). Approximately `8 GB` of free RAM is recommended for re-running full corpus experiments.

<details open>
<summary><b>Option A: venv + pip (Recommended for exact reproduction)</b></summary>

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

</details>

<details>
<summary><b>Option B: Conda + Optional Extras</b></summary>

```bash
conda env create -f environment.yml
conda activate oran-ids
pip install -r requirements.lock
```

Optional extras defined in [`pyproject.toml`](pyproject.toml):

```bash
pip install -e ".[seq]"   # PyTorch (only needed for EXP-050 GRU / 1D-CNN)
pip install -e ".[dev]"   # pytest, pytest-cov, hypothesis, pre-commit, ruff
```

*(Note: `pytest==8.4.2` is also pinned in [`requirements.lock`](requirements.lock).)*

</details>

---

<a id="data-setup--provenance"></a>
## 📦 Data Setup & Provenance

Raw corpora are public and **not** redistributed here (`data/raw/` is gitignored). Download and place them as shown below:

| Symbol | Corpus | Role | Exporter | Download | Local Path | Checksum |
|---|---|---|---|---|---|---|
| `D_A` | **NetsLab-5GORAN-IDD** (`CC-BY-4.0`) | Source (training) | Zeek | [Zenodo 18923275](https://zenodo.org/records/18923275) | `data/raw/d_a/` | [`d_a_files.json`](data/provenance/d_a_files.json) |
| `D_B` | **5G-NIDD** (`CC-BY-4.0`) | Target (transfer), audited | Argus | [Fairdata Etsin](https://etsin.fairdata.fi/dataset/9d13ef28-2ca7-44b0-9950-225359afac65) | `data/raw/d_b/` | [`d_b_files.json`](data/provenance/d_b_files.json) |
| `D_C` | **DLTeamTUC 5GDatasets** (no license stated) | Second target | NFStream | [GitHub `e71267c`](https://github.com/DLTeamTUC/5GDatasets) | `data/raw/d_c/` | [`d_c_files.json`](data/provenance/d_c_files.json) |

For raw PCAP verification (`revision2/R1-05/`) and Zeek re-extraction (`EXP-063`), place the 20 raw 5G-NIDD capture files under `data/raw/d_b/pcap/`.

Verify environment and dataset SHA-256 checksums:

```bash
python scripts/reproduce.py check
```

Every programmatic read of `D_B` and `D_C` is appended to [`results/EXP-026/logs/target_access.log`](results/EXP-026/logs/target_access.log).

---

<a id="reproducibility--experimental-workflow"></a>
## 🔬 Reproducibility & Experimental Workflow

Full step-by-step instructions are documented in [`REPRODUCE.md`](REPRODUCE.md) and [`revision2/README.md`](revision2/README.md).

### 1. Run Unit Tests & Inspect Registered Experiments

```bash
python -m pytest -q
python scripts/reproduce.py list                 # list registered experiments & commands
python scripts/reproduce.py experiment EXP-055   # re-run a single experiment from raw data
```

> [!IMPORTANT]
> `python scripts/reproduce.py paper` and the `Makefile` `paper` target expect `paper/` and `tables/generated/`, which are excluded from `revision-2` via `.gitignore`. On a clean clone of `revision-2`, use `scripts/reproduce.py check` / `list` / `experiment` or run the standalone scripts in `analysis/` and `revision2/`.

### 2. Re-Run Revision 2 Experiments & Verification Analyses

```bash
# EXP-077: combined CORAL + IW domain adaptation (R1-04b)
python experiments/run_transfer_r2_combined.py --exp EXP-077 --source a --targets b --adapt coral+iw --sweeps
python revision2/R1-04b/combined_arm.py . revision2/R1-04b

# R2-03 & R2-05: label-efficient adaptation on identical held-out files
python revision2/R2-03/label_efficient_matched.py . revision2/R2-03

# R1-08: deployability verdict surface (11,025 combinations)
python revision2/R1-08/verdict_surface.py . revision2/R1-08
python revision2/R1-08/one_at_a_time.py revision2/R1-08
```

<details>
<summary><b>Expand EXP-076 matched-reference shards & R1-05 PCAP verification commands</b></summary>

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

# R1-05: 20-capture PCAP framing & flow-level minimum byte checks (requires data/raw/d_b/pcap)
python revision2/R1-05/pcap_all_captures.py data/raw/d_b/pcap revision2/R1-05 1
python revision2/R1-05/pcap_all_captures.py data/raw/d_b/pcap revision2/R1-05 2
python revision2/R1-05/pcap_summary.py revision2/R1-05
python revision2/R1-05/flow_level_check.py . revision2/R1-05
```

</details>

---

<a id="configuration--methodological-guardrails"></a>
## 🛡️ Configuration & Methodological Guardrails

- **Root configuration ([`configs/base.yaml`](configs/base.yaml)):** Defines split seeds (`101`–`105`), model seeds (`11, 22, 33`), windowing (`16` records, short-flow drop policy), primary normalization (`source`), and operational sweep parameters ($\pi_{\text{primary}} = 0.002$, $\lambda_B = 240{,}000$ flows/h).
- **Decision log ([`configs/decisions.md`](configs/decisions.md)):** Records methodological decisions `D-001` through `D-038`.
- **Experiment catalog ([`EXPERIMENTS.md`](EXPERIMENTS.md) & [`experiment_registry.yaml`](configs/experiment_registry.yaml)):** Documents experiment questions, commands, outputs, and claims retired after measurement ([`check_withdrawn_claims.py`](scripts/check_withdrawn_claims.py)).
- **Project invariants:**
  1. Fit normalization, feature selection, and thresholds strictly on source data; log target reads.
  2. Enforce group-disjoint splits whenever a group key exists (`session`, `source IP`, `capture file`).
  3. Report precision and alert burden from pooled confusion counts with cluster-bootstrap intervals rather than unweighted per-fold precision averages.
  4. Retain and report negative results; withdraw contradicted claims explicitly.

---

## ⚠️ Limitations & Scope

- **Latency measurement scope:** RIC decision-loop timings (`EXP-061`) were measured on a single host using FlexRIC with an emulated E2 node (no physical radio and no real E2 node). Flow-level feature-to-xApp transport latency was not measured.
- **5G-NIDD label validation scope:** Corrected 5G-NIDD labels (`results/EXP-072/`) cover all 20 capture files via flow-record/capture correspondence without per-flow packet-level payload reconstruction.
- **Excluded manuscript artifacts:** LaTeX manuscript files (`paper/`), generated `.tex` tables (`tables/`), and rendered figures (`figures/`) are ignored in [`.gitignore`](.gitignore) on `revision-2`.

---

<a id="citation--authors"></a>
## 📝 Citation & Authors

**Paper:** *Cross-Corpus Evaluation of 5G Flow Intrusion Detectors: Label Faults, Transfer, and Alert Burden*  
**Venue:** *IEEE Access* (Manuscript ID: `Access-2026-49092`)  
**Authors:** Adeel Ahmad, Arshad Ali, Eraj Khan, Gahangir Hossain, and Ali Akarma
