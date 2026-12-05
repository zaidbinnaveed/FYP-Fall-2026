# University GPU runbook (Phase R1 + R2 baseline)

This runbook takes you from an empty university machine to baseline results on your laptop at home.
- **No Claude Code is needed at the university.** Every step is a script that is already in the repository.
- **The scripts work on Windows and Linux.** Each step shows both versions.
- **Code:** `git clone` over HTTPS from the public GitHub repository. This is the only route for the code, and it needs no login. The machine clones `main`.
- **Dataset (recommended route): Google Drive.** Download `oscc_kaggle_kebede_v1.zip` (3,191,603,059 bytes) from the Drive folder `FYP-OSCC-data` into `ml_research\data\raw\kaggle_kebede\`. The scripts read the zip directly and nothing is unpacked.
  - **SHA-256:** `f75d25682388c85469995e16c543ebe4f889cbe8d4c521df37e2bbd1be4a6c0d` (MD5 `2a1ae4331427793950e73d3414b82640`). Check the download against it before running anything (section 1).
  - The zip holds the Kaggle dataset unchanged and uncompressed (`kaggle_kebede/{train,val,test}/{Normal,OSCC}`, 5,192 files).
  - It was checked at home with `prepare --manifest-only`, giving the same manifest as the extracted folder (every row equal apart from the `kaggle_kebede/` path prefix). On 22 Nov 2026, with ADR-0005: 1,179 images kept, 35 label-conflict images excluded (ADR-0003), 2 reviewed pairs applied, split 829 / 174 / 176, leakage test passed. (On 21 Nov, at the old threshold of 6: 1,172 kept, 41 excluded.)
  - Other routes (section 1): the original Kaggle `archive.zip` on a USB stick, or the extracted folder.
- **Never store a password, token or key on the university machine.**
  - Sign in to Google only in a browser **private/incognito window**, only to download the zip, and sign out afterwards. Never let the browser save the password.
  - Do not sign in to Kaggle or GitHub there.

---

## 0. At home, before you go

**What the dataset looks like** (checked 18 Nov 2026 on the extracted folder; 5,192 files):

```
kaggle_kebede/
  train/Normal  231 originals + 2,204 aug_<n>_<n>.jpg     train/OSCC  747 originals + 1,764 aug_*
  val/Normal     28 originals                             val/OSCC     92 originals
  test/Normal    31 originals                             test/OSCC    95 originals
