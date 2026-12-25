#!/usr/bin/env node
/**
 * Zero-dependency MIT-licensed MCP stdio server for:
 * Snapchat Stories Scraper - Active Stories and Highlights on Apify.
 *
 * Actor URL: https://apify.com/benthepythondev/snapchat-stories-scraper
 * Hosted MCP: https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper
 * Endpoint: POST https://api.apify.com/v2/acts/benthepythondev~snapchat-stories-scraper/run-sync-get-dataset-items
 */

import readline from "node:readline";
import { fileURLToPath } from "node:url";

export const SERVER_NAME = "apify-snapchat-stories-scraper-mcp";
export const SERVER_VERSION = "1.0.0";
export const PROTOCOL_VERSION = "2025-06-18";
export const ACTOR_SLUG = "benthepythondev~snapchat-stories-scraper";
export const ACTOR_URL = "https://apify.com/benthepythondev/snapchat-stories-scraper";
export const HOSTED_MCP_URL = "https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper";
export const APIFY_SYNC_URL = `https://api.apify.com/v2/acts/${ACTOR_SLUG}/run-sync-get-dataset-items`;

export const MAX_USERNAMES = 50;
export const MAX_PROFILES = 100;
export const MAX_SNAPS_PER_PROFILE = 100;
export const MEDIA_TYPES = ["", "video", "image"];

const TOOL_ANNOTATIONS = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: true,
};

const SHARED_STORY_PROPERTIES = {
  usernames: {
    type: "array",
    items: { type: "string" },
    minItems: 1,
    maxItems: MAX_USERNAMES,
    default: ["nasa"],
    description: "Public Snapchat usernames, @handles, or full snapchat.com/@... profile URLs (up to 50).",
  },
  includeActiveStory: {
    type: "boolean",
    default: true,
    description: "Return currently active public story snaps when the profile exposes them.",
  },
  includeCuratedHighlights: {
    type: "boolean",
    default: true,
    description: "Return durable curated public profile highlight snaps.",
  },
  maxProfiles: {
    type: "integer",
    minimum: 1,
    maximum: MAX_PROFILES,
    default: 10,
    description: "Maximum number of supplied profiles processed in one run (1 to 100).",
  },
  maxSnapsPerProfile: {
    type: "integer",
    minimum: 1,
    maximum: MAX_SNAPS_PER_PROFILE,
    default: 15,
    description: "Maximum combined snap rows saved per profile (1 to 100).",
  },
  maxTotalChargeUsd: {
    type: "number",
    minimum: 0.01,
    maximum: 100,
    description: "Optional Apify run spend cap in USD passed as query parameter maxTotalChargeUsd.",
  },
};

