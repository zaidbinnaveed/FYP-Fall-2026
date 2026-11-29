# ADR-0007: FYP-I compute budget (errata E19): max 20 epochs, patience 3, 2-epoch LR sweep

- **Status:** Decided by Zaid Bin Naveed on 30 Nov 2026 for the FYP-I baseline run (evaluation
  6 Dec 2026). Supervisor sign-off: [`../audit/SUPERVISOR_SIGNOFF.md`](../audit/SUPERVISOR_SIGNOFF.md),
  deviation 12.
- **Amends:** SDS Appendix A training budget (max 50 epochs, early-stopping patience 7) and the
  ADR-0004 / E15 sweep length (5 epochs per trial), for FYP-I only.
- **Errata:** E19 in [`../traceability.md`](../traceability.md).

## Context

The first university visit (26 Nov 2026) ran about 4 of 20 LR-sweep trials in about 4 hours. With
the SDS budget, the sweep plus training of four models does not fit the lab GPU time left before
the 6 Dec 2026 evaluation. The budget was therefore reduced by hand on the lab PC's
`protocol.yaml`; that copy was not under version control, so Kaggle sessions and the lab could
silently use different settings. This ADR puts the decision into the committed protocol.

## Decision

| Setting | SDS Appendix A / ADR-0004 | FYP-I (this ADR) | Where |
| --- | --- | --- | --- |
| Max epochs | 50 | **20** | `ml_research/configs/protocol.yaml` `training.max_epochs` |
| Early-stopping patience (val AUC) | 7 | **3** | `training.early_stopping.patience` |
| LR-sweep epochs per trial | 5 | **2** | `uni-run --sweep-epochs 2` (Kaggle notebook `EXTRA_ARGS`, lab `-ExtraArgs`) |
| Protocol version | `sds-appendix-a-v1` | **`sds-appendix-a-v1-e19`** | `protocol_version` |

Everything else in the protocol is unchanged: data, augmentation, optimizer, LR grid, batch size 32,
cosine schedule with 2 warm-up epochs, AMP, seed 42, evaluation (tau from validation, target recall
0.95, margin 0.05).

The committed file is the only copy. The lab PC discards its hand edit
(`git checkout -- ml_research/configs/protocol.yaml`) and checks out the commit the Kaggle session
recorded. Resume refuses any run whose configuration differs, and `restore-progress` refuses a
progress zip made with another `protocol.yaml` (PR #33), so a mixed budget cannot happen silently.

## Consequences

- Runs under this protocol count as protocol-compliant for FYP-I, because the protocol file itself
  carries the budget; the version string `sds-appendix-a-v1-e19` is recorded in every run folder.
- **Every FYP-I results chapter must state the deviation**: max 20 epochs, patience 3, 2-epoch sweep
  instead of 50 / 7 / 5.
- With a shorter budget, models may stop before full convergence; early stopping with patience 3
  may also stop on a short plateau. Training curves and stop reasons (`observations/`) are reported
  so the reader can judge this.
- The tests of the protocol (`ml_research/tests/test_protocol.py`) pin the FYP-I values.

## FYP-II

The FYP-II baseline reruns the full SDS settings (max 50 epochs, patience 7, 5-epoch sweep under
`sds-appendix-a-v1`), and compares them with the FYP-I runs.
