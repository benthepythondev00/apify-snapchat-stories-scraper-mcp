import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  ACTOR_URL,
  PROTOCOL_VERSION,
  SERVER_NAME,
  TOOLS,
  buildApifyUrl,
  buildStoriesPayload,
  filterHighlights,
  handleRpcMessage,
  summarizeCreators,
} from "../src/server.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SAMPLE_PATH = path.resolve(__dirname, "../examples/live-sample-snaps.json");
const SAMPLE_ROWS = JSON.parse(fs.readFileSync(SAMPLE_PATH, "utf-8"));

function mockFetch(rows = SAMPLE_ROWS) {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, init, body: JSON.parse(init.body) });
    return {
      ok: true,
      status: 200,
      text: async () => JSON.stringify(rows),
    };
  };
  return { fetchImpl, calls };
}

test("initialize and tools/list return four read-only tools", async () => {
  const init = await handleRpcMessage({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
  assert.equal(init.result.protocolVersion, PROTOCOL_VERSION);
  assert.equal(init.result.serverInfo.name, SERVER_NAME);

  const listed = await handleRpcMessage({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} });
  assert.equal(listed.result.tools.length, 4);
  assert.deepEqual(
    listed.result.tools.map((t) => t.name),
    ["get_snapchat_stories", "get_active_snapchat_stories", "get_snapchat_highlights", "summarize_creator_stories"]
  );
  for (const tool of TOOLS) {
    assert.equal(tool.annotations.readOnlyHint, true);
    assert.equal(tool.annotations.destructiveHint, false);
  }
});

test("buildStoriesPayload validates flags and bounds", () => {
  const payload = buildStoriesPayload({ usernames: ["nasa", "@jeremy-lynch"], maxProfiles: 5, maxSnapsPerProfile: 20 });
  assert.deepEqual(payload, {
    usernames: ["nasa", "@jeremy-lynch"],
    includeActiveStory: true,
    includeCuratedHighlights: true,
    maxProfiles: 5,
    maxSnapsPerProfile: 20,
  });
  assert.throws(
    () => buildStoriesPayload({ usernames: ["nasa"], includeActiveStory: false, includeCuratedHighlights: false }),
    /At least one/
  );
  assert.throws(() => buildStoriesPayload({ usernames: [] }), /non-empty/);
  assert.match(buildApifyUrl(0.25), /maxTotalChargeUsd=0\.25/);
});

test("get_snapchat_highlights filters by title and mediaType", async () => {
  const { fetchImpl, calls } = mockFetch();
  const resp = await handleRpcMessage(
    {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "get_snapchat_highlights",
        arguments: { usernames: ["nasa"], storyTitleQuery: "moon", mediaType: "video", maxTotalChargeUsd: 0.1 },
      },
    },
    { token: "test-token", fetchImpl }
  );
  assert.equal(resp.result.isError, false);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.includeActiveStory, false);
  assert.equal(calls[0].body.includeCuratedHighlights, true);
  assert.match(calls[0].url, /maxTotalChargeUsd=0\.1/);
  assert.equal(resp.result.structuredContent.matchedCount, 3);
  assert.equal(filterHighlights(SAMPLE_ROWS, { storyTitleQuery: "mars" }).length, 0);
});

test("summarize_creator_stories aggregates live NASA sample", async () => {
  const summary = summarizeCreators(SAMPLE_ROWS, { usernames: ["nasa"] });
  assert.equal(summary.actor, ACTOR_URL);
  assert.equal(summary.totalSnaps, 3);
  assert.equal(summary.creatorCount, 1);
  assert.equal(summary.curatedHighlightSnaps, 3);
  assert.equal(summary.videoSnaps, 3);
  assert.equal(summary.creators[0].creator_username, "nasa");
  assert.equal(summary.creators[0].creator_subscriber_count, 741200);
  assert.deepEqual(summary.creators[0].highlightTitles, ["Moon Joy"]);
});

test("tools/call returns isError when APIFY_TOKEN is missing", async () => {
  const resp = await handleRpcMessage(
    {
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: { name: "get_snapchat_stories", arguments: { usernames: ["nasa"] } },
    },
    { token: "" }
  );
  assert.equal(resp.result.isError, true);
  assert.match(resp.result.content[0].text, /APIFY_TOKEN/);
});