export const TOOLS = [
  {
    name: "get_snapchat_stories",
    title: "Get Snapchat Active Stories & Curated Highlights",
    description: "Fetch active public Snapchat stories and curated profile highlights via the benthepythondev/snapchat-stories-scraper Apify Actor. Returns 39 structured fields per snap including media_url, preview_url, source_type, story_title, published_at, and creator metadata.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: { type: "object", properties: SHARED_STORY_PROPERTIES, additionalProperties: false },
  },
  {
    name: "get_active_snapchat_stories",
    title: "Get Active Public Snapchat Stories Only",
    description: "Fetch only currently active public story snaps (source_type: active_story) for one or more Snapchat creators, sorted newest first by published_at.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: {
        usernames: SHARED_STORY_PROPERTIES.usernames,
        maxProfiles: SHARED_STORY_PROPERTIES.maxProfiles,
        maxSnapsPerProfile: SHARED_STORY_PROPERTIES.maxSnapsPerProfile,
        maxTotalChargeUsd: SHARED_STORY_PROPERTIES.maxTotalChargeUsd,
      },
      additionalProperties: false,
    },
  },
  {
    name: "get_snapchat_highlights",
    title: "Get Curated Snapchat Profile Highlights",
    description: "Fetch durable curated public profile highlights (source_type: curated_highlight) for one or more Snapchat creators, with optional filtering by highlight title substring and media type (video or image).",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: {
        usernames: SHARED_STORY_PROPERTIES.usernames,
        maxProfiles: SHARED_STORY_PROPERTIES.maxProfiles,
        maxSnapsPerProfile: SHARED_STORY_PROPERTIES.maxSnapsPerProfile,
        storyTitleQuery: {
          type: "string",
          default: "",
          description: "Optional case-insensitive substring filter matched against story_title.",
        },
        mediaType: {
          type: "string",
          enum: MEDIA_TYPES,
          default: "",
          description: "Optional media_type filter: empty string (all), video, or image.",
        },
        maxTotalChargeUsd: SHARED_STORY_PROPERTIES.maxTotalChargeUsd,
      },
      additionalProperties: false,
    },
  },
  {
    name: "summarize_creator_stories",
    title: "Summarize Snapchat Creator Stories & Highlights",
    description: "Fetch active stories and curated highlights for one or more Snapchat creators and compute creator-level counts (active snaps, highlight snaps, videos, images, distinct highlight titles, newest published_at, subscriber count, and top media items).",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: { type: "object", properties: SHARED_STORY_PROPERTIES, additionalProperties: false },
  },
];

function clampInt(value, minVal, maxVal, fallback) {
  if (value === undefined || value === null || value === "") return fallback;
  if (typeof value === "boolean") throw new Error(`Expected an integer, got boolean ${JSON.stringify(value)}`);
  const n = Number(value);
  if (!Number.isFinite(n)) throw new Error(`Expected an integer, got ${JSON.stringify(value)}`);
  const i = Math.trunc(n);
  if (i < minVal || i > maxVal) throw new Error(`Value ${i} out of range [${minVal}, ${maxVal}]`);
  return i;
}

export function normalizeUsernames(raw) {
  const input = raw === undefined || raw === null ? ["nasa"] : raw;
  if (!Array.isArray(input) || input.length === 0) {
    throw new Error("usernames must be a non-empty array of Snapchat usernames, @handles, or profile URLs");
  }
  if (input.length > MAX_USERNAMES) {
    throw new Error(`usernames supports at most ${MAX_USERNAMES} entries per call`);
  }
  const cleaned = input.map((u) => String(u ?? "").trim()).filter(Boolean);
  if (cleaned.length === 0) {
    throw new Error("usernames must contain at least one non-empty username or profile URL");
  }
  return cleaned;
}

export function buildStoriesPayload(args = {}, overrides = {}) {
  const usernames = normalizeUsernames(args.usernames);
  const includeActiveStory =
    overrides.includeActiveStory !== undefined
      ? Boolean(overrides.includeActiveStory)
      : args.includeActiveStory === undefined
        ? true
        : Boolean(args.includeActiveStory);
  const includeCuratedHighlights =
    overrides.includeCuratedHighlights !== undefined
      ? Boolean(overrides.includeCuratedHighlights)
      : args.includeCuratedHighlights === undefined
        ? true
        : Boolean(args.includeCuratedHighlights);

  if (!includeActiveStory && !includeCuratedHighlights) {
    throw new Error("At least one of includeActiveStory or includeCuratedHighlights must be true");
  }

  return {
    usernames,
    includeActiveStory,
    includeCuratedHighlights,
    maxProfiles: clampInt(args.maxProfiles, 1, MAX_PROFILES, 10),
    maxSnapsPerProfile: clampInt(args.maxSnapsPerProfile, 1, MAX_SNAPS_PER_PROFILE, 15),
  };
}

