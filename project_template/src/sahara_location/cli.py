"""Command line interface for secure catalogue and candidate operations."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from .earthdata import (
    DownloadRequest,
    authentication_result_dict,
    authorize_download,
    load_earthdata_token,
    search_nisar_gcov,
    validate_asf_token,
    write_manifest,
)
from .models import Candidate, Evidence
from .scoring import DEFAULT_WEIGHTS, rank_candidates

DEFAULT_TOKEN_PATH = Path.home() / ".config" / "sahara_location" / "earthdata_token"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sahara-location")
    parser.add_argument(
        "--token-file",
        type=Path,
        default=DEFAULT_TOKEN_PATH,
        help="Protected Earthdata token file with permission mode 0600",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(
        "validate-earthdata",
        help="Validate ASF and NISAR access without printing the token",
    )

    search = subparsers.add_parser(
        "search-nisar",
        help="Search NISAR GCOV metadata without downloading rasters",
    )
    search.add_argument("--aoi-wkt", required=True)
    search.add_argument("--max-results", type=int, default=100)
    search.add_argument("--manifest", type=Path, required=True)

    evaluate = subparsers.add_parser(
        "evaluate-candidates",
        help="Evaluate candidate JSON with separate evidence funnels",
    )
    evaluate.add_argument("--input", type=Path, required=True)
    evaluate.add_argument("--output", type=Path, required=True)

    download = subparsers.add_parser(
        "check-download",
        help="Check a planned raster download against safety policy",
    )
    download.add_argument("--aoi-wkt", required=True)
    download.add_argument("--estimated-bytes", type=int, required=True)
    download.add_argument("--byte-limit", type=int, required=True)
    download.add_argument("--manifest", type=Path, required=True)
    return parser


def _candidate_from_dict(value: dict[str, Any]) -> Candidate:
    evidence = tuple(Evidence(**record) for record in value.get("evidence", []))
    return Candidate(
        candidate_id=value["candidate_id"],
        hypothesis=value["hypothesis"],
        shoreline_distance_km=float(value["shoreline_distance_km"]),
        shoreline_uncertainty_km=float(value.get("shoreline_uncertainty_km", 0.0)),
        evidence=evidence,
        has_matched_control=bool(value.get("has_matched_control", False)),
        falsification_test=value.get("falsification_test"),
    )


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "validate-earthdata":
        token = load_earthdata_token(args.token_file)
        result = validate_asf_token(token)
        print(json.dumps(authentication_result_dict(result), sort_keys=True))
        return 0 if result.authenticated else 1

    if args.command == "search-nisar":
        records = search_nisar_gcov(args.aoi_wkt, args.max_results)
        manifest = write_manifest(records, args.manifest)
        print(json.dumps({"manifest": str(args.manifest), "records": manifest["record_count"]}))
        return 0

    if args.command == "evaluate-candidates":
        raw = json.loads(args.input.read_text(encoding="utf-8"))
        candidates = tuple(_candidate_from_dict(value) for value in raw)
        scores = [asdict(score) for score in rank_candidates(candidates, DEFAULT_WEIGHTS)]
        _write_json(args.output, scores)
        return 0

    request = DownloadRequest(
        aoi_wkt=args.aoi_wkt,
        estimated_bytes=args.estimated_bytes,
        byte_limit=args.byte_limit,
        manifest_path=args.manifest,
    )
    result = authorize_download(request)
    print(json.dumps(asdict(result), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
