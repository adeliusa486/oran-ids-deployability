# Analyses added in the final revision (after acceptance)

Every number added to the manuscript in this revision is a macro in `numbers_r2.tex`,
written by `make_numbers_r2.py` from the output files below. Environment: Python 3.11.9 with
the pinned versions of `requirements.lock` (scikit-learn 1.8.0, NumPy 2.3.5, XGBoost 3.2.0,
SciPy 1.17.1). Raw corpora as in `REPRODUCE.md` (SHA-256 checked).

| Folder | Reviewer item | What it holds | Command |
|---|---|---|---|
| `../results/EXP-076/`, `../experiments/run_target_reference_r2_matched.py` | R2-02, R2-04 | In-target references with each unit's training size matched to its paired transfer split (EXP-068 otherwise unchanged) | `python experiments/run_target_reference_r2_matched.py --design lofo --labels clean --shard 0/2` (and `1/2`, `--labels relab`, `--design random --seeds 20`, `--design station --seeds 10`, `--design station --labels relab --seeds 5`) |
| `R2-02/` | R2-02, R2-04 | Reference statistics with matched sizes beside the shipped ones (`reference_vs_transfer_240k_vs_matched.csv`) | `python revision2/R2-02/reference_stats_matched.py . revision2/R2-02` |
| `R2-04/` | R2-04 | The paper's generator rerun with matched references, and the diff of macros and Table 5 rows | `python revision2/R2-04/regen_assets_matched.py . revision2 revision2/R2-04` |
| `R2-03/` | R2-03, R2-05, R1-04b | Label-efficient arm against plain transfer on identical held-out files, 95% intervals over draws, adaptation arms on the same files, Fig. 5 | `python revision2/R2-03/label_efficient_matched.py . revision2/R2-03`, then `fig_label_efficient_r2.py` |
| `../results/EXP-077/`, `../experiments/run_transfer_r2_combined.py`, `R1-04b/` | R1-04b | Combined CORAL+IW arm over the 20 transfer splits and its summary | `python experiments/run_transfer_r2_combined.py --exp EXP-077 --source a --targets b --adapt coral+iw --sweeps`, then `python revision2/R1-04b/combined_arm.py . revision2/R1-04b` |
| `R1-08/` | R1-02b, R1-07b, R1-08 | Verdict surface of the deployability test over 11,025 combinations of bounds and prevalences (reproduces Table 8 at the declared bounds), Table 9 | `python revision2/R1-08/verdict_surface.py . revision2/R1-08`, `one_at_a_time.py`, `make_table.py` |
| `R1-05/` | R1-05 | Link-layer overhead of every IPv4 frame in all 20 raw 5G-NIDD captures, and the byte check on every flow of 5G-NIDD and the 5G core corpus | `python revision2/R1-05/pcap_all_captures.py data/raw/d_b/pcap revision2/R1-05 1` (then `2`), `pcap_summary.py`, `flow_level_check.py` |
| `ED-02/` | Editor | Registry verification of all 58 references (report only, no entry changed) | reference-verify `verify_bib.py` |