export function buildApifyUrl(maxTotalChargeUsd) {
  const params = new URLSearchParams({ clean: "true", format: "json" });
  if (maxTotalChargeUsd !== undefined && maxTotalChargeUsd !== null && maxTotalChargeUsd !== "") {
    const cap = Number(maxTotalChargeUsd);
    if (!Number.isFinite(cap) || cap < 0.01 || cap > 100) {
      throw new Error("maxTotalChargeUsd must be between 0.01 and 100");
    }
    params.set("maxTotalChargeUsd", String(cap));
  }
  return `${APIFY_SYNC_URL}?${params.toString()}`;
}

export async function callApifyActor(payload, options = {}) {
  const token = (options.token ?? process.env.APIFY_TOKEN ?? "").trim();
  if (!token) {
    throw new Error("APIFY_TOKEN environment variable is required. Get a token at https://console.apify.com/settings/integrations");
  }
  const fetchImpl = options.fetchImpl ?? globalThis.fetch;
  const url = buildApifyUrl(options.maxTotalChargeUsd);
  const response = await fetchImpl(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });
  const text = await response.text();
  if (!response.ok) throw new Error(`Apify API error HTTP ${response.status}: ${text.slice(0, 300)}`);
  const parsed = JSON.parse(text);
  if (!Array.isArray(parsed)) throw new Error("Unexpected Apify dataset response: expected JSON array");
  return parsed.filter((row) => row && typeof row === "object" && (row.record_id || row.media_url));
}

export function filterHighlights(rows, args = {}) {
  const titleQuery = String(args.storyTitleQuery ?? "").trim().toLowerCase();
  const mediaType = String(args.mediaType ?? "").trim().toLowerCase();
  if (mediaType && !MEDIA_TYPES.includes(mediaType)) {
    throw new Error(`mediaType must be one of: ${MEDIA_TYPES.map((v) => JSON.stringify(v)).join(", ")}`);
  }
  return rows.filter((row) => {
    if (row.source_type && row.source_type !== "curated_highlight") return false;
    if (titleQuery && !String(row.story_title ?? "").toLowerCase().includes(titleQuery)) return false;
    if (mediaType && String(row.media_type ?? "").toLowerCase() !== mediaType) return false;
    return true;
  });
}

export function summarizeCreators(rows, query = {}) {
  const byCreator = new Map();
  let newestPublishedAt = null;
  let activeCount = 0;
  let highlightCount = 0;
  let videoCount = 0;
  let imageCount = 0;

  for (const row of rows) {
    const username = String(row.creator_username ?? "unknown").trim() || "unknown";
    if (!byCreator.has(username)) {
      byCreator.set(username, {
        creator_username: username,
        creator_name: row.creator_name ?? null,
        creator_url: row.creator_url ?? null,
        creator_subscriber_count: row.creator_subscriber_count ?? null,
        creator_badge: row.creator_badge ?? null,
        creator_subcategory: row.creator_subcategory ?? null,
        totalSnaps: 0,
        activeStorySnaps: 0,
        curatedHighlightSnaps: 0,
        videoSnaps: 0,
        imageSnaps: 0,
        highlightTitles: new Set(),
        newestPublishedAt: null,
      });
    }
    const bucket = byCreator.get(username);
    bucket.totalSnaps += 1;
    if (row.source_type === "active_story") {
      bucket.activeStorySnaps += 1;
      activeCount += 1;
    } else if (row.source_type === "curated_highlight") {
      bucket.curatedHighlightSnaps += 1;
      highlightCount += 1;
    }
    if (row.media_type === "video") {
      bucket.videoSnaps += 1;
      videoCount += 1;
    } else if (row.media_type === "image") {
      bucket.imageSnaps += 1;
      imageCount += 1;
    }
    if (row.story_title) bucket.highlightTitles.add(String(row.story_title));
    if (row.published_at) {
      const ts = String(row.published_at);
      if (!bucket.newestPublishedAt || ts > bucket.newestPublishedAt) bucket.newestPublishedAt = ts;
      if (!newestPublishedAt || ts > newestPublishedAt) newestPublishedAt = ts;
    }
  }

  const creators = Array.from(byCreator.values()).map((c) => ({
    ...c,
    highlightTitles: Array.from(c.highlightTitles).sort(),
  }));

  const sampleSnaps = rows.slice(0, 5).map((r) => ({
    record_id: r.record_id,
    source_type: r.source_type,
    creator_username: r.creator_username,
    story_title: r.story_title,
    snap_index: r.snap_index,
    media_type: r.media_type,
    published_at: r.published_at,
    media_url: r.media_url,
    preview_url: r.preview_url,
  }));

  return {
    actor: ACTOR_URL,
    query,
    totalSnaps: rows.length,
    creatorCount: creators.length,
    activeStorySnaps: activeCount,
    curatedHighlightSnaps: highlightCount,
    videoSnaps: videoCount,
    imageSnaps: imageCount,
    newestPublishedAt,
    creators,
    sampleSnaps,
  };
}

