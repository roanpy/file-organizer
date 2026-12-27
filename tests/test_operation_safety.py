import inspect
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

import server


class OperationSafetyTest(unittest.TestCase):
    def test_review_rejects_changed_source_destination_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox, library = Path(tmp) / "in", Path(tmp) / "out"
            inbox.mkdir()
            library.mkdir()
            source, target = inbox / "a.txt", library / "a.txt"
            source.write_text("new")
            cfg = {"source_dir": str(inbox), "categories": {"docs": {"target_dir": str(library)}}}
            review = server.PreviewRequest(files=[str(target)], sources=[str(source)])
            with patch.object(server, "load_config", return_value=cfg):
                for changed in (target, source, target):
                    stamps = server.preview_transfer(review)["stamps"]
                    changed.write_text("updated" + str(changed.stat().st_size if changed.exists() else ""))
                    request = server.TransferRequest(files=review.sources, destination=str(library),
                                                     overwrite=True, expected=stamps)
                    with self.assertRaises(HTTPException) as error:
                        server.transfer_software(request)
                    self.assertEqual(error.exception.status_code, 409)
                    if changed == target:
                        with self.assertRaises(HTTPException) as error:
                            server.delete_software_files(server.DeleteRequest(files=review.files, expected=stamps))
                        self.assertEqual(error.exception.status_code, 409)
                    self.assertTrue(source.exists() and target.exists())

    def test_trash_failure_never_falls_back_to_permanent_deletion(self):
        from software_organizer import transfer

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_text("keep")
            with patch.object(transfer.sys, "platform", "darwin"), patch.object(
                transfer, "_trash_macos", side_effect=OSError("unavailable")
            ):
                self.assertFalse(transfer.delete_software(str(path))["success"])
            self.assertEqual(path.read_text(), "keep")

    def test_locked_version_survives_overwrite_and_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox, library = Path(tmp) / "in", Path(tmp) / "out"
            inbox.mkdir()
            library.mkdir()
            source, target = inbox / "Sample.dmg", library / "Sample.dmg"
            source.write_text("new")
            target.write_text("old")
            cfg = {"source_dir": str(inbox), "categories": {"mac": {"target_dir": str(library)}}}
            request = server.DeleteRequest(files=[str(target)])
            transfer = server.TransferRequest(files=[str(source)], destination=str(library), overwrite=True)
            with (
                patch.object(server, "load_config", return_value=cfg),
                patch("software_organizer.persistence._keep_rules_cache", {str(target): True}),
                patch("software_organizer.persistence._retention_rules_cache", {}),
            ):
                self.assertEqual(server.preview_transfer(request)["protected"], [str(target)])
                for action, payload in [(server.transfer_software, transfer),
                                        (server.delete_software_files, request)]:
                    with self.assertRaises(HTTPException) as error:
                        action(payload)
                    self.assertEqual(error.exception.status_code, 409)
                self.assertEqual(target.read_text(), "old")
                self.assertEqual(source.read_text(), "new")

    def test_local_api_rejects_untrusted_host_headers(self):
        middleware = next(
            item for item in server.app.user_middleware if item.cls is TrustedHostMiddleware
        )
        self.assertEqual(middleware.kwargs["allowed_hosts"], ["127.0.0.1", "localhost"])

    def test_path_boundary_rejects_prefix_and_relative_paths(self):
        self.assertTrue(server._is_path_within("/tmp/root/file.dmg", "/tmp/root"))
        self.assertFalse(server._is_path_within("/tmp/root-old/file.dmg", "/tmp/root"))
        self.assertFalse(server._is_path_within("file.dmg", "/tmp/root"))

    def test_ai_directory_resolution_stays_in_managed_candidates(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            managed = os.path.join(tmpdir, "managed")
            candidate = os.path.join(managed, "Tools")
            outside = os.path.join(tmpdir, "outside")
            os.makedirs(candidate)
            os.makedirs(outside)

            self.assertEqual(
                server._resolve_suggested_directory(candidate, [candidate], managed),
                candidate,
            )
            self.assertIsNone(
                server._resolve_suggested_directory(outside, [candidate], managed)
            )

    def test_ai_relations_cannot_merge_separate_products(self):
        source = {
            "name": "4K Video Downloader+",
            "filename": "4K.Video.Downloader+.v26.1.5.dmg",
        }
        same_product = {
            "name": "4K.Video.Downloader+",
            "filename": "4K Video Downloader+ 25.0.dmg",
        }
        other_product = {
            "name": "4K YouTube to MP3",
            "filename": "4K.YouTube.to.MP3.v26.1.5.dmg",
        }

        self.assertTrue(server._same_product_candidate(source, same_product))
        self.assertFalse(server._same_product_candidate(source, other_product))
        self.assertFalse(
            server._same_product_candidate(
                {"name": "open-codesign", "filename": "open-codesign-0.2.1.dmg"},
                {"name": "open-design", "filename": "open-design-0.8.0.dmg"},
            )
        )

    def test_config_endpoint_rejects_invalid_category_ids(self):
        request = server.ConfigUpdate(
            categories={'bad" onclick="alert(1)': {"name": "Unsafe"}}
        )
        with patch.object(server, "load_config", return_value={"categories": {}}), patch.object(
            server, "save_config"
        ) as save_config:
            with self.assertRaises(HTTPException):
                import asyncio

                asyncio.run(server.update_config(request))

        save_config.assert_not_called()

    def test_transfer_rejects_file_outside_configured_source(self):
        config = {
            "source_dir": "/source",
            "categories": {"mac": {"target_dir": "/target"}},
        }
        request = server.TransferRequest(
            files=["/outside/App.dmg"], destination="/target", overwrite=False
        )

        with patch.object(server, "load_config", return_value=config), patch.object(
            server, "batch_move"
        ) as batch_move:
            with self.assertRaises(HTTPException):
                server.transfer_software(request)

        batch_move.assert_not_called()

    def test_delete_rejects_file_outside_configured_targets(self):
        config = {"categories": {"mac": {"target_dir": "/target"}}}
        request = server.DeleteRequest(files=["/outside/App.dmg"])

        with patch.object(server, "load_config", return_value=config), patch.object(
            server, "batch_delete"
        ) as batch_delete:
            with self.assertRaises(HTTPException):
                server.delete_software_files(request)

        batch_delete.assert_not_called()

    def test_delete_allows_file_inside_configured_target(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            file_path = os.path.join(tmpdir, "App.dmg")
            config = {"categories": {"mac": {"target_dir": tmpdir}}}
            request = server.DeleteRequest(files=[file_path])
            result = {"success": [], "failed": []}

            with patch.object(server, "load_config", return_value=config), patch.object(
                server, "batch_delete", return_value=result
            ) as batch_delete:
                self.assertEqual(server.delete_software_files(request), result)

            batch_delete.assert_called_once_with([file_path])

    def test_blocking_file_routes_use_fastapi_threadpool_dispatch(self):
        endpoints = (
            server.browse_directory,
            server.get_software_list,
            server.get_all_target_software,
            server.analyze_software,
            server.analyze_duplicates,
            server.transfer_software,
            server.delete_software_files,
        )

        self.assertTrue(all(not inspect.iscoroutinefunction(endpoint) for endpoint in endpoints))


if __name__ == "__main__":
    unittest.main()
