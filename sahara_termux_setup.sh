#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

readonly SAHARA_DEBIAN_ALIAS="debian"

log() {
  printf '\n%s\n' "$1"
}

die() {
  printf 'Setup stopped: %s\n' "$1" >&2
  exit 1
}

print_help() {
  cat <<'HELP'
Sahara Location Termux setup

Download sahara_termux_setup.sh to Android Downloads. Then run these commands in Termux:

1. termux-setup-storage
2. cd /sdcard/Download
3. bash "$(ls -t sahara_termux_setup*.sh 2>/dev/null | head -n 1)"

Complete the ChatGPT device authentication when prompted.
Type sahara after installation whenever you reopen Termux.
HELP
}

validate_termux() {
  case "${PREFIX:-}" in
    *com.termux*/files/usr) ;;
    *) die "This installer must run inside Termux" ;;
  esac

  command -v pkg >/dev/null 2>&1 || die "The Termux pkg command is unavailable"
}

emit_debian_setup() {
  cat <<'DEBIAN_SETUP'
#!/usr/bin/env bash
set -Eeuo pipefail

readonly TEST_MODE="${SAHARA_SETUP_TEST_MODE:-0}"
readonly PROJECT_DIR="${SAHARA_PROJECT_DIR:-$HOME/sahara_location}"

log() {
  printf '\n%s\n' "$1"
}

die() {
  printf 'Debian setup stopped: %s\n' "$1" >&2
  exit 1
}

on_error() {
  local exit_code=$?
  printf 'Debian setup failed near line %s with exit code %s\n' "${BASH_LINENO[0]}" "$exit_code" >&2
  exit "$exit_code"
}
trap on_error ERR

install_packages() {
  if [[ "$TEST_MODE" == "1" ]]; then
    return
  fi

  log "Updating Debian package information"
  apt-get update

  log "Installing Codex and geospatial prerequisites"
  DEBIAN_FRONTEND=noninteractive apt-get install -y \
    ca-certificates \
    curl \
    git \
    git-lfs \
    nodejs \
    npm \
    python3 \
    python3-venv \
    python3-pip \
    python3-numpy \
    python3-pandas \
    python3-scipy \
    python3-matplotlib \
    python3-gdal \
    python3-rasterio \
    python3-geopandas \
    gdal-bin \
    jq \
    unzip \
    build-essential

  local node_major
  node_major="$(node -p 'Number(process.versions.node.split(".")[0])')"
  [[ "$node_major" -ge 16 ]] || die "Codex requires Node 16 or newer"

  log "Installing the official OpenAI Codex CLI"
  npm install --global @openai/codex
}

write_if_absent() {
  local path="$1"
  if [[ -e "$path" ]]; then
    cat >/dev/null
    return
  fi
  cat >"$path"
}

ensure_gitignore_entry() {
  local entry="$1"
  local path="$PROJECT_DIR/.gitignore"
  touch "$path"
  grep -Fxq "$entry" "$path" || printf '%s\n' "$entry" >>"$path"
}

create_project() {
  log "Creating the Sahara Location project"
  mkdir -p \
    "$PROJECT_DIR/config" \
    "$PROJECT_DIR/data/raw" \
    "$PROJECT_DIR/data/interim" \
    "$PROJECT_DIR/data/processed" \
    "$PROJECT_DIR/docs/research" \
    "$PROJECT_DIR/notebooks" \
    "$PROJECT_DIR/outputs/maps" \
    "$PROJECT_DIR/outputs/reports" \
    "$PROJECT_DIR/src/sahara_location" \
    "$PROJECT_DIR/tests"

  write_if_absent "$PROJECT_DIR/AGENTS.md" <<'AGENTS'
# Sahara Location Project Instructions

## Objective

Identify and rank three plausible locations for a major ancient settlement in the Sahara using openly available satellite and terrain data.

Every candidate must be at least 160.934 kilometres from the modern coast and associated with a reconstructed meeting of at least two palaeorivers, river branches, lakes, wetlands, or other persistent water bodies.

## Analytical requirements

1. Reconstruct palaeodrainage before searching for settlement signatures.

2. Prioritize confluences, lake outlets, stable terraces, natural levees, defensible high ground, transport corridors, reliable water access, and land above the reconstructed floodplain.

3. Use characteristics that explain the initial establishment of durable major cities, while avoiding circular reasoning from modern population alone.

4. Incorporate the initial ALOS PALSAR result for the buried Tamanrasett system. Favor shallow dry sand, interdune corridors, eroded surfaces, valley margins, and terraces. Downweight thick dune fields where radar penetration and channel reconstruction are weakest.

5. Use independent data families where possible, including elevation, radar backscatter, optical imagery, geological maps, palaeoclimate evidence, and published field observations.

6. Keep observations, transformations, assumptions, scores, and conclusions separate. Record uncertainty for every inferred channel and candidate.

7. Do not claim that satellite evidence proves a city. The deliverable is a reproducible ranking for further remote sensing, geophysics, and field investigation.

8. Store code, manifests, checksums, vector layers, reduced rasters, maps, and reports in Git. Never commit raw regional satellite rasters.

## Initial deliverables

1. A documented data inventory with source, license, resolution, acquisition date, coverage, and checksum.

2. A reproducible palaeodrainage and confluence extraction pipeline.

3. A settlement suitability model with explicit weights and sensitivity analysis.

4. Three ranked candidate areas with coordinates, uncertainty bounds, supporting evidence, conflicting evidence, and recommended next scan.

5. A clear record of negative results so failed hypotheses are not silently recycled.
AGENTS

  write_if_absent "$PROJECT_DIR/README.md" <<'README'
# Sahara Location

Sahara Location is a reproducible geospatial research project for identifying and ranking ancient settlement candidate areas near reconstructed water confluences in the Sahara.

The project separates source data, derived products, analytical code, evidence, and uncertainty. Raw regional satellite rasters remain outside Git history.
README

  write_if_absent "$PROJECT_DIR/data/README.md" <<'DATAREADME'
# Data policy

`raw` contains downloaded source data and is excluded from Git.

`interim` contains reproducible intermediate products. Large rasters remain excluded unless they are deliberately reduced and documented.

`processed` contains compact analytical outputs suitable for review and version control.

Every download must have a manifest entry recording its source, license, spatial coverage, date, resolution, and checksum.
DATAREADME

  ensure_gitignore_entry "data/raw/"
  ensure_gitignore_entry "data/interim/**/*.tif"
  ensure_gitignore_entry "data/interim/**/*.tiff"
  ensure_gitignore_entry "data/processed/**/*.tif"
  ensure_gitignore_entry "data/processed/**/*.tiff"
  ensure_gitignore_entry "*.zip"
  ensure_gitignore_entry "*.tar"
  ensure_gitignore_entry "*.tar.gz"
  ensure_gitignore_entry ".venv/"
  ensure_gitignore_entry "__pycache__/"
  ensure_gitignore_entry ".env"
  ensure_gitignore_entry ".codex/"

  touch \
    "$PROJECT_DIR/config/.gitkeep" \
    "$PROJECT_DIR/data/interim/.gitkeep" \
    "$PROJECT_DIR/data/processed/.gitkeep" \
    "$PROJECT_DIR/docs/research/.gitkeep" \
    "$PROJECT_DIR/notebooks/.gitkeep" \
    "$PROJECT_DIR/outputs/maps/.gitkeep" \
    "$PROJECT_DIR/outputs/reports/.gitkeep" \
    "$PROJECT_DIR/src/sahara_location/.gitkeep" \
    "$PROJECT_DIR/tests/.gitkeep"

  if [[ ! -d "$PROJECT_DIR/.git" ]]; then
    git -C "$PROJECT_DIR" init -b main
  fi
}

install_launcher() {
  mkdir -p "$HOME/.local/bin"
  cat >"$HOME/.local/bin/sahara" <<'LAUNCHER'
#!/usr/bin/env bash
set -Eeuo pipefail

readonly PROJECT_DIR="${SAHARA_PROJECT_DIR:-$HOME/sahara_location}"
cd "$PROJECT_DIR"
exec codex --sandbox danger-full-access --ask-for-approval on-request "$@"
LAUNCHER
  chmod 0755 "$HOME/.local/bin/sahara"
}

verify_installation() {
  if [[ "$TEST_MODE" == "1" ]]; then
    return
  fi

  command -v codex >/dev/null 2>&1 || die "Codex is not available after installation"
  command -v python3 >/dev/null 2>&1 || die "Python is not available after installation"
  command -v gdalinfo >/dev/null 2>&1 || die "GDAL is not available after installation"

  python3 - <<'PYTHON'
import geopandas
import numpy
import pandas
import rasterio
print("Python geospatial imports verified")
PYTHON

  printf 'Codex version: '
  codex --version
  printf 'GDAL version: '
  gdalinfo --version
}

authenticate_codex() {
  if [[ "$TEST_MODE" == "1" ]]; then
    return
  fi

  if codex login status >/dev/null 2>&1; then
    log "Existing Codex login found"
    return
  fi

  log "Complete the one time ChatGPT device authentication shown below"
  codex login --device-auth
}

main() {
  install_packages
  create_project
  install_launcher
  verify_installation
  authenticate_codex
  log "Setup complete"
}

main "$@"
DEBIAN_SETUP
}

install_debian() {
  log "Preparing Termux"
  pkg update -y
  pkg install -y proot-distro

  local debian_root="$PREFIX/var/lib/proot-distro/installed-rootfs/$SAHARA_DEBIAN_ALIAS"
  if [[ ! -d "$debian_root" ]]; then
    log "Installing Debian ARM64"
    proot-distro install "$SAHARA_DEBIAN_ALIAS"
  else
    log "Existing Debian installation found"
  fi

  emit_debian_setup | proot-distro login "$SAHARA_DEBIAN_ALIAS" -- bash -s
}

install_termux_launcher() {
  local launcher="$PREFIX/bin/sahara"
  cat >"$launcher" <<'LAUNCHER'
#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
exec proot-distro login debian -- /root/.local/bin/sahara "$@"
LAUNCHER
  chmod 0755 "$launcher"
}

main() {
  if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    print_help
    return
  fi

  if [[ "${1:-}" == "--emit-debian-setup" ]]; then
    emit_debian_setup
    return
  fi

  validate_termux
  install_debian
  install_termux_launcher
  log "Setup complete. Type sahara whenever you reopen Termux."
  proot-distro login "$SAHARA_DEBIAN_ALIAS" -- /root/.local/bin/sahara
}

main "$@"
