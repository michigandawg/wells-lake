"""Secure NASA Earthdata and ASF catalogue access helpers."""

from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import stat
from typing import Any

NISAR_S3_CREDENTIALS_ENDPOINT = (
    "https://nisar.asf.earthdatacloud.nasa.gov/s3credentials"
)
NISAR_GCOV_PROVISIONAL_COLLECTION = "NISAR_L2_GCOV_PROVISIONAL_V1"
_GCOV_COLLECTION_PATTERN = re.compile(r"NISAR_L2_GCOV_(?:PROVISIONAL|BETA)_V1")


@dataclass(frozen=True, slots=True)
class AuthenticationResult:
    service: str
    authenticated: bool
    status: str


@dataclass(frozen=True, slots=True)
class DownloadRequest:
    aoi_wkt: str | None
    estimated_bytes: int | None
    byte_limit: int | None
    manifest_path: Path


@dataclass(frozen=True, slots=True)
class DownloadAuthorization:
    allowed: bool
    estimated_bytes: int
    byte_limit: int


class DownloadPolicyError(ValueError):
    """Raised when a raster request violates project download policy."""


def load_earthdata_token(path: str | Path) -> str:
    """Read a nonempty token from a file accessible only to its owner."""

    token_path = Path(path).expanduser()
    mode = stat.S_IMODE(token_path.stat().st_mode)
    if mode & 0o077:
        raise PermissionError(
            f"Earthdata token file must use permission mode 0600: {token_path}"
        )
    token = token_path.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError(f"Earthdata token file is empty: {token_path}")
    return token


def _production_asf_validator(token: str) -> bool:
    import asf_search as asf

    session = asf.ASFSession().auth_with_token(token)
    response = session.get(
        NISAR_S3_CREDENTIALS_ENDPOINT,
        allow_redirects=True,
        timeout=30,
    )
    return response.status_code == 200


def validate_asf_token(
    token: str,
    validator: Callable[[str], bool] | None = None,
) -> AuthenticationResult:
    """Validate a token without returning, printing, or logging its value."""

    check = validator or _production_asf_validator
    try:
        authenticated = bool(check(token))
    except Exception:
        authenticated = False
    return AuthenticationResult(
        service="ASF NISAR Data Access",
        authenticated=authenticated,
        status="accepted" if authenticated else "rejected_or_unavailable",
    )


def _extract_file_size_bytes(record: dict[str, Any], file_name: str | None) -> int | None:
    size_value = record.get("size_bytes") or record.get("bytes")
    if isinstance(size_value, dict):
        file_metadata = size_value.get(file_name) if file_name else None
        if isinstance(file_metadata, dict):
            size_value = file_metadata.get("bytes")
        else:
            size_value = None
    if size_value is None and record.get("sizeMB") is not None:
        size_value = float(record["sizeMB"]) * 1_000_000
    return int(size_value) if size_value is not None else None


def _normalise_asf_result(result: Any) -> dict[str, Any]:
    if isinstance(result, dict):
        record = dict(result)
    else:
        properties = getattr(result, "properties", None)
        record = dict(properties) if isinstance(properties, dict) else {}

    granule_id = (
        record.get("granule_id")
        or record.get("granuleName")
        or record.get("sceneName")
        or record.get("fileID")
        or record.get("fileName")
        or "unknown"
    )
    file_name = record.get("file_name") or record.get("fileName")
    size_bytes = _extract_file_size_bytes(record, file_name)

    url = record.get("url") or record.get("download_url") or record.get("downloadUrl")
    if url is None and hasattr(result, "get_urls"):
        urls = result.get_urls()
        url = urls[0] if urls else None

    collection = record.get("collection") or record.get("collectionName")
    collection_strings = [url]
    browse = record.get("browse")
    if isinstance(browse, list):
        collection_strings.extend(browse)
    if not collection:
        for value in collection_strings:
            if isinstance(value, str):
                match = _GCOV_COLLECTION_PATTERN.search(value)
                if match:
                    collection = match.group(0)
                    break

    return {
        "granule_id": str(granule_id),
        "file_name": file_name,
        "size_bytes": size_bytes,
        "url": url,
        "start_time": record.get("startTime"),
        "stop_time": record.get("stopTime"),
        "flight_direction": record.get("flightDirection"),
        "polarization": record.get("polarization"),
        "processing_level": record.get("processingLevel") or "GCOV",
        "collection": collection,
    }


def search_nisar_gcov(
    aoi_wkt: str,
    max_results: int = 100,
    searcher: Callable[..., Iterable[Any]] | None = None,
) -> list[dict[str, Any]]:
    """Search NISAR GCOV metadata without downloading science products."""

    if not aoi_wkt or not aoi_wkt.strip():
        raise ValueError("A bounded area of interest WKT is required")
    if max_results < 1:
        raise ValueError("max_results must be positive")

    if searcher is None:
        import asf_search as asf

        searcher = asf.search
    results = searcher(
        dataset="NISAR",
        processingLevel="GCOV",
        intersectsWith=aoi_wkt,
        maxResults=max_results,
    )
    normalised = [_normalise_asf_result(result) for result in results]
    return [
        record
        for record in normalised
        if record.get("collection") == NISAR_GCOV_PROVISIONAL_COLLECTION
    ]


def write_manifest(
    records: Iterable[dict[str, Any]],
    path: str | Path,
) -> dict[str, Any]:
    """Write a deterministic metadata and size manifest before downloads."""

    record_list = list(records)
    estimated_total = sum(
        int(record["size_bytes"])
        for record in record_list
        if record.get("size_bytes") is not None
    )
    manifest = {
        "dataset": "NISAR",
        "processing_level": "GCOV",
        "record_count": len(record_list),
        "estimated_total_bytes": estimated_total,
        "unknown_size_count": sum(
            1 for record in record_list if record.get("size_bytes") is None
        ),
        "records": record_list,
    }
    manifest_path = Path(path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = manifest_path.with_suffix(manifest_path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(manifest_path)
    return manifest


def authorize_download(request: DownloadRequest) -> DownloadAuthorization:
    """Approve only bounded, manifested downloads that fit the byte limit."""

    if not request.aoi_wkt or not request.aoi_wkt.strip():
        raise DownloadPolicyError("A bounded area of interest is required")
    if request.estimated_bytes is None or request.estimated_bytes < 0:
        raise DownloadPolicyError("A nonnegative size estimate is required")
    if request.byte_limit is None or request.byte_limit <= 0:
        raise DownloadPolicyError("A positive byte limit is required")
    if not request.manifest_path.is_file():
        raise DownloadPolicyError("A metadata manifest must exist before download")
    try:
        manifest = json.loads(request.manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise DownloadPolicyError("The metadata manifest is unreadable or invalid") from error
    if "unknown_size_count" not in manifest or "estimated_total_bytes" not in manifest:
        raise DownloadPolicyError("The metadata manifest is missing required size fields")
    if int(manifest["unknown_size_count"]) > 0:
        raise DownloadPolicyError("The metadata manifest contains unknown file sizes")
    if int(manifest["estimated_total_bytes"]) != request.estimated_bytes:
        raise DownloadPolicyError("Requested size does not match the metadata manifest")
    if request.estimated_bytes > request.byte_limit:
        raise DownloadPolicyError("Estimated download exceeds the configured byte limit")
    return DownloadAuthorization(
        allowed=True,
        estimated_bytes=request.estimated_bytes,
        byte_limit=request.byte_limit,
    )


def authentication_result_dict(result: AuthenticationResult) -> dict[str, Any]:
    """Return the public, secret free authentication fields."""

    return asdict(result)
