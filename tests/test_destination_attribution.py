import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

import server
import software_organizer.ai_engines as ai_engines
import software_organizer.config as config
import software_organizer.file_ops as file_ops


class DestinationAttributionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.inbox = base / "in"
        self.library = base / "library"
        (self.library / "Video").mkdir(parents=True)
        self.inbox.mkdir()
        self.categories = {
            "mac": {
                "name": "Mac",
                "formats": [".dmg"],
                "target_dir": str(self.library),
                "cross_format_match": False,
            },
        }
        self.config = {
            "source_dir": str(self.inbox),
            "categories": self.categories,
        }

    def tearDown(self):
        self.temp.cleanup()

    def _analyze(self, source, relation=None, suggestions=None):
        with (
            patch.object(server, "load_config", return_value=self.config),
            patch.object(config, "get_categories", return_value=self.categories),
            patch.object(file_ops, "get_unconfigured_categories", return_value=[]),
            patch.object(file_ops, "find_target_matches", return_value=[]),
            patch.object(server, "scan_software", return_value=[source]),
            patch.object(server, "scan_target_software", return_value=[]),
            patch.object(ai_engines, "analyze_software_relation", return_value=relation or {"groups": []}),
            patch.object(ai_engines, "batch_analyze_path_suggestions", return_value=suggestions or {"suggestions": []}),
        ):
            result = server.analyze_software(server.AnalyzeRequest(engine="omlx", use_ai=True))
        return next(f for g in result["groups"] for f in g["files"] if f.get("location") == "source")

    def test_local_exact_match_reports_local_destination_without_model_call(self):
        source = {
            "filename": "Widget-2.0.dmg", "path": str(self.inbox / "Widget-2.0.dmg"),
            "name": "Widget", "category": "mac", "location": "source",
            "size": 10, "mtime": 1, "version": "2.0",
        }
        target = {
            "filename": "Widget-1.0.dmg", "path": str(self.library / "Widget-1.0.dmg"),
            "name": "Widget", "category": "mac", "location": "target",
            "size": 10, "mtime": 1, "version": "1.0",
        }
        match = dict(target, parent_dir_abs=str(self.library), match_reason="exact_name")
        with (
            patch.object(server, "load_config", return_value=self.config),
            patch.object(config, "get_categories", return_value=self.categories),
            patch.object(file_ops, "get_unconfigured_categories", return_value=[]),
            patch.object(file_ops, "find_target_matches", return_value=[match]),
            patch.object(server, "scan_software", return_value=[source]),
            patch.object(server, "scan_target_software", return_value=[target]),
            patch.object(ai_engines, "analyze_software_relation", side_effect=AssertionError("unexpected model call")),
            patch.object(ai_engines, "batch_analyze_path_suggestions", side_effect=AssertionError("unexpected model call")),
        ):
            result = server.analyze_software(server.AnalyzeRequest(engine="omlx", use_ai=True))
        matched = next(f for g in result["groups"] for f in g["files"] if f.get("location") == "source")
        self.assertEqual(matched["destination_source"], "local_match")
        self.assertEqual(matched["destination_reason"], "")
        self.assertEqual(matched["recommended_path"], str(self.library))

    def test_ai_relation_reason_is_sanitized_and_attached_to_source(self):
        source = {
            "filename": "Widget-2.0.dmg", "path": str(self.inbox / "Widget-2.0.dmg"),
            "name": "Widget", "category": "mac", "location": "source",
            "size": 10, "mtime": 1, "version": "2.0",
        }
        target = {
            "filename": "Widget-1.0.dmg", "path": str(self.library / "Widget-1.0.dmg"),
            "name": "Widget", "category": "mac", "location": "target",
            "parent_dir": "", "size": 10, "mtime": 1, "version": "1.0",
        }
        with (
            patch.object(server, "load_config", return_value=self.config),
            patch.object(config, "get_categories", return_value=self.categories),
            patch.object(file_ops, "get_unconfigured_categories", return_value=[]),
            patch.object(file_ops, "find_target_matches", return_value=[]),
            patch.object(server, "scan_software", return_value=[source]),
            patch.object(server, "scan_target_software", return_value=[target]),
            patch.object(ai_engines, "analyze_software_relation", return_value={
                "groups": [{
                    "software_name": "Widget", "source_files": ["Widget-2.0.dmg"],
                    "target_files": ["Widget-1.0.dmg"], "reason": "  同一产品\n不同安装包  ",
                }],
            }),
        ):
            result = server.analyze_software(server.AnalyzeRequest(engine="omlx", use_ai=True))
        matched = next(f for g in result["groups"] for f in g["files"] if f.get("location") == "source")
        self.assertEqual(matched["destination_source"], "ai_relation")
        self.assertEqual(matched["destination_reason"], "同一产品 不同安装包")
        self.assertEqual(matched["recommended_path"], str(self.library))

    def test_ai_path_reason_is_shown_for_unmatched_source(self):
        source = {
            "filename": "MysteryTool.dmg", "path": str(self.inbox / "MysteryTool.dmg"),
            "name": "MysteryTool", "category": "mac", "location": "source",
            "size": 10, "mtime": 1, "version": "1.0",
        }
        suggestion = {
            "filename": "MysteryTool.dmg", "source_path": source["path"],
            "suggested_path": str(self.library / "Video"),
            "reason": "  视频处理工具\n适合归档  ",
        }
        matched = self._analyze(source, suggestions={"suggestions": [suggestion]})
        self.assertEqual(matched["destination_source"], "ai_path")
        self.assertEqual(matched["destination_reason"], "视频处理工具 适合归档")
        self.assertEqual(matched["recommended_path"], str(self.library / "Video"))

    def test_partial_relation_result_falls_back_without_stale_ai_path(self):
        source1 = {
            "filename": "Widget-2.0.dmg", "path": str(self.inbox / "Widget-2.0.dmg"),
            "name": "Widget", "category": "mac", "location": "source",
            "size": 10, "mtime": 1, "version": "2.0",
        }
        source2 = dict(source1, filename="Widget-1.9.dmg", path=str(self.inbox / "Widget-1.9.dmg"),
                       version="1.9")
        target = {
            "filename": "Widget-1.0.dmg", "path": str(self.library / "Video" / "Widget-1.0.dmg"),
            "name": "Widget", "category": "mac", "location": "target",
            "parent_dir": "Video", "size": 10, "mtime": 1, "version": "1.0",
        }
        relation = {"groups": [
            {"software_name": "Widget", "source_files": ["Widget-2.0.dmg"],
             "target_files": ["Widget-1.0.dmg"], "reason": "同一产品"},
            {"software_name": "Widget", "source_files": ["Widget-1.9.dmg"],
             "target_files": ["Widget-1.0.dmg"], "reason": "同一产品"},
        ]}
        with (
            patch.object(server, "load_config", return_value=self.config),
            patch.object(config, "get_categories", return_value=self.categories),
            patch.object(file_ops, "get_unconfigured_categories", return_value=[]),
            patch.object(file_ops, "find_target_matches", return_value=[]),
            patch.object(server, "scan_software", return_value=[source1, source2]),
            patch.object(server, "scan_target_software", return_value=[target]),
            patch.object(ai_engines, "analyze_software_relation", return_value=relation),
            patch.object(server, "_target_parent_abs",
                         side_effect=[str(self.library / "Video"), RuntimeError("bad group")]),
            patch.object(ai_engines, "batch_analyze_path_suggestions", return_value={"suggestions": []}),
            patch.object(ai_engines, "suggest_best_directory", return_value=None),
            patch.object(ai_engines, "suggest_directory_by_category", return_value=None),
        ):
            result = server.analyze_software(server.AnalyzeRequest(engine="omlx", use_ai=True))
        sources = [f for g in result["groups"] for f in g["files"] if f.get("location") == "source"]
        self.assertEqual(len(sources), 2)
        for source in sources:
            self.assertEqual(source["destination_source"], "default")
            self.assertEqual(source["recommended_path"], str(self.library))
            self.assertNotEqual(source["recommended_path"], str(self.library / "Video"))

    def test_sensitive_or_host_specific_ai_reason_is_discarded(self):
        source = {
            "filename": "MysteryTool.dmg", "path": str(self.inbox / "MysteryTool.dmg"),
            "name": "MysteryTool", "category": "mac", "location": "source",
            "size": 10, "mtime": 1, "version": "1.0",
        }
        sensitive = "See /" + "Users/alice/Private and alice@example.com (sk-" + "a" * 24 + ")"
        suggestion = {
            "filename": "MysteryTool.dmg", "source_path": source["path"],
            "suggested_path": str(self.library / "Video"), "reason": sensitive,
        }
        output = StringIO()
        with redirect_stdout(output):
            matched = self._analyze(source, suggestions={"suggestions": [suggestion]})
        self.assertEqual(matched["destination_source"], "ai_path")
        self.assertEqual(matched["destination_reason"], "")
        self.assertNotIn("alice", output.getvalue())
        self.assertNotIn("alice", str(matched))
        self.assertEqual(ai_engines.sanitize_ai_reason("  视频处理工具  "), "视频处理工具")
        for value in ("/" + "Users/alice/a", r"C:\Users\alice\a.dmg", "alice@example.com",
                      "192." + "168.1.10", "Host 192.168." + "1.10.", "sk-" + "a" * 24,
                      "Bearer " + "a" * 24, "x" * 230 + " alice@example.com"):
            self.assertEqual(ai_engines.sanitize_ai_reason(value), "")

    def test_relation_conflict_for_same_source_is_downgraded(self):
        other = self.library / "Other"
        other.mkdir()
        source = {
            "filename": "Widget-2.0.dmg", "path": str(self.inbox / "Widget-2.0.dmg"),
            "name": "Widget", "category": "mac", "location": "source",
            "size": 10, "mtime": 1, "version": "2.0",
        }
        target1 = {
            "filename": "Widget-1.0.dmg", "path": str(self.library / "Video" / "Widget-1.0.dmg"),
            "name": "Widget", "category": "mac", "location": "target",
            "parent_dir": "Video", "size": 10, "mtime": 1, "version": "1.0",
        }
        target2 = dict(target1, filename="Widget-1.1.dmg", version="1.1",
                       path=str(other / "Widget-1.1.dmg"), parent_dir="Other")
        relation = {"groups": [
            {"software_name": "Widget", "source_files": ["Widget-2.0.dmg"],
             "target_files": ["Widget-1.0.dmg"], "reason": "视频目录"},
            {"software_name": "Widget", "source_files": ["Widget-2.0.dmg"],
             "target_files": ["Widget-1.1.dmg"], "reason": "其他目录"},
        ]}
        with (
            patch.object(server, "load_config", return_value=self.config),
            patch.object(config, "get_categories", return_value=self.categories),
            patch.object(file_ops, "get_unconfigured_categories", return_value=[]),
            patch.object(file_ops, "find_target_matches", return_value=[]),
            patch.object(server, "scan_software", return_value=[source]),
            patch.object(server, "scan_target_software", return_value=[target1, target2]),
            patch.object(ai_engines, "analyze_software_relation", return_value=relation),
            patch.object(ai_engines, "batch_analyze_path_suggestions", return_value={"suggestions": []}),
            patch.object(ai_engines, "suggest_best_directory", return_value=None),
            patch.object(ai_engines, "suggest_directory_by_category", return_value=None),
        ):
            result = server.analyze_software(server.AnalyzeRequest(engine="omlx", use_ai=True))
        groups = [g for g in result["groups"] if g.get("files")]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].get("match_source"), "default")
        matched = groups[0]["files"][0]
        self.assertEqual(matched["destination_source"], "default")
        self.assertEqual(matched["recommended_path"], str(self.library))
        self.assertNotIn(matched["recommended_path"], (str(self.library / "Video"), str(other)))


if __name__ == "__main__":
    unittest.main()
