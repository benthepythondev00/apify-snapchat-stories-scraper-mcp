import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "python"))

import snapchat_stories_apify_mcp as mcp  # noqa: E402

SAMPLE_PATH = REPO_ROOT / "examples" / "live-sample-snaps.json"


class TestSnapchatStoriesPythonMcp(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_rows = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))

    def test_sample_dataset_shape(self) -> None:
        self.assertEqual(len(self.sample_rows), 3)
        self.assertEqual(self.sample_rows[0]["creator_username"], "nasa")
        self.assertEqual(self.sample_rows[0]["source_type"], "curated_highlight")
        self.assertEqual(self.sample_rows[0]["story_title"], "Moon Joy")

    def test_initialize_and_tools_list(self) -> None:
        init = mcp.handle_rpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], mcp.SERVER_NAME)
        listed = mcp.handle_rpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = [t["name"] for t in listed["result"]["tools"]]
        self.assertEqual(
            names,
            ["get_snapchat_stories", "get_active_snapchat_stories", "get_snapchat_highlights", "summarize_creator_stories"],
        )

    def test_payload_validation(self) -> None:
        payload = mcp.build_stories_payload({"usernames": ["nasa"], "maxProfiles": 2, "maxSnapsPerProfile": 10})
        self.assertEqual(payload["usernames"], ["nasa"])
        self.assertTrue(payload["includeActiveStory"])
        self.assertTrue(payload["includeCuratedHighlights"])
        with self.assertRaises(ValueError):
            mcp.build_stories_payload({"usernames": ["nasa"], "includeActiveStory": False, "includeCuratedHighlights": False})
        with self.assertRaises(ValueError):
            mcp.build_stories_payload({"usernames": []})

    def test_summarize_and_highlights_tool_call(self) -> None:
        calls = []

        def fake_post(url: str, headers: dict[str, str], body: bytes) -> tuple[int, str]:
            calls.append((url, headers, json.loads(body.decode("utf-8"))))
            return 200, json.dumps(self.sample_rows)

        resp = mcp.handle_rpc_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "summarize_creator_stories",
                    "arguments": {"usernames": ["nasa"], "maxTotalChargeUsd": 0.15},
                },
            },
            token="test-token",
            http_post=fake_post,
        )
        self.assertFalse(resp["result"]["isError"])
        data = resp["result"]["structuredContent"]
        self.assertEqual(data["totalSnaps"], 3)
        self.assertEqual(data["creators"][0]["creator_subscriber_count"], 741200)
        self.assertIn("maxTotalChargeUsd=0.15", calls[0][0])

        hl = mcp.handle_tool_call(
            "get_snapchat_highlights",
            {"usernames": ["nasa"], "storyTitleQuery": "moon", "mediaType": "video"},
            token="test-token",
            http_post=fake_post,
        )
        self.assertEqual(hl["matchedCount"], 3)
        self.assertFalse(hl["query"]["includeActiveStory"])
        self.assertTrue(hl["query"]["includeCuratedHighlights"])

    def test_manifests_and_hygiene(self) -> None:
        server_json = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual(server_json["name"], "io.github.benthepythondev00/snapchat-stories-scraper")
        self.assertEqual(server_json["websiteUrl"], mcp.ACTOR_URL)
        schema = json.loads((REPO_ROOT / "schema.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(schema["@context"], "https://schema.org")
        self.assertEqual(schema["@graph"][0]["@type"], "SoftwareSourceCode")
        glama = json.loads((REPO_ROOT / "glama.json").read_text(encoding="utf-8"))
        self.assertIn("benthepythondev00", glama["maintainers"])


if __name__ == "__main__":
    unittest.main()
