import inspect
import asyncio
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
    def test_failed_global_policy_update_does_not_change_active_rules(self):
        rules = {"global_keep_latest": 2, "protected_keywords": ["archive"]}
        with (
            patch("software_organizer.persistence._retention_rules_cache", rules),
            patch("software_organizer.persistence.save_retention_rules", return_value=False),
        ):
            for keywords in ("invalid", []):
                with self.assertRaises(HTTPException):
                    asyncio.run(server.update_retention_rules_endpoint(
                        {"global_keep_latest": 0, "protected_keywords": keywords}))
                self.assertEqual(rules, {"global_keep_latest": 2, "protected_keywords": ["archive"]})

    def test_changed_source_cannot_replace_reviewed_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox, library = Path(tmp) / "in", Path(tmp) / "out"
            inbox.mkdir()
            library.mkdir()
            source, target = inbox / "demo.txt", library / "demo.txt"
            source.write_text("reviewed")
            target.write_text("original")
            cfg = {"source_dir": str(inbox), "categories": {"docs": {"target_dir": str(library)}}}
            preview = server.PreviewRequest(files=[str(target)], sources=[str(source)])
            with (
                patch.object(server, "load_config", return_value=cfg),
                patch("software_organizer.persistence._keep_rules_cache", {}),
                patch("software_organizer.persistence._retention_rules_cache", {}),
            ):
                result = server.preview_transfer(preview)
                source.write_text("changed after review")
                move = server.TransferRequest(files=[str(source)], destination=str(library),
                                              overwrite=True, expected=result["revisions"],
                                              expected_sources=result["source_revisions"])
                with self.assertRaises(HTTPException) as error:
                    server.transfer_software(move)
                self.assertEqual(error.exception.status_code, 409)
                self.assertEqual(target.read_text(), "original")
                self.assertEqual(source.read_text(), "changed after review")
                preview.sources = [str(target)]
                with self.assertRaises(HTTPException) as error:
                    server.preview_transfer(preview)
                self.assertEqual(error.exception.status_code, 400)

    def test_changed_sync_target_stops_overwrite_and_entire_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox, library = Path(tmp) / "in", Path(tmp) / "library"
            inbox.mkdir()
            library.mkdir()
            source, target, other = inbox / "a", library / "a", library / "b"
            source.write_text("incoming")
            target.write_text("old")
            other.write_text("keep")
            cfg = {"source_dir": str(inbox), "categories": {"docs": {"target_dir": str(library)}}}
            cleanup = server.DeleteRequest(files=[str(other), str(target)])
            with (
                patch.object(server, "load_config", return_value=cfg),
                patch.object(server, "get_db"),
                patch("software_organizer.transfer.save_history_item"),
                patch("software_organizer.persistence._keep_rules_cache", {}),
                patch("software_organizer.persistence._retention_rules_cache", {}),
            ):
                cleanup.expected = server.preview_transfer(cleanup)["revisions"]
                move = server.TransferRequest(files=[str(source)], destination=str(library),
                                              overwrite=True, expected=cleanup.expected)
                replacement = library / "sync"
                replacement.write_text("new")
                replacement.replace(target)
                for action, payload in [(server.transfer_software, move),
                                        (server.delete_software_files, cleanup)]:
                    with self.assertRaises(HTTPException) as error:
                        action(payload)
                    self.assertEqual(error.exception.status_code, 409)
                self.assertEqual(target.read_text(), "new")
                self.assertEqual(source.read_text(), "incoming")
                self.assertEqual(other.read_text(), "keep")
                move.expected = server.preview_transfer(cleanup)["revisions"]
                self.assertFalse(server.transfer_software(move)["failed"])
                self.assertEqual(target.read_text(), "incoming")
                cleanup.expected = server.preview_transfer(cleanup)["revisions"]
                target.unlink()
                with self.assertRaises(HTTPException):
                    server.delete_software_files(cleanup)
                self.assertEqual(other.read_text(), "keep")

    def test_transfer_preview_move_and_cleanup_with_linked_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox = Path(tmp) / "in"
            library = Path(tmp) / "library"
            inbox.mkdir()
            library.symlink_to(Path(tmp) / "sync", target_is_directory=True)
            (Path(tmp) / "sync").mkdir()
            source = inbox / "文件 1.txt"
            source.write_text("new")
            target = library / "nested" / source.name
            cfg = {"source_dir": str(inbox), "categories": {"docs": {"target_dir": str(library)}}}
            request = server.DeleteRequest(files=[str(target)])
            move = server.TransferRequest(files=[str(source)], destination=str(target.parent))
            with (
                patch.object(server, "load_config", return_value=cfg),
                patch.object(server, "get_db"),
                patch("software_organizer.transfer.save_history_item"),
                patch("software_organizer.persistence._keep_rules_cache", {}),
                patch("software_organizer.persistence._retention_rules_cache", {}),
            ):
                self.assertEqual(server.preview_transfer(request)["existing"], [])
                self.assertFalse(server.transfer_software(move)["failed"])
                self.assertEqual(server.preview_transfer(request)["existing"], request.files)
                source.write_text("replacement")
                self.assertEqual(server.transfer_software(move)["failed"][0]["code"], "target_exists")
                self.assertEqual(target.read_text(), "new")
                move.overwrite = True
                self.assertFalse(server.transfer_software(move)["failed"])
                self.assertEqual(target.read_text(), "replacement")
                self.assertFalse(server.delete_software_files(request)["failed"])
                self.assertFalse(target.exists())

    def test_managed_paths_reject_traversal_links_and_sibling_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "library"
            root.mkdir()
            outside = Path(tmp) / "library-old"
            outside.mkdir()
            private = outside / "item"
            private.write_text("unchanged")
            (root / "alias").symlink_to(outside, target_is_directory=True)
            (root / "item").symlink_to(private)
            cfg = {"source_dir": str(outside), "categories": {"docs": {"target_dir": str(root)}}}
            with patch.object(server, "load_config", return_value=cfg):
                for path in [private, root / "alias/item", root / "item", root / "../library/item", root]:
                    for action in [server.delete_software_files, server.preview_transfer]:
                        with self.assertRaises(HTTPException):
                            action(server.DeleteRequest(files=[str(path)]))
                with self.assertRaises(HTTPException):
                    server.transfer_software(server.TransferRequest(
                        files=[str(private)], destination=str(root), overwrite=True
                    ))
            self.assertEqual(private.read_text(), "unchanged")

    def test_picker_follows_only_configured_route_through_sync_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            storage = Path(tmp) / "storage"
            (storage / "library" / "nested").mkdir(parents=True)
            (storage / "private").mkdir()
            alias = home / "Drive"
            alias.symlink_to(storage, target_is_directory=True)
            (home / "other").symlink_to(storage, target_is_directory=True)
            roots = [str(home), str(alias / "library")]
            with patch.object(server, "_browse_roots", return_value=roots):
                def names(path):
                    response = server.browse_directory(server.BrowseRequest(path=str(path)))
                    return [entry["name"] for entry in response["items"]]
                self.assertEqual(names(home), ["Drive"])
                self.assertEqual(names(alias), ["library"])
                self.assertEqual(names(alias / "library"), ["nested"])
                with self.assertRaises(HTTPException):
                    names(alias / "private")
                with self.assertRaises(HTTPException):
                    names(home / "other")

    def test_browser_limits_ancestor_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            allowed = base / "allowed"
            (allowed / "nested").mkdir(parents=True)
            (base / "other").mkdir()
            with patch.object(server, "_browse_roots", return_value=[str(allowed)]):
                def browse(path):
                    return server.browse_directory(server.BrowseRequest(path=str(path)))["items"]
                self.assertEqual([i["name"] for i in browse(base)], ["allowed"])
                self.assertEqual([i["name"] for i in browse(allowed)], ["nested"])
                with self.assertRaises(HTTPException):
                    browse(base / "other")

    def test_provider_exception_never_returned(self):
        from software_organizer import ai_engines
        with patch.object(ai_engines, "_call_ai_engine", side_effect=RuntimeError("private detail")):
            result = ai_engines.suggest_destination("gemini", {}, "sample", "mac", [])
        self.assertNotIn("private detail", str(result))
        self.assertEqual(result["suggested_paths"], [])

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
