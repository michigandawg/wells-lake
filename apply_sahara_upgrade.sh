#!/usr/bin/env bash
set -Eeuo pipefail

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly TEMPLATE_DIR="$SCRIPT_DIR/project_template"
readonly PROJECT_DIR="${SAHARA_PROJECT_DIR:-$HOME/sahara_location}"
readonly TEST_MODE="${SAHARA_UPGRADE_TEST_MODE:-0}"
readonly START_MARKER="BEGIN SAHARA METHODOLOGY UPGRADE"
readonly END_MARKER="END SAHARA METHODOLOGY UPGRADE"

die() {
  printf 'Sahara upgrade stopped: %s\n' "$1" >&2
  exit 1
}

copy_managed_template() {
  [[ -d "$TEMPLATE_DIR" ]] || die "Project template is missing"
  mkdir -p "$PROJECT_DIR"

  while IFS= read -r -d '' source; do
    local relative destination
    relative="${source#"$TEMPLATE_DIR"/}"
    [[ "$relative" == ".gitignore.additions" ]] && continue
    destination="$PROJECT_DIR/$relative"
    mkdir -p "$(dirname "$destination")"
    cp "$source" "$destination"
  done < <(find "$TEMPLATE_DIR" -type f -print0)
}

update_agents_instructions() {
  local agents="$PROJECT_DIR/AGENTS.md"
  local backup="$PROJECT_DIR/AGENTS.md.pre_methodology_upgrade"
  local filtered

  if [[ ! -f "$agents" ]]; then
    printf '# Sahara Location Project Instructions\n' >"$agents"
  fi
  [[ -f "$backup" ]] || cp "$agents" "$backup"

  filtered="$(mktemp)"
  awk -v start="$START_MARKER" -v end="$END_MARKER" '
    $0 == start {inside = 1; next}
    $0 == end {inside = 0; next}
    !inside {print}
  ' "$agents" >"$filtered"

  {
    cat "$filtered"
    printf '\n%s\n' "$START_MARKER"
    printf '%s\n' \
      'The only universal geographic eligibility rule is a geodesic distance of at least 160.934 kilometres from the modern shoreline.' \
      'Confluences, palaeolakes, springs, oases, and escarpment corridors are evidence classes, not mandatory gates.' \
      'Keep environmental and anthropogenic scores separate and record contradictions, matched controls, chronology, provenance, and uncertainty.'
    printf '%s\n' "$END_MARKER"
  } >"$agents"
  rm -f "$filtered"
}

update_gitignore() {
  local gitignore="$PROJECT_DIR/.gitignore"
  local additions="$TEMPLATE_DIR/.gitignore.additions"
  touch "$gitignore"

  while IFS= read -r entry; do
    [[ -n "$entry" ]] || continue
    grep -Fxq "$entry" "$gitignore" || printf '%s\n' "$entry" >>"$gitignore"
  done <"$additions"
}

install_environment() {
  [[ "$TEST_MODE" == "1" ]] && return
  command -v python3 >/dev/null 2>&1 || die "Python 3 is required"

  if [[ ! -d "$PROJECT_DIR/.venv" ]]; then
    python3 -m venv "$PROJECT_DIR/.venv"
  fi
  "$PROJECT_DIR/.venv/bin/python" -m pip install --upgrade pip
  "$PROJECT_DIR/.venv/bin/python" -m pip install -e "$PROJECT_DIR[test]"
  "$PROJECT_DIR/.venv/bin/python" -m pytest -q "$PROJECT_DIR/tests"
}

main() {
  copy_managed_template
  update_agents_instructions
  update_gitignore
  install_environment
  printf 'Sahara methodology upgrade applied to %s\n' "$PROJECT_DIR"
}

main "$@"