```

- Originals are named like `Normal_100x_12.jpg` / `OSCC_400x_7.jpg`, mostly 2048×1536 (some portrait 1536×2048, one 1435×916).
- There are 1,224 originals in total (290 Normal, 934 OSCC), matching the Rahman release.
- The `aug_*` files are the publisher's 224×224 augmented copies. Their names carry no magnification and no link to the original. `prepare` excludes them by name, and the manifest lists each one.

**Route A (Google Drive) needs nothing more at home.** `oscc_kaggle_kebede_v1.zip` was uploaded to the Drive folder `FYP-OSCC-data` on 22 Nov 2026. rclone confirmed that the Drive copy has the same size (3,191,603,059 bytes), MD5 and SHA-256 as the local zip. The SHA-256 is `f75d25682388c85469995e16c543ebe4f889cbe8d4c521df37e2bbd1be4a6c0d`; it is also in section 1, so you can read it on GitHub at the university. Steps 1–3 below are only for route B (USB).

1. **Check that `archive.zip` finished downloading.**
   - No `.crdownload` or `.partial` file is left.
   - The zip opens and lists its files without errors.
   - Optional: list it in Python without unpacking it: `python -c "import zipfile,sys; z=zipfile.ZipFile(sys.argv[1]); print(len(z.namelist()), 'entries'); print(z.testzip() or 'CRC OK')" <zip>`
2. **Record its checksum.** You will compare it after copying.
   - Windows: `Get-FileHash -Algorithm SHA256 <zip>`
   - Linux: `sha256sum <zip>`
3. **Copy `archive.zip` to a USB stick** formatted as exFAT or NTFS.
   - Fallback only: if you bring the extracted `kaggle_kebede` folder instead, record its file count and size for comparison. Expect Count = 5192.
     - Windows: `Get-ChildItem -Recurse -File <folder> | Measure-Object -Property Length -Sum`
     - Linux: `find <folder> -type f | wc -l; du -sb <folder>`
4. **Check that `main` on GitHub has everything you need.** The university machine clones `main`.

## 1. Get the code and the zip onto the university machine

Work in a folder you own, so nothing needs admin rights. Examples: `C:\Users\<you>\oscc` or `D:\oscc` on Windows, `~/oscc` on Linux.

**Code: `git clone` only.** It is an HTTPS clone of a public repository, so it needs no credentials. Check first with `git --version`. If git is missing, ask IT to install Git. Do not bring the code another way: every run records the git commit.

```powershell
# Windows PowerShell (NOT "Run as administrator")
mkdir $HOME\oscc; cd $HOME\oscc
git clone https://github.com/zaidbinnaveed/FYP-Fall-2026.git
cd FYP-Fall-2026
```

```bash
# Linux
mkdir -p ~/oscc && cd ~/oscc
git clone https://github.com/zaidbinnaveed/FYP-Fall-2026.git
cd FYP-Fall-2026
```

**Dataset route A (recommended): Google Drive.**

1. Open a **private/incognito** browser window, go to https://drive.google.com and sign in.
2. Open the folder `FYP-OSCC-data` and download `oscc_kaggle_kebede_v1.zip`, about 3.2 GB. Google warns that it cannot scan a file this large for viruses; choose **Download anyway**.
3. Move the file from Downloads into the raw-data folder and check it. **The SHA-256 must be exactly** `f75d25682388c85469995e16c543ebe4f889cbe8d4c521df37e2bbd1be4a6c0d`, and the size 3,191,603,059 bytes. If it differs, the download is incomplete or corrupt: delete it and download again.

   ```powershell
   # Windows
   mkdir ml_research\data\raw\kaggle_kebede -Force
   move $HOME\Downloads\oscc_kaggle_kebede_v1.zip ml_research\data\raw\kaggle_kebede\
   Get-FileHash -Algorithm SHA256 ml_research\data\raw\kaggle_kebede\oscc_kaggle_kebede_v1.zip
   (Get-Item ml_research\data\raw\kaggle_kebede\oscc_kaggle_kebede_v1.zip).Length
   ```

   ```bash
   # Linux
   mkdir -p ml_research/data/raw/kaggle_kebede
   mv ~/Downloads/oscc_kaggle_kebede_v1.zip ml_research/data/raw/kaggle_kebede/
   sha256sum ml_research/data/raw/kaggle_kebede/oscc_kaggle_kebede_v1.zip
   stat -c %s ml_research/data/raw/kaggle_kebede/oscc_kaggle_kebede_v1.zip
   ```

4. **Sign out of Google now**: account picture → Sign out. Then close the private window. Nothing else needs Google.

With route A, `<dataset>` below is `ml_research/data/raw/kaggle_kebede/oscc_kaggle_kebede_v1.zip`.

**Dataset route B: `archive.zip` on a USB stick.** Copy it into the gitignored raw-data folder, then check that it copied correctly. Replace `E:` with your USB drive letter. The scripts only **read** `ml_research/data/raw/`; nothing there is ever moved, changed or deleted.

```powershell
# Windows
mkdir ml_research\data\raw\kaggle_kebede -Force
copy E:\archive.zip ml_research\data\raw\kaggle_kebede\
Get-FileHash -Algorithm SHA256 ml_research\data\raw\kaggle_kebede\archive.zip   # must match the hash taken at home
```

```bash
# Linux
mkdir -p ml_research/data/raw/kaggle_kebede
cp /media/<you>/<usb>/archive.zip ml_research/data/raw/kaggle_kebede/
sha256sum ml_research/data/raw/kaggle_kebede/archive.zip                       # must match the hash taken at home
```

**Fallback: the extracted folder.** Use this only if you brought the folder instead of the zip. `kaggle_kebede` holds `train/`, `val/` and `test/` directly.

```powershell
# Windows (robocopy is built in; /E copies sub-folders)
robocopy E:\kaggle_kebede ml_research\data\raw\kaggle_kebede /E
Get-ChildItem -Recurse -File ml_research\data\raw\kaggle_kebede | Measure-Object -Property Length -Sum   # Count must be 5192
```

```bash
# Linux
mkdir -p ml_research/data/raw && cp -r /media/<you>/<usb>/kaggle_kebede ml_research/data/raw/
find ml_research/data/raw/kaggle_kebede -type f | wc -l          # must be 5192
```

In the commands below, `<dataset>` is:
- route A (Google Drive, recommended): `ml_research/data/raw/kaggle_kebede/oscc_kaggle_kebede_v1.zip`;
- route B (USB): `ml_research/data/raw/kaggle_kebede/archive.zip`;
- the folder fallback: `ml_research/data/raw/kaggle_kebede`.

Put only **one** of these in `kaggle_kebede\`.

## 2. One-time setup (no admin rights)

`uni_setup` does the following:
- installs `uv` for your user only, plus Python 3.11;
- creates `ml_research/.venv`;
- installs the locked dependencies, with the CUDA build of PyTorch chosen from `nvidia-smi`.

It downloads several GB from the internet. It is safe to run again.

```powershell
# Windows
powershell -ExecutionPolicy Bypass -File ml_research\scripts\uni_setup.ps1
```

```bash
# Linux
bash ml_research/scripts/uni_setup.sh
```

The last line must read `SETUP COMPLETE`. Every failure prints `SETUP FAILED: <what> -- FIX: <how>`.

## 3. Readiness check (about 2–5 minutes)

`uni_check` checks the following, and finishes with a short GPU smoke run of all four models at batch size 32:
- the Python version;
- the GPU name and VRAM;
- free disk space (at least 40 GB);
- write access;
- the downloads of the pretrained weights.

The weights are cached in `ml_research/.cache/`.

```powershell
powershell -ExecutionPolicy Bypass -File ml_research\scripts\uni_check.ps1
```

```bash
bash ml_research/scripts/uni_check.sh
```

The last line must read `ALL CHECKS PASSED`. Each problem prints one line: `CHECK FAILED: <what> -- FIX: <how>`. The full output is saved to `ml_research/runs/uni_check.log`.

## 4. Optional dry run on synthetic data (a few minutes)

This proves the whole pipeline works on this machine before the real run. It uses separate folders, and its report step is *expected* to be refused, because the data is synthetic.

```powershell
# Windows
.\ml_research\.venv\Scripts\oscc-ml.exe make-test-zip --out ml_research\data\dryrun\test.zip --per-class 24 --augmented 1 --size 300x260
.\ml_research\.venv\Scripts\oscc-ml.exe uni-run --raw ml_research\data\dryrun\test.zip --data-root ml_research\data\dryrun\processed --runs-dir ml_research\data\dryrun\runs --dataset-version synthetic-dryrun --random-init --sweep-epochs 1 --epochs 1 --bootstrap 50 --latency-runs 5
Remove-Item -Recurse -Force ml_research\data\dryrun
```

```bash
# Linux
ml_research/.venv/bin/oscc-ml make-test-zip --out ml_research/data/dryrun/test.zip --per-class 24 --augmented 1 --size 300x260
ml_research/.venv/bin/oscc-ml uni-run --raw ml_research/data/dryrun/test.zip --data-root ml_research/data/dryrun/processed --runs-dir ml_research/data/dryrun/runs --dataset-version synthetic-dryrun --random-init --sweep-epochs 1 --epochs 1 --bootstrap 50 --latency-runs 5
rm -rf ml_research/data/dryrun
```

**Expected summary:**
- `prepare`, `sweep`, `train-all`, `evaluate` and `pack-results`: DONE.
- `report`: FAILED, with "synthetic dataset ... is never reported".

## 5. The real run

`uni_run` runs `prepare → sweep → train-all → evaluate → report → pack-results` in the background. It takes `<dataset>` from section 1; the examples use the Google Drive zip (route A). For route B, replace `oscc_kaggle_kebede_v1.zip` with `archive.zip`.

The tissue filter is the capped rule from ADR-0002 (`max_tissue_threshold: 40` in `protocol.yaml`). It is the default, so no extra option is needed.

```powershell
# Windows: opens a separate minimized window
powershell -ExecutionPolicy Bypass -File ml_research\scripts\uni_run.ps1 -Raw ml_research\data\raw\kaggle_kebede\oscc_kaggle_kebede_v1.zip
Get-Content -Wait ml_research\runs\uni_run.log      # watch progress (Ctrl+C stops watching, not the run)
```

```bash
# Linux: uses tmux if installed, otherwise nohup (survives logging out)
bash ml_research/scripts/uni_run.sh ml_research/data/raw/kaggle_kebede/oscc_kaggle_kebede_v1.zip
tail -f ml_research/runs/uni_run.log               # watch progress (Ctrl+C stops watching, not the run)
```

**What happens in each step:**
- **prepare:**
  - Reads the zip or folder one image at a time and computes SHA-256 and pHash.
  - Excludes the publisher's `aug_*` copies by name.
  - Removes duplicate and near-duplicate originals (SHA-256, pHash distance ≤ 4) and the 2 reviewed same-field pairs in `configs/data/reviewed_duplicates.yaml` (ADR-0005). The log line `reviewed duplicate list (ADR-0005): applied: 2 pair(s)` is expected; if a listed file is missing, `prepare` stops.
  - Excludes every duplicate cluster whose images carry both labels (ADR-0003). Expect 17 such clusters (14 byte-identical, 3 near-duplicate) and 35 excluded images; the log line `... carry both labels ...` is expected, and the run goes on.
  - Makes a grouped, stratified 70:15:15 split with seed 42 and runs the leakage test.
  - Writes 224×224 patches with the O5 rule and the ADR-0002 tissue cap.
  - Prints a count table per class, split and magnification. Keep it for the dataset audit.
- **sweep:** short runs of all four models for each learning rate in `protocol.yaml`; writes `runs/sweep/chosen_lr.json`.
- **train-all:** trains the four models with seed 42 and the chosen learning rate. The log shows seconds per epoch and an ETA.
- **evaluate:** the only step that reads the test split (audit M2). It predicts the test images from each run's `checkpoints/best.pt`, then computes tau from validation (and saves the validation curve), test metrics with 95% bootstrap CIs, per-magnification metrics, the confusion matrix with false-positive/false-negative image IDs, calibration (ECE), paired model comparisons (`runs/comparisons.json`), parameters, GFLOPs, CPU and GPU latency.
- **Observation record:** every sweep trial and training run writes `observations/epochs.jsonl` (per-epoch losses, validation AUC/recall/specificity/F1, LR, gradient norms, time, GPU memory, warnings) and `observations/training_summary.json` (best epoch, stop epoch and reason, resumes). `runs/decisions.jsonl` lists every decision with its reason (chosen and rejected LRs, kept checkpoint, tau, comparisons); `runs/environment.json` records the machine. All of this goes into `results_small.zip`.
- **Training journals:** after every sweep, training run and evaluation a plain-English `TRAINING_JOURNAL.md` is regenerated from those files only: one per run folder (what ran, the epoch table, the kept checkpoint and why training stopped, then tau and the test metrics with CIs), `runs/sweep/TRAINING_JOURNAL.md` (the chosen LR and why each other LR was rejected) and `runs/TRAINING_JOURNAL.md` (all steps and every decision with its reason). They are packed into `results_small.zip`; anything not yet run says "not yet run".
- **report:** writes `runs/report/baseline.md`, built from the run folders only.
- **pack-results:** writes `runs/export/results_small.zip` and `runs/export/checkpoints.zip`.

**While it runs:**
- **Windows:**
  - Do not sign out; lock the screen with Win+L instead.
  - The script keeps Windows awake.
- **Linux:** you may log out.

### 5a. Stopping and continuing later (same command, no new flags)

The run can be stopped at any point and continued later with **exactly the same command**. Results are identical (byte for byte) to a run that was never stopped; CI proves this on Windows and Ubuntu with hard kills and Ctrl+C at many points (`tests/test_resume_kill.py`).

- **To stop:** close the minimized window (Windows), or press Ctrl+C in it. Linux: `tmux attach -t oscc`, then Ctrl+C. The run stops at a safe point and records "interrupted at epoch N".
- **A power cut, crash or forced restart** is also safe. At most the epoch in progress is lost.
- **To continue:** run the same `uni_run` command again. It first prints a `Resuming:` summary:
  ```text
  Resuming: completed work is kept and skipped; unfinished work continues.
  prepare:   dataset present (re-checked; skipped if the input is unchanged)
  sweep:     7 of 20 trials complete, 1 unfinished, 12 not started
             resnet50 lr=0.0001: continues after epoch 1 of 5
  train-all: waits for the sweep
  report, pack-results: rebuilt at the end from the run folders
  ```
  If the sweep used `-ExtraArgs "--sweep-epochs","2"` (or `--sweep-epochs 2` on Linux), pass the same option again; the summary counts trials with the epochs you give.

**What is saved after every epoch** (`checkpoints/last.pt`, plus `best.pt` when validation AUC improves):
- model weights, optimizer, LR scheduler and mixed-precision GradScaler state;
- epoch, optimizer step count, early-stopping counter and best validation AUC;
- Python, NumPy, torch and CUDA random-number states, and the data-order state (each epoch's shuffling is seeded from seed and epoch);
- config hash, protocol version, dataset version and content, and git commit.

**How a checkpoint is written:**
- It is written to a temporary file, flushed to disk, read back and checked (SHA-256 recorded in `last.pt.json`), and only then renamed over the old one.
- The previous `last.pt` is kept until the new one has been checked.
- A corrupt or half-written checkpoint is rejected with a clear log line, and the run falls back to the previous one. If no checkpoint is usable, that model starts again from epoch 1.

**Logs:** `train_log.csv`, `observations/epochs.jsonl`, `runs/decisions.jsonl` and `TRAINING_JOURNAL.md` continue without duplicates or gaps.
- Every start, stop, resume and fallback is listed in the run's `events.jsonl` and in its journal ("Interruptions and resumes").
- An epoch that was trained but never saved is moved to `observations/discarded_epochs.jsonl`, then trained again.

**When the run refuses to continue:** it refuses if the code (git commit), `configs/protocol.yaml`, the model config, the dataset or the device changed since that run started. The message names each difference. Either:
- restore what changed (for example `git checkout <commit>`); or
- move the named run folder out of `ml_research/runs/`, to start that model again with the new settings.

Never edit `protocol.yaml` in the middle of a run unless the team has decided to restart.

**Runs started before checkpoint format 2.** That is code from before PR "checkpoint + resume", e.g. an earlier uni visit.
- Finished sweep trials and finished training runs are kept and skipped.
- An unfinished one is not resumed, because it carries no config/commit record to check. It is moved to `runs/superseded/` (or `runs/sweep/superseded/`) with a `SUPERSEDED.md` note, and that one model starts again.
- The logs of a superseded run still go into `results_small.zip`.

**Disk use** (measured checkpoint sizes; FP32 weights):

| Item | Size |
| --- | --- |
| `best.pt` / `last.pt` per model | ResNet50 90 / 269 MiB · EfficientNet-B0 16 / 46 MiB · DenseNet121 27 / 80 MiB · ViT-B/16 327 / 982 MiB |
| sweep | only the trial in progress has checkpoints. A finished trial's checkpoints are deleted, and their SHA-256 digests are kept in `run_info.json`. Peak about 2.6 GiB: ViT `last.pt` and `best.pt`, each briefly twice during a commit |
| training | only `last.pt` + `best.pt` per model: 1.8 GiB for all four. Peak about 3.1 GiB, while the ViT commits its last epoch |
| export | `checkpoints.zip` about 0.45 GiB (the four `best.pt`); `results_small.zip` a few MB |
| prepared patches (`data/processed`) | about 7.8 GB: 1,179 images × about 44 patches of 224×224×3 bytes. Upper bound 9.6 GB at 54 patches per image |
| dataset zip | 3.2 GB |

**Expected peak for the whole run: about 15 GB** (patches 7.8 + zip 3.2 + runs 3.1 + export 0.9 while it is rewritten), plus `.venv` and the pretrained-weights cache. Plan for 20 GB free. Before format 2, the sweep kept every trial's checkpoints: about 9 GiB more.

**When it ends,** the log finishes with a summary listing every step as DONE, SKIPPED, FAILED or INTERRUPTED, plus the total time.

## 6. Bring the results home

1. Copy these to the USB stick:
   - `ml_research/runs/export/results_small.zip`: configs, logs, metrics, predictions and the report. No checkpoints.
   - `ml_research/runs/export/checkpoints.zip`: the four best checkpoints, needed later for registration. About 0.5 GB for four FP32 models.
   - `ml_research/runs/uni_run.log`
2. **Leave no dataset copies behind on a shared machine.** After copying, delete `ml_research/data/` and `ml_research/runs/`, or the whole folder.
3. At home, in the repository:
   ```bash
   cd ml_research
   oscc-ml import-results /path/to/results_small.zip      # verifies SHA-256 of every file
   oscc-ml report --copy-to ../docs/results/baseline_fyp1.md
   ```
   Then commit `docs/results/baseline_fyp1.md` on a branch and open a PR. Never commit `runs/` or `data/`.

## 7. If something fails: send an error log

Send these files. They contain no passwords or keys:
- `ml_research/runs/uni_run.log`: full tracebacks.
- `ml_research/runs/uni_check.log`
- The output of `ml_research/.venv/Scripts/oscc-ml.exe env` (Windows) or `ml_research/.venv/bin/oscc-ml env` (Linux).

**Common problems:**

| Message | Fix |
| --- | --- |
| `SETUP FAILED: the NVIDIA driver supports CUDA X.Y, but torch ... is only built for cu132, cu134` | Ask IT to update the NVIDIA driver; this is the clean fix. As a last resort, rerun setup with an older PyTorch build, e.g. `uni_setup.ps1 -TorchVersion <v> -TorchvisionVersion <v> -CudaTag <tag>` (Linux: `--torch-version ... --torchvision-version ... --cuda-tag ...`). Every run records the versions actually used. |
| `CHECK FAILED: PyTorch cannot see a CUDA GPU` | Run `nvidia-smi`. If it fails, the driver is missing or broken: ask IT. |
| `CHECK FAILED: ... out of GPU memory at batch 32` | Close other GPU programs (see `nvidia-smi`). The protocol's batch size stays 32. |
| `CHECK FAILED: cannot download/load pretrained weights` | The machine needs internet access to download.pytorch.org and huggingface.co. Set `HTTPS_PROXY` if the university uses a proxy, or copy `ml_research/.cache/` from a machine that already has the weights. |
| `CHECK FAILED: only N GB free` | Free space, or clone onto a larger drive. |
| `prepare` fails with `name no class folder` | The dataset layout differs from what was expected (class folders must be named Normal or OSCC). Send the log; nothing is guessed. |
| `prepare` fails with `split proportions ...` | Similar images are being chained into very large groups. Rerun with a lower `--group-threshold` (via `oscc-ml prepare`) and send the log. |
| `another uni-run is already running` | One run is still active (check the other window, or `tmux ls`). Wait for it to finish. |
| `Refusing to resume <run>: it was started with different settings` | The code, `protocol.yaml`, the dataset or the device changed since that run started; the message lists each difference. Restore it, or move that run folder out of `ml_research/runs/` to start that model again (section 5a). |
| `checkpoint rejected: ... does not match its SHA-256 record` followed by `falling back to the previous checkpoint` | A checkpoint was cut short (power cut or full disk). Nothing to do: the run continues from the previous epoch. |
| `no usable checkpoint; restarting from epoch 1` | Both checkpoints of that model were damaged; it is trained again from the start (same result). Check free disk space. |
| `moved to ...superseded... and starting it again` | An unfinished run from before checkpoint format 2 (section 5a). Expected once after updating the code. |
| `the completed sweep used N epochs per trial; this command asks for M` | The sweep finished earlier with other `--sweep-epochs`; it is kept. Delete `runs/sweep/chosen_lr.json` only if the team decided to sweep again. |
| `RESULT: INTERRUPTED` | The run was stopped (window closed, Ctrl+C). Run the same command again. |
| PowerShell says scripts are disabled | Always start scripts with `powershell -ExecutionPolicy Bypass -File ...` as shown. This needs no admin rights. |

## 8. Kaggle first, then lab

The plan:
- Train as far as possible in Kaggle notebook sessions running in the background ("Save & Run All").
- Carry the progress to the lab PC (open 08:00–16:00) and finish there.

The code, the protocol and the results rules are identical on both. Only the machine changes, and every run records that change (section 8.6).

Kaggle facts used here (third-party guides citing Kaggle's documentation, Nov 2026; check your own Settings page):
- one GPU session lasts at most **12 hours**;
- the GPU quota is about **30 hours per week**;
- since 15 Sep 2026 the only notebook GPU is the **T4** (P100 retired).

The notebook stops 45 minutes before the 12 hours, so at least 30 minutes of margin are left.

> **Protocol: FYP-I budget (ADR-0007, errata E19, decided 30 Nov 2026).** The committed `configs/protocol.yaml` has max 20 epochs and patience 3 (`protocol_version: sds-appendix-a-v1-e19`), and the sweep uses 2 epochs per trial. Kaggle and the lab must use exactly this committed file, or the handoff is refused (section 8.5).
> - **Lab PC:** discard the earlier hand edit before checking out the commit: `git checkout -- ml_research/configs/protocol.yaml`.
> - `--sweep-epochs 2` is the notebook's default `EXTRA_ARGS`. At the lab, pass the same with `-ExtraArgs "--sweep-epochs","2"` (included in the command below).

### 8.1 One-time Kaggle setup

1. Sign in at kaggle.com. Click your profile picture, then **Settings**.
2. Under **Phone verification**, verify a phone number. Without it there is no GPU and no internet in notebooks.
3. On the same page, note the **GPU quota** for this week. It also shows in the notebook editor.

### 8.2 Create the notebook (once)

1. On GitHub, open `ml_research/notebooks/kaggle_runner.ipynb` and click **Download raw file**.
2. On Kaggle, click **Create**, then **New Notebook**. Then **File**, **Import Notebook**, and upload the file.
3. In the right-hand **Session options** panel:
   - **Accelerator:** GPU T4 x2. The run uses one GPU.
   - **Internet:** On.
4. Click **Add Input**, search for `ashenafifasilkebede/dataset`, and add it. It is the original release (5,192 JPEGs in `train/`, `val/` and `test/`).
5. Change nothing in the first cell except `EXTRA_ARGS` (see the box above). Keep it identical in every session.

### 8.3 Each Kaggle session

1. Click **Save Version**, choose **Save & Run All (Commit)**, then **Save**. The session runs in the background, so you can close the browser.
2. **From the second session on**, before saving:
   - click **Add Input**, then **Your Work** (or Notebooks), and pick this notebook. Add the **latest version's output**, the one with `oscc_progress.zip`;
   - remove any older output, because the notebook stops if it finds two progress zips.
3. **What the notebook does:**
   - prints the GPU;
   - checks out the previous session's commit (the first session uses `main`) and records it;
   - installs with `uni_setup.sh`, at the same pinned versions as the lab;
   - prepares the attached folder and **asserts the manifest**: identity `f770fb5f…3652` from `configs/data/expected_manifest.json`, 1,179 kept, 35 label-conflict exclusions, 829/174/176. It stops if it differs;
   - restores the previous progress, after checking its SHA-256, commit, configs and dataset;
   - runs `uni-run --time-limit … --progress-out /kaggle/working/oscc_progress.zip --save-progress-every 20`.
4. **To check progress:**
   - on the notebook's page, open the running version (bottom-left **View Active Events**, or **Versions**) and read the log;
   - when the version has finished, its **Output** tab shows `oscc_progress.zip`, `oscc_progress.zip.sha256`, `uni_run.log`, `session_info.json` and, at the very end, `results_small.zip` and `checkpoints.zip`;
   - the last cell prints the `status` summary: what is done, where each part continues, and the estimated time left.
5. **Weekly quota:** each session uses up to about 12 GPU hours, so about two full sessions fit in one week's ~30 h. The quota resets weekly.

### 8.4 Move to the lab PC

1. **On the lab PC, open a private browser window** and sign in to Kaggle. Open the notebook, its latest version, then the **Output** tab. Download:
   - `oscc_progress.zip`;
   - `oscc_progress.zip.sha256`;
   - `session_info.json`, which holds the commit.

   Then sign out and close the private window.
2. In PowerShell, in the repository folder:
   ```powershell
   git fetch
   git checkout -- ml_research/configs/protocol.yaml        # discard the lab's hand edit: only the committed file is used (ADR-0007)
   git checkout <commit from session_info.json>
   powershell -ExecutionPolicy Bypass -File ml_research\scripts\uni_setup.ps1   # safe to re-run; picks up dependency changes
   ml_research\.venv\Scripts\oscc-ml.exe restore-progress <Downloads>\oscc_progress.zip --sha256 <the value in oscc_progress.zip.sha256>
   powershell -ExecutionPolicy Bypass -File ml_research\scripts\uni_run.ps1 -Raw ml_research\data\raw\kaggle_kebede\oscc_kaggle_kebede_v1.zip -StopAt "15:40" -ExtraArgs "--sweep-epochs","2"
   ```
   `-ExtraArgs "--sweep-epochs","2"` must match the notebook's `EXTRA_ARGS` (ADR-0007).
3. **What `restore-progress` does:**
   - It refuses on a wrong SHA-256, a corrupt file, another commit, any changed config file or another dataset.
   - It moves an existing `ml_research\runs` (for example from an earlier lab visit) aside to `runs_before_restore_<time>`, never mixed in.
4. **What `uni_run` does at the lab:**
   - It prepares the lab's copy of the dataset and asserts the same manifest identity.
   - It prints `Resuming: …` and continues every unfinished model from its last saved epoch.
   - It stops at a safe point before 15:40. Next morning, run the **same** `uni_run` command again.
5. When the summary says all steps DONE, take home the files in section 6.

### 8.5 When the handoff refuses

| Message | Cause and fix |
| --- | --- |
| `git commit: progress X, here Y` | `git checkout X` (the commit in `session_info.json`), then retry. |
| `config file protocol.yaml differs` | The lab copy of `protocol.yaml` is not the committed one (e.g. the E19 hand edit). Restore it as decided in the box above. |
| `SHA-256 … does not match the expected` | The download is incomplete. Download it again. |
| `the prepared manifest is NOT the recorded one` / `MANIFEST MISMATCH` | A different dataset or a damaged download. Do not train; send the log. |
| `Refusing to resume <run>` | The run started with other settings. See section 5a. |

### 8.6 Different GPUs are allowed and recorded

Continuing a run on another GPU type (Kaggle T4, then the lab GPU) is **valid** under the same protocol. It is **not bit-identical** to a run on one GPU, because GPU kernels round differently. The code never refuses for that reason alone. Each continued run logs:
- a `platform_changed` event in its `events.jsonl`, with the old and new GPU, platform and library builds;
- the same event in its `TRAINING_JOURNAL.md` ("Interruptions and resumes");
- the full list in `run_info.json` (`environments`).

The results chapter must say which models ran on which GPU(s).

### 8.7 How much is left, and estimates

`oscc-ml status --runs-dir <runs> --data-root <data> --sweep-epochs <same value>` (and the `Resuming:` block of every `uni_run`) prints:
- trials and models done;
- where each unfinished one continues;
- an **estimate** of the time left from the seconds per epoch measured on this run.

Training time is an upper bound, because early stopping usually ends a model sooner.

**Estimates before any measurement** (assumptions stated; replace them with the measured times after the first session):
- **Patches:** about 44 per image (sample of 60), so about 36,500 training and 7,700 validation patches per epoch.
- **T4 with mixed precision, batch 32, data loading not the bottleneck:** about 250 / 400 / 220 / 85 training images per second for ResNet50 / EfficientNet-B0 / DenseNet121 / ViT-B/16 (typical public T4 figures, not measured here); validation about 3× faster.
- **Seconds per epoch:** about 2.6 / 1.6 / 3.0 / 7.7 min, so **about 15 minutes for one epoch of all four models**.
- **Pessimistic case:** the speed the first lab visit reported (about 12 min per model-epoch, probably data-loading bound): about 48 minutes per epoch of all four.
- **Per Kaggle session:** about 10.75 h of training (12 h − 45 min margin − about 30 min setup and prepare), minus up to one epoch lost at each stop.

| Settings | Sweep | Training (upper bound) | Evaluate | Total | Kaggle sessions (optimistic … pessimistic) |
| --- | ---: | ---: | ---: | ---: | --- |
| SDS (sweep 5 epochs, max 50, patience 7) | 6.2 h … 20 h | ≤ 12.3 h … ≤ 40 h | ~0.3 h | ≤ 19 h … ≤ 60 h | 2 … 6 (the pessimistic case exceeds two weeks of quota) |
| E19 (sweep 2 epochs, max 20, patience 3) | 2.5 h … 8 h | ≤ 4.9 h … ≤ 16 h | ~0.3 h | ≤ 8 h … ≤ 24 h | 1 … 3 |

**Lab time left after N Kaggle sessions** ≈ total − N × 10.75 h. The lab gives about 7 h of training per day (08:15–15:40, minus about 30 min for the first prepare). For example, the SDS optimistic upper bound (19 h) after one Kaggle session leaves at most about 8 h, i.e. 1–2 lab days. After two sessions nothing is left. These are **estimates**: the first session's measured s/epoch replaces them.


### FAQ: stopping and continuing

- **Can I stop it at any time?** Yes. Close the window or press Ctrl+C; even a power cut is safe.
  Run the same command later; at most the epoch in progress is trained again.
- **Do I need a different command or flag to continue?** No. Use exactly the same command,
  including any `-ExtraArgs` (`--sweep-epochs`) you used before.
- **Will the results differ because the run was interrupted?** No. The chosen LR, checkpoints,
  tau, predictions and test metrics are byte-identical to an uninterrupted run (tested in CI).
- **Can I update the code (`git pull`) between visits?** Only at a point where nothing is
  unfinished, or accept that the unfinished model starts again. A run refuses to continue on a
  different git commit (section 5a), so that one run never mixes two code versions.
- **Can I copy `ml_research/runs/` to another machine and continue there?** Only with the same
  code, configuration, dataset and device type (`cuda`); otherwise it refuses with the reason.
- **What do I bring home if the run is not finished?** Nothing yet. Leave `ml_research/runs/` and
  `ml_research/data/` on the machine and continue on the next visit. Then bring the files in
  section 6.

## 9. Optional: full-data dataset audit (not run for FYP-I)

**Optional, not run for FYP-I.** The committed `docs/results/dataset_audit.md` is a SAMPLE ONLY
report: the Kaggle results package of 30 Nov 2026 carries no full-data `dataset.json`
([`results/FYP1_RUN_RECORD.md`](results/FYP1_RUN_RECORD.md)). To produce the full-data report later,
run these on Kaggle or the lab GPU machine (never on the laptop: `prepare` cuts patches from every
kept image), inside `ml_research/` with the package installed (section 2, or the Kaggle notebook):

```bash
# 1. full prepare (manifest, dedup, grouped split, leakage test, 224 px patches, dataset.json)
oscc-ml prepare --raw <Kaggle zip or folder>             # default output: data/processed/oscc-unified-v1
# 2. confirm it is the same dataset as the FYP-I run (manifest identity)
oscc-ml check-manifest --data-root data/processed/oscc-unified-v1
# 3. audit report from manifest.csv + dataset.json only
oscc-ml audit --prepared data/processed/oscc-unified-v1  # writes docs/results/dataset_audit.md
```

Bring `docs/results/dataset_audit.md` home (it is small) and commit it in its own PR. The report
labels itself SAMPLE or full; check the label before committing.