export async function handleToolCall(name, args = {}, options = {}) {
  if (name === "get_snapchat_stories") {
    const payload = buildStoriesPayload(args);
    const snaps = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    return { actor: ACTOR_URL, query: payload, count: snaps.length, snaps };
  }
  if (name === "get_active_snapchat_stories") {
    const payload = buildStoriesPayload(args, { includeActiveStory: true, includeCuratedHighlights: false });
    const raw = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    const active = raw
      .filter((r) => !r.source_type || r.source_type === "active_story")
      .sort((a, b) => String(b.published_at ?? "").localeCompare(String(a.published_at ?? "")));
    return { actor: ACTOR_URL, query: payload, count: active.length, snaps: active };
  }
  if (name === "get_snapchat_highlights") {
    const payload = buildStoriesPayload(args, { includeActiveStory: false, includeCuratedHighlights: true });
    const raw = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    const highlights = filterHighlights(raw, args);
    return { actor: ACTOR_URL, query: payload, totalFetched: raw.length, matchedCount: highlights.length, snaps: highlights };
  }
  if (name === "summarize_creator_stories") {
    const payload = buildStoriesPayload(args);
    const raw = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    return summarizeCreators(raw, payload);
  }
  throw new Error(`Unknown tool: ${name}`);
}

export async function handleRpcMessage(msg, options = {}) {
  if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") {
    return { jsonrpc: "2.0", id: msg?.id ?? null, error: { code: -32600, message: "Invalid JSON-RPC 2.0 request" } };
  }
  if (msg.id === undefined) return null;
  try {
    if (msg.method === "initialize") {
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: {
          protocolVersion: PROTOCOL_VERSION,
          capabilities: { tools: {} },
          serverInfo: { name: SERVER_NAME, version: SERVER_VERSION },
        },
      };
    }
    if (msg.method === "ping") return { jsonrpc: "2.0", id: msg.id, result: {} };
    if (msg.method === "tools/list") return { jsonrpc: "2.0", id: msg.id, result: { tools: TOOLS } };
    if (msg.method === "tools/call") {
      const data = await handleToolCall(msg.params?.name, msg.params?.arguments ?? {}, options);
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
          structuredContent: data,
          isError: false,
        },
      };
    }
    return { jsonrpc: "2.0", id: msg.id, error: { code: -32601, message: `Method not found: ${msg.method}` } };
  } catch (err) {
    if (msg.method === "tools/call") {
      return { jsonrpc: "2.0", id: msg.id, result: { content: [{ type: "text", text: `Error: ${err.message}` }], isError: true } };
    }
    return { jsonrpc: "2.0", id: msg.id, error: { code: -32603, message: err.message } };
  }
}

function startStdioServer() {
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let parsed;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }) + "\n");
      return;
    }
    const response = await handleRpcMessage(parsed);
    if (response !== null) process.stdout.write(JSON.stringify(response) + "\n");
  });
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  startStdioServer();
}
