#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPGRADE="$ROOT_DIR/apply_sahara_upgrade.sh"
TEST_ROOT="$(mktemp -d)"
trap 'rm -rf "$TEST_ROOT"' EXIT

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  exit 1
}

assert_file() {
  [[ -f "$1" ]] || fail "Expected file $1"
}

assert_contains() {
  local expected="$1"
  local file="$2"
  grep -F -- "$expected" "$file" >/dev/null || fail "Expected $file to contain: $expected"
}

assert_contains "Apply the methodology upgrade" "$ROOT_DIR/README.md"
assert_contains "apply_sahara_upgrade.sh" "$ROOT_DIR/README.md"

project="$TEST_ROOT/sahara_location"
mkdir -p "$project/docs/research" "$project/data/raw"
printf 'Phase 1 irreplaceable artifact\n' >"$project/docs/research/phase_1_report.md"
printf '# Existing project instructions\n\nPreserve this instruction.\n' >"$project/AGENTS.md"
cp "$project/AGENTS.md" "$TEST_ROOT/original_agents.md"

before="$(sha256sum "$project/docs/research/phase_1_report.md")"
SAHARA_PROJECT_DIR="$project" SAHARA_UPGRADE_TEST_MODE=1 bash "$UPGRADE"
after="$(sha256sum "$project/docs/research/phase_1_report.md")"

[[ "$before" == "$after" ]] || fail "Phase 1 report changed"
assert_file "$project/AGENTS.md.pre_methodology_upgrade"
cmp "$project/AGENTS.md.pre_methodology_upgrade" "$TEST_ROOT/original_agents.md" \
  || fail "AGENTS backup differs from the original"
assert_contains "BEGIN SAHARA METHODOLOGY UPGRADE" "$project/AGENTS.md"
assert_contains "at least 160.934 kilometres" "$project/AGENTS.md"
assert_contains "evidence classes, not mandatory gates" "$project/AGENTS.md"
assert_file "$project/config/methodology.yml"
assert_file "$project/config/data_sources.yml"
assert_file "$project/src/sahara_location/eligibility.py"
assert_contains ".config/sahara_location/earthdata_token" "$project/.gitignore"
authorization="$project/docs/research/earthdata_authorization.md"
scope="$project/docs/research/phase_2_revised_scope.md"
assert_file "$authorization"
assert_file "$scope"
assert_contains "Alaska Satellite Facility NISAR Data Access" "$authorization"
assert_contains "ASF Datapool products" "$authorization"
assert_contains "asf_harmony" "$authorization"
assert_contains "ASF HyP3 Monitor" "$authorization"
assert_contains "Do not authorize" "$authorization"
assert_contains "Earth Engine authorization is separate" "$authorization"
assert_contains "160.934 kilometres" "$scope"
assert_contains "four hypothesis classes" "$scope"
assert_contains "three ranked candidates" "$scope"

SAHARA_PROJECT_DIR="$project" SAHARA_UPGRADE_TEST_MODE=1 bash "$UPGRADE"
[[ "$(grep -c 'BEGIN SAHARA METHODOLOGY UPGRADE' "$project/AGENTS.md")" -eq 1 ]] \
  || fail "Managed instruction block was duplicated"
[[ "$(sha256sum "$project/docs/research/phase_1_report.md")" == "$before" ]] \
  || fail "Phase 1 report changed on rerun"

printf 'All Sahara upgrade shell tests passed\n'
