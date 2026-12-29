import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

import software_organizer.ai_engines as ai_engines


class AIHttpEnginesTest(unittest.TestCase):
    def setUp(self):
        self._orig_http_json_request = ai_engines._http_json_request
        self._orig_call_ai_engine = ai_engines._call_ai_engine

    def tearDown(self):
        ai_engines._http_json_request = self._orig_http_json_request
        ai_engines._call_ai_engine = self._orig_call_ai_engine

    def test_gemini_uses_http_and_maps_retired_default(self):
        captured = {}

        def fake_request(url, headers, payload=None, timeout=60, method=None):
            captured["url"] = url
            captured["headers"] = headers
            captured["payload"] = payload
            return {
                "candidates": [
                    {"content": {"parts": [{"text": '{"ok": true}'}]}}
                ]
            }

        ai_engines._http_json_request = fake_request

        result = ai_engines._call_ai_engine(
            "gemini",
            {"gemini": {"api_key": "key", "model_name": "gemini-pro"}},
            'Return {"ok": true}.',
            json_mode=True,
        )

        self.assertEqual(result, {"ok": True})
        self.assertIn("/models/gemini-2.5-flash:generateContent", captured["url"])
        self.assertEqual(captured["headers"]["x-goog-api-key"], "key")
        self.assertEqual(
            captured["payload"]["generationConfig"]["responseMimeType"],
            "application/json",
        )

    def test_deepseek_uses_http_and_maps_retired_coder_model(self):
        captured = {}

        def fake_request(url, headers, payload=None, timeout=60, method=None):
            captured["url"] = url
            captured["headers"] = headers
            captured["payload"] = payload
            return {"choices": [{"message": {"content": '{"ok": true}'}}]}

        ai_engines._http_json_request = fake_request

        result = ai_engines._call_ai_engine(
            "deepseek",
            {"deepseek": {"api_key": "key", "model_name": "deepseek-coder"}},
            'Return {"ok": true}.',
            json_mode=True,
        )

        self.assertEqual(result, {"ok": True})
        self.assertEqual(captured["url"], "https://api.deepseek.com/chat/completions")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer key")
        self.assertEqual(captured["payload"]["model"], "deepseek-v4-flash")
        self.assertEqual(captured["payload"]["response_format"], {"type": "json_object"})

    def test_omlx_discovers_chat_models_and_uses_native_http(self):
        calls = []

        def fake(url, headers, payload=None, timeout=60):
            calls.append(url)
            self.assertEqual(headers, {})
            if not payload:
                return {"data": [{"id": "demo", "model_type": "vlm"},
                                 {"id": "vector", "model_type": "embedding"}]}
            self.assertEqual(payload["model"], "demo")
            return {"choices": [{"message": {"content": '{"ok":true}'}}]}

        ai_engines._http_json_request = fake
        info = ai_engines.omlx_inventory("http://localhost/v1/", "demo")
        self.assertEqual(info["models"], ["demo"])
        self.assertTrue(info["connected"])
        config = {"omlx": {"url": "http://localhost", "model_name": "demo"}}
        self.assertEqual(ai_engines._call_ai_engine("omlx", config, "test"), {"ok": True})
        self.assertEqual(calls, ["http://localhost/v1/models", "http://localhost/v1/chat/completions"])

    def test_inventory_filters_non_chat_and_does_not_guess(self):
        ai_engines._http_json_request = lambda *a, **kw: {"models": [
            {"name": "chat:latest"}, {"name": "bge-m3:latest"},
            {"name": "other", "capabilities": ["embedding"]}, {"name": "chat:latest"},
        ]}
        info = ai_engines.ollama_inventory("http://localhost/", "missing")
        self.assertFalse(info["connected"])
        self.assertEqual(info["selected"], "")
        self.assertEqual(info["models"], ["chat:latest"])
        self.assertTrue(ai_engines.ollama_inventory("http://localhost", "chat")["connected"])

    def test_ai_advice_cannot_omit_protected_or_locked_versions(self):
        groups = [{"files": [{}, {"locked": True}, {"retention_protected": True},
                             {"manual_keep": True}]}]
        data = {"recommendations": [{"group_index": 0, "keep_indices": [0, 0],
                                     "reason": "delete all others"}]}
        result = ai_engines.validate_keep_advice(groups, data)["recommendations"]
        self.assertEqual(result, [{"group_index": 0, "keep_indices": [0, 1, 2, 3], "reason": ""}])
        leaked = {"recommendations": [{"group_index": 0, "keep_indices": [0],
                                       "reason": "contact alice@example.com"}]}
        self.assertEqual(ai_engines.validate_keep_advice(
            [{"files": [{}]}], leaked)["recommendations"][0]["reason"], "")

    def test_bad_ai_indices_are_not_used(self):
        for index, keep in [(-1, [0]), (True, [0]), (0, [True]), (0, [-1]),
                            (0, [0, 1]), (0, []), (0, "0")]:
            data = {"recommendations": [{"group_index": index, "keep_indices": keep}]}
            result = ai_engines.validate_keep_advice([{"files": [{}]}], data)
            self.assertEqual(result["recommendations"], [])

    def test_ollama_uses_http_without_sdk(self):
        captured = {}

        def fake_request(url, headers, payload=None, timeout=60, method=None):
            captured["url"] = url
            captured["headers"] = headers
            captured["payload"] = payload
            return {"message": {"content": '{"ok": true}'}}

        ai_engines._http_json_request = fake_request

        result = ai_engines._call_ai_engine(
            "ollama",
            {"ollama": {"url": "http://127.0.0.1:11434", "model_name": "llama3"}},
            'Return {"ok": true}.',
            json_mode=True,
        )

        self.assertEqual(result, {"ok": True})
        self.assertEqual(captured["url"], "http://127.0.0.1:11434/api/chat")
        self.assertEqual(captured["headers"], {})
        self.assertEqual(captured["payload"]["model"], "llama3")
        self.assertEqual(captured["payload"]["format"], "json")

    def test_relation_prompt_requests_match_reason(self):
        captured = {}

        def fake_call(engine, config, prompt, json_mode=True):
            captured["prompt"] = prompt
            return {"groups": []}

        ai_engines._call_ai_engine = fake_call
        ai_engines.analyze_software_relation(
            "omlx", {},
            [{"name": "Tool", "filename": "Tool.dmg", "version": "1"}],
            [{"name": "Tool", "filename": "Tool.dmg", "version": "2", "parent_dir": "Tools"}],
        )
        self.assertIn('"reason"', captured["prompt"])

    def test_batch_path_suggestions_do_not_send_absolute_paths(self):
        captured = {}

        def fake_call(engine, config, prompt, json_mode=True):
            captured["prompt"] = prompt
            return {
                "suggestions": [
                    {
                        "item_id": "ITEM_001",
                        "filename": "Tool.dmg",
                        "suggested_path": "DIR_001",
                        "reason": "matching folder",
                    }
                ]
            }

        ai_engines._call_ai_engine = fake_call

        result = ai_engines.batch_analyze_path_suggestions(
            "gemini",
            {},
            [{"filename": "Tool.dmg", "name": "Tool", "path": "/source/Tool.dmg"}],
            ["/tmp/private/Tools/04_Net"],
        )

        self.assertNotIn("/tmp/private/Tools/04_Net", captured["prompt"])
        self.assertNotIn("/source/Tool.dmg", captured["prompt"])
        self.assertIn("DIR_001", captured["prompt"])
        self.assertIn("ITEM_001", captured["prompt"])
        self.assertEqual(
            result["suggestions"][0]["suggested_path"],
            "/tmp/private/Tools/04_Net",
        )
        self.assertEqual(result["suggestions"][0]["source_path"], "/source/Tool.dmg")

    def test_conflicting_and_unlisted_ai_destinations_fall_back_per_item(self):
        items = [{"filename": str(i), "path": str(i)} for i in range(1, 6)]
        ai_engines._call_ai_engine = lambda *a, **kw: {"suggestions": [
            None,
            {"item_id": "ITEM_001", "suggested_path": "DIR_001"},
            {"item_id": "ITEM_001", "suggested_path": "ROOT"},
            {"item_id": "ITEM_002", "suggested_path": "/unlisted"},
            {"item_id": "ITEM_003", "filename": "2", "suggested_path": "DIR_001"},
            {"item_id": "ITEM_999", "filename": "3", "suggested_path": "DIR_001"},
            {"filename": "4", "suggested_path": "DIR_001"},
            {"item_id": "ITEM_005", "suggested_path": "ROOT"},
        ]}
        result = ai_engines.batch_analyze_path_suggestions("omlx", {}, items, ["/tools"])
        self.assertEqual([(s["filename"], s["suggested_path"]) for s in result["suggestions"]],
                         [("4", "/tools"), ("5", "ROOT")])

    def test_batch_path_suggestions_keep_duplicate_filenames_distinct(self):
        def fake_call(engine, config, prompt, json_mode=True):
            return {
                "suggestions": [
                    {"item_id": "ITEM_001", "suggested_path": "DIR_001"},
                    {"item_id": "ITEM_002", "suggested_path": "DIR_002"},
                ]
            }

        ai_engines._call_ai_engine = fake_call
        result = ai_engines.batch_analyze_path_suggestions(
            "gemini",
            {},
            [
                {"filename": "setup.zip", "name": "Product A", "path": "/source/a/setup.zip"},
                {"filename": "setup.zip", "name": "Product B", "path": "/source/b/setup.zip"},
            ],
            ["/target/Product A", "/target/Product B"],
        )

        self.assertEqual(
            [(item["source_path"], item["suggested_path"]) for item in result["suggestions"]],
            [
                ("/source/a/setup.zip", "/target/Product A"),
                ("/source/b/setup.zip", "/target/Product B"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
