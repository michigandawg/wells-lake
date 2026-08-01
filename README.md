# Sahara Location phone setup

This installer creates a Debian ARM64 environment inside Termux, installs the official OpenAI Codex CLI, adds the initial Python and GDAL geospatial stack, and creates the Sahara Location project.

It does not root Android and does not require Shizuku. Codex operates inside the Termux and Debian environment. Android folders remain inaccessible unless you explicitly grant Termux access.

## Install

First, download `sahara_termux_setup.sh` from ChatGPT into the Android Downloads folder.

Open Termux and run these three short commands, one at a time:

```bash
termux-setup-storage
```

Android may display a file access permission. Select Allow, return to Termux, and then run:

```bash
cd /sdcard/Download
```

```bash
bash "$(ls -t sahara_termux_setup*.sh 2>/dev/null | head -n 1)"
```

The initial installation downloads Debian, Codex, Python, GDAL, and scientific packages. Keep the phone charging and allow at least 5 GB of free storage.

Codex then prints a web address and a one time code. Open the address, sign in with the ChatGPT account, and enter the code. The installer starts Codex in the Sahara Location project after authentication.

## Open the project later

Type this whenever you reopen Termux:

```bash
sahara
```

That command enters Debian, opens the project, and starts Codex with interactive approvals.

## Apply the methodology upgrade

This upgrade preserves existing Phase 1 files, adds the mandatory 160.934 kilometre inland eligibility check, installs the revised multisensor evidence model, and adds secure Earthdata and NISAR catalogue tools. It does not rebuild Debian or repeat the Codex login.

Run these commands inside the Debian environment or have Codex run them from the Sahara Location project:

```bash
upgrade_dir="$(mktemp -d)"; curl -fL https://github.com/michigandawg/wells-lake/archive/refs/heads/sahara-location.tar.gz -o "$upgrade_dir/upgrade.tgz"
```

```bash
tar -xzf "$upgrade_dir/upgrade.tgz" -C "$upgrade_dir" --strip-components=1
```

```bash
SAHARA_PROJECT_DIR="$HOME/sahara_location" bash "$upgrade_dir/apply_sahara_upgrade.sh"
```

The installer makes one backup named `AGENTS.md.pre_methodology_upgrade`, updates only managed upgrade files, creates the project virtual environment, installs the catalogue dependencies, and runs the project tests. Rerunning it is safe.

The Earthdata authorization checklist is installed at `docs/research/earthdata_authorization.md`. Do not put an Earthdata token in a command, prompt, chat, or Git repository.

## Interrupted installation

Run the second and third commands again. The setup preserves the existing Debian environment and Sahara project, then completes missing installation work.

## Data storage

Raw regional satellite rasters are excluded from Git because they can exceed normal GitHub file and repository limits. The project stores code, manifests, checksums, vector layers, reduced analytical products, maps, and reports in Git.

The phone is suitable for project development, catalog searches, spatial subsets, candidate scoring, and reduced products. Full regional mosaics may require a larger computer or remote Linux processing later.

## Access boundary

The launcher uses Codex without its internal Linux sandbox because Android generally prevents Bubblewrap from working inside Proot. The Debian Proot environment and Android application permissions provide the outer boundary. Codex still uses interactive approval prompts. Do not grant Termux access to unrelated sensitive Android folders.
