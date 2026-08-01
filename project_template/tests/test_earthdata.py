import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sahara_location.cli import build_parser
from sahara_location.earthdata import (
    DownloadPolicyError,
    DownloadRequest,
    authorize_download,
    load_earthdata_token,
    search_nisar_gcov,
    validate_asf_token,
    write_manifest,
)


class EarthdataSecurityTests(unittest.TestCase):
    def test_project_uses_verified_catalogue_dependency_versions(self):
        pyproject = (Path(__file__).parents[1] / "pyproject.toml").read_text(
            encoding="utf-8"
        )

        self.assertIn('"asf_search>=12.2,<13"', pyproject)
        self.assertIn('"earthaccess>=0.18,<0.19"', pyproject)

    def test_token_file_must_not_be_group_or_world_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            token_file = Path(directory) / "token"
            token_file.write_text("secret-value", encoding="utf-8")
            token_file.chmod(0o644)

            with self.assertRaises(PermissionError):
                load_earthdata_token(token_file)

    def test_empty_token_is_rejected_without_revealing_content(self):
        with tempfile.TemporaryDirectory() as directory:
            token_file = Path(directory) / "token"
            token_file.write_text("\n", encoding="utf-8")
            token_file.chmod(0o600)

            with self.assertRaisesRegex(ValueError, "empty"):
                load_earthdata_token(token_file)

    def test_validation_result_never_contains_token(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            result = validate_asf_token("secret-value", validator=lambda _: True)

        self.assertTrue(result.authenticated)
        self.assertNotIn("secret-value", repr(result))
        self.assertNotIn("secret-value", output.getvalue())

    def test_cli_has_token_file_but_no_token_value_option(self):
        help_text = build_parser().format_help()

        self.assertIn("--token-file", help_text)
        self.assertNotIn("--token ", help_text)
        self.assertIn("validate-earthdata", help_text)
        self.assertIn("search-nisar", help_text)
        self.assertIn("evaluate-candidates", help_text)
        self.assertIn("check-download", help_text)

    def test_cli_module_execution_prints_help(self):
        environment = os.environ.copy()
        source_path = Path(__file__).parents[1] / "src"
        environment["PYTHONPATH"] = os.pathsep.join(
            value
            for value in (str(source_path), environment.get("PYTHONPATH"))
            if value
        )
        result = subprocess.run(
            [sys.executable, "-m", "sahara_location.cli", "--help"],
            capture_output=True,
            check=False,
            env=environment,
            text=True,
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("search-nisar", result.stdout)


class NisarCatalogueTests(unittest.TestCase):
    def test_search_is_metadata_only_and_uses_gcov(self):
        captured = {}

        def fake_searcher(**kwargs):
            captured.update(kwargs)
            return [
                {
                    "granule_id": "NISAR_TEST_GCOV",
                    "file_name": "NISAR_TEST_GCOV.h5",
                    "size_bytes": 1234,
                    "url": "https://example.invalid/NISAR_TEST_GCOV.h5",
                    "collection": "NISAR_L2_GCOV_PROVISIONAL_V1",
                }
            ]

        results = search_nisar_gcov(
            "POLYGON((0 0,1 0,1 1,0 1,0 0))",
            max_results=7,
            searcher=fake_searcher,
        )

        self.assertEqual(captured["dataset"], "NISAR")
        self.assertEqual(captured["processingLevel"], "GCOV")
        self.assertEqual(captured["maxResults"], 7)
        self.assertEqual(results[0]["granule_id"], "NISAR_TEST_GCOV")
        self.assertEqual(results[0]["collection"], "NISAR_L2_GCOV_PROVISIONAL_V1")

    def test_search_excludes_beta_gcov_results(self):
        def fake_searcher(**_kwargs):
            return [
                {
                    "granuleName": "provisional",
                    "downloadUrl": "https://example.invalid/NISAR_L2_GCOV_PROVISIONAL_V1/file.h5",
                },
                {
                    "granuleName": "beta",
                    "downloadUrl": "https://example.invalid/NISAR_L2_GCOV_BETA_V1/file.h5",
                },
            ]

        results = search_nisar_gcov(
            "POLYGON((0 0,1 0,1 1,0 1,0 0))",
            searcher=fake_searcher,
        )

        self.assertEqual([result["granule_id"] for result in results], ["provisional"])

    def test_current_asf_nisar_size_mapping_uses_main_hdf5_size(self):
        file_name = "NISAR_L2_PR_GCOV_TEST.h5"

        def fake_searcher(**_kwargs):
            return [
                {
                    "fileName": file_name,
                    "url": (
                        "https://example.invalid/"
                        "NISAR_L2_GCOV_PROVISIONAL_V1/"
                        f"{file_name}"
                    ),
                    "bytes": {
                        file_name: {"bytes": 1_895_825_408, "format": "HDF5"},
                        "browse.png": {"bytes": 3_950_690, "format": "PNG"},
                    },
                }
            ]

        results = search_nisar_gcov(
            "POLYGON((0 0,1 0,1 1,0 1,0 0))",
            searcher=fake_searcher,
        )

        self.assertEqual(results[0]["granule_id"], file_name)
        self.assertEqual(results[0]["size_bytes"], 1_895_825_408)

    def test_manifest_records_total_estimated_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "manifest.json"
            records = [
                {"granule_id": "one", "size_bytes": 100},
                {"granule_id": "two", "size_bytes": 250},
            ]

            manifest = write_manifest(records, manifest_path)
            stored = json.loads(manifest_path.read_text(encoding="utf-8"))

        self.assertEqual(manifest["estimated_total_bytes"], 350)
        self.assertEqual(stored["record_count"], 2)
        self.assertEqual(stored["unknown_size_count"], 0)

    def test_manifest_records_unknown_file_sizes(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "manifest.json"

            manifest = write_manifest(
                [{"granule_id": "unknown", "size_bytes": None}],
                manifest_path,
            )

        self.assertEqual(manifest["unknown_size_count"], 1)


class DownloadPolicyTests(unittest.TestCase):
    def bounded_request(self, manifest_path: Path) -> DownloadRequest:
        return DownloadRequest(
            aoi_wkt="POLYGON((0 0,1 0,1 1,0 1,0 0))",
            estimated_bytes=100,
            byte_limit=200,
            manifest_path=manifest_path,
        )

    def test_unbounded_download_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                '{"estimated_total_bytes": 1, "unknown_size_count": 0}',
                encoding="utf-8",
            )
            request = DownloadRequest(
                aoi_wkt=None,
                estimated_bytes=1,
                byte_limit=10,
                manifest_path=manifest,
            )

            with self.assertRaises(DownloadPolicyError):
                authorize_download(request)

    def test_manifest_must_exist_before_download(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.bounded_request(Path(directory) / "missing.json")

            with self.assertRaises(DownloadPolicyError):
                authorize_download(request)

    def test_estimated_size_cannot_exceed_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                '{"estimated_total_bytes": 201, "unknown_size_count": 0}',
                encoding="utf-8",
            )
            request = DownloadRequest(
                aoi_wkt="POLYGON((0 0,1 0,1 1,0 1,0 0))",
                estimated_bytes=201,
                byte_limit=200,
                manifest_path=manifest,
            )

            with self.assertRaisesRegex(DownloadPolicyError, "byte limit"):
                authorize_download(request)

    def test_bounded_manifested_download_is_authorized(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                '{"estimated_total_bytes": 100, "unknown_size_count": 0}',
                encoding="utf-8",
            )

            result = authorize_download(self.bounded_request(manifest))

        self.assertTrue(result.allowed)

    def test_request_size_must_match_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                '{"estimated_total_bytes": 101, "unknown_size_count": 0}',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(DownloadPolicyError, "does not match"):
                authorize_download(self.bounded_request(manifest))

    def test_manifest_with_unknown_sizes_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "manifest.json"
            manifest.write_text(
                '{"estimated_total_bytes": 100, "unknown_size_count": 1}\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(DownloadPolicyError, "unknown file sizes"):
                authorize_download(self.bounded_request(manifest))


if __name__ == "__main__":
    unittest.main()
