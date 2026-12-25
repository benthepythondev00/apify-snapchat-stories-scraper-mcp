#!/usr/bin/env python3
"""Zero-dependency MIT-licensed Python MCP stdio server for Snapchat Stories Scraper on Apify.

Actor URL: https://apify.com/benthepythondev/snapchat-stories-scraper
Hosted MCP: https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper
Endpoint: POST https://api.apify.com/v2/acts/benthepythondev~snapchat-stories-scraper/run-sync-get-dataset-items
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

SERVER_NAME = "apify-snapchat-stories-scraper-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-06-18"
ACTOR_SLUG = "benthepythondev~snapchat-stories-scraper"
ACTOR_URL = "https://apify.com/benthepythondev/snapchat-stories-scraper"
HOSTED_MCP_URL = "https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper"
APIFY_SYNC_URL = f"https://api.apify.com/v2/acts/{ACTOR_SLUG}/run-sync-get-dataset-items"

MAX_USERNAMES = 50
MAX_PROFILES = 100
MAX_SNAPS_PER_PROFILE = 100
MEDIA_TYPES = ("", "video", "image")
TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}

SHARED_STORY_PROPERTIES: dict[str, Any] = {
    "usernames": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "maxItems": MAX_USERNAMES,
        "default": ["nasa"],
        "description": "Public Snapchat usernames, @handles, or full snapchat.com/@... profile URLs (up to 50).",
    },
    "includeActiveStory": {"type": "boolean", "default": True},
    "includeCuratedHighlights": {"type": "boolean", "default": True},
    "maxProfiles": {"type": "integer", "minimum": 1, "maximum": MAX_PROFILES, "default": 10},
    "maxSnapsPerProfile": {"type": "integer", "minimum": 1, "maximum": MAX_SNAPS_PER_PROFILE, "default": 15},
    "maxTotalChargeUsd": {"type": "number", "minimum": 0.01, "maximum": 100},
}

TOOLS = [
    {
        "name": "get_snapchat_stories",
        "title": "Get Snapchat Active Stories & Curated Highlights",
        "description": "Fetch active public Snapchat stories and curated profile highlights via Apify.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {"type": "object", "properties": SHARED_STORY_PROPERTIES, "additionalProperties": False},
    },
    {
        "name": "get_active_snapchat_stories",
        "title": "Get Active Public Snapchat Stories Only",
        "description": "Fetch only currently active public story snaps sorted newest first by published_at.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "usernames": SHARED_STORY_PROPERTIES["usernames"],
                "maxProfiles": SHARED_STORY_PROPERTIES["maxProfiles"],
                "maxSnapsPerProfile": SHARED_STORY_PROPERTIES["maxSnapsPerProfile"],
                "maxTotalChargeUsd": SHARED_STORY_PROPERTIES["maxTotalChargeUsd"],
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_snapchat_highlights",
        "title": "Get Curated Snapchat Profile Highlights",
        "description": "Fetch durable curated public profile highlights with optional storyTitleQuery and mediaType filters.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "usernames": SHARED_STORY_PROPERTIES["usernames"],
                "maxProfiles": SHARED_STORY_PROPERTIES["maxProfiles"],
                "maxSnapsPerProfile": SHARED_STORY_PROPERTIES["maxSnapsPerProfile"],
                "storyTitleQuery": {"type": "string", "default": ""},
                "mediaType": {"type": "string", "enum": list(MEDIA_TYPES), "default": ""},
                "maxTotalChargeUsd": SHARED_STORY_PROPERTIES["maxTotalChargeUsd"],
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "summarize_creator_stories",
        "title": "Summarize Snapchat Creator Stories & Highlights",
        "description": "Aggregate per-creator story and highlight counts, media mix, highlight titles, and newest published_at.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {"type": "object", "properties": SHARED_STORY_PROPERTIES, "additionalProperties": False},
    },
]


def _clamp_int(value: Any, min_val: int, max_val: int, fallback: int) -> int:
    if value is None or value == "":
        return fallback
    if isinstance(value, bool):
        raise ValueError(f"Expected integer, got boolean {value!r}")
    iv = int(value)
    if iv < min_val or iv > max_val:
        raise ValueError(f"Value {iv} out of range [{min_val}, {max_val}]")
    return iv


def normalize_usernames(raw: Any) -> list[str]:
    items = ["nasa"] if raw is None else raw
    if not isinstance(items, list) or not items:
        raise ValueError("usernames must be a non-empty list of Snapchat usernames, @handles, or profile URLs")
    if len(items) > MAX_USERNAMES:
        raise ValueError(f"usernames supports at most {MAX_USERNAMES} entries per call")
    cleaned = [str(u).strip() for u in items if str(u).strip()]
    if not cleaned:
        raise ValueError("usernames must contain at least one non-empty username or profile URL")
    return cleaned


def build_stories_payload(
    args: dict[str, Any] | None = None,
    *,
    include_active_override: bool | None = None,
    include_highlights_override: bool | None = None,
) -> dict[str, Any]:
    args = args or {}
    usernames = normalize_usernames(args.get("usernames"))
    include_active = (
        include_active_override
        if include_active_override is not None
        else (True if args.get("includeActiveStory") is None else bool(args.get("includeActiveStory")))
    )
    include_highlights = (
        include_highlights_override
        if include_highlights_override is not None
        else (True if args.get("includeCuratedHighlights") is None else bool(args.get("includeCuratedHighlights")))
    )
    if not include_active and not include_highlights:
        raise ValueError("At least one of includeActiveStory or includeCuratedHighlights must be true")
    return {
        "usernames": usernames,
        "includeActiveStory": include_active,
        "includeCuratedHighlights": include_highlights,
        "maxProfiles": _clamp_int(args.get("maxProfiles"), 1, MAX_PROFILES, 10),
        "maxSnapsPerProfile": _clamp_int(args.get("maxSnapsPerProfile"), 1, MAX_SNAPS_PER_PROFILE, 15),
    }


def build_apify_url(max_total_charge_usd: Any = None) -> str:
    params = {"clean": "true", "format": "json"}
    if max_total_charge_usd is not None and max_total_charge_usd != "":
        cap = float(max_total_charge_usd)
        if cap < 0.01 or cap > 100:
            raise ValueError("maxTotalChargeUsd must be between 0.01 and 100")
        params["maxTotalChargeUsd"] = str(cap)
    return f"{APIFY_SYNC_URL}?{urllib.parse.urlencode(params)}"


def call_apify_actor(
    payload: dict[str, Any],
    *,
    token: str | None = None,
    max_total_charge_usd: Any = None,
    http_post: Callable[[str, dict[str, str], bytes], tuple[int, str]] | None = None,
) -> list[dict[str, Any]]:
    tok = (token if token is not None else os.environ.get("APIFY_TOKEN", "")).strip()
    if not tok:
        raise RuntimeError(
            "APIFY_TOKEN environment variable is required. Get a token at https://console.apify.com/settings/integrations"
        )
    url = build_apify_url(max_total_charge_usd)
    headers = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "Accept": "application/json"}
    body = json.dumps(payload).encode("utf-8")
    if http_post is not None:
        status, text = http_post(url, headers, body)
    else:
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                status, text = resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            status, text = exc.code, exc.read().decode("utf-8", errors="replace")
    if status < 200 or status >= 300:
        raise RuntimeError(f"Apify API error HTTP {status}: {text[:300]}")
    parsed = json.loads(text)
    if not isinstance(parsed, list):
        raise RuntimeError("Unexpected Apify dataset response: expected JSON array")
    return [row for row in parsed if isinstance(row, dict) and (row.get("record_id") or row.get("media_url"))]


def filter_highlights(rows: list[dict[str, Any]], args: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    args = args or {}
    title_query = str(args.get("storyTitleQuery") or "").strip().lower()
    media_type = str(args.get("mediaType") or "").strip().lower()
    if media_type and media_type not in MEDIA_TYPES:
        raise ValueError(f"mediaType must be one of: {', '.join(repr(x) for x in MEDIA_TYPES)}")
    matched = []
    for row in rows:
        if row.get("source_type") and row.get("source_type") != "curated_highlight":
            continue
        if title_query and title_query not in str(row.get("story_title") or "").lower():
            continue
        if media_type and str(row.get("media_type") or "").lower() != media_type:
            continue
        matched.append(row)
    return matched


def summarize_creators(rows: list[dict[str, Any]], query: dict[str, Any] | None = None) -> dict[str, Any]:
    by_creator: dict[str, dict[str, Any]] = {}
    newest_published_at: str | None = None
    active_count = 0
    highlight_count = 0
    video_count = 0
    image_count = 0

    for row in rows:
        username = str(row.get("creator_username") or "unknown").strip() or "unknown"
        if username not in by_creator:
            by_creator[username] = {
                "creator_username": username,
                "creator_name": row.get("creator_name"),
                "creator_url": row.get("creator_url"),
                "creator_subscriber_count": row.get("creator_subscriber_count"),
                "creator_badge": row.get("creator_badge"),
                "creator_subcategory": row.get("creator_subcategory"),
                "totalSnaps": 0,
                "activeStorySnaps": 0,
                "curatedHighlightSnaps": 0,
                "videoSnaps": 0,
                "imageSnaps": 0,
                "highlightTitles": set(),
                "newestPublishedAt": None,
            }
        bucket = by_creator[username]
        bucket["totalSnaps"] += 1
        if row.get("source_type") == "active_story":
            bucket["activeStorySnaps"] += 1
            active_count += 1
        elif row.get("source_type") == "curated_highlight":
            bucket["curatedHighlightSnaps"] += 1
            highlight_count += 1
        if row.get("media_type") == "video":
            bucket["videoSnaps"] += 1
            video_count += 1
        elif row.get("media_type") == "image":
            bucket["imageSnaps"] += 1
            image_count += 1
        if row.get("story_title"):
            bucket["highlightTitles"].add(str(row["story_title"]))
        pub = row.get("published_at")
        if pub:
            ts = str(pub)
            if bucket["newestPublishedAt"] is None or ts > bucket["newestPublishedAt"]:
                bucket["newestPublishedAt"] = ts
            if newest_published_at is None or ts > newest_published_at:
                newest_published_at = ts

    creators = []
    for bucket in by_creator.values():
        entry = dict(bucket)
        entry["highlightTitles"] = sorted(bucket["highlightTitles"])
        creators.append(entry)

    sample_snaps = [
        {
            "record_id": r.get("record_id"),
            "source_type": r.get("source_type"),
            "creator_username": r.get("creator_username"),
            "story_title": r.get("story_title"),
            "snap_index": r.get("snap_index"),
            "media_type": r.get("media_type"),
            "published_at": r.get("published_at"),
            "media_url": r.get("media_url"),
            "preview_url": r.get("preview_url"),
        }
        for r in rows[:5]
    ]

    return {
        "actor": ACTOR_URL,
        "query": query or {},
        "totalSnaps": len(rows),
        "creatorCount": len(creators),
        "activeStorySnaps": active_count,
        "curatedHighlightSnaps": highlight_count,
        "videoSnaps": video_count,
        "imageSnaps": image_count,
        "newestPublishedAt": newest_published_at,
        "creators": creators,
        "sampleSnaps": sample_snaps,
    }


def handle_tool_call(
    name: str,
    args: dict[str, Any] | None = None,
    *,
    token: str | None = None,
    http_post: Callable[[str, dict[str, str], bytes], tuple[int, str]] | None = None,
) -> dict[str, Any]:
    args = args or {}
    if name == "get_snapchat_stories":
        payload = build_stories_payload(args)
        snaps = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        return {"actor": ACTOR_URL, "query": payload, "count": len(snaps), "snaps": snaps}
    if name == "get_active_snapchat_stories":
        payload = build_stories_payload(args, include_active_override=True, include_highlights_override=False)
        raw = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        active = [r for r in raw if not r.get("source_type") or r.get("source_type") == "active_story"]
        active.sort(key=lambda r: str(r.get("published_at") or ""), reverse=True)
        return {"actor": ACTOR_URL, "query": payload, "count": len(active), "snaps": active}
    if name == "get_snapchat_highlights":
        payload = build_stories_payload(args, include_active_override=False, include_highlights_override=True)
        raw = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        highlights = filter_highlights(raw, args)
        return {"actor": ACTOR_URL, "query": payload, "totalFetched": len(raw), "matchedCount": len(highlights), "snaps": highlights}
    if name == "summarize_creator_stories":
        payload = build_stories_payload(args)
        raw = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        return summarize_creators(raw, payload)
    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_message(
    msg: dict[str, Any],
    *,
    token: str | None = None,
    http_post: Callable[[str, dict[str, str], bytes], tuple[int, str]] | None = None,
) -> dict[str, Any] | None:
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None, "error": {"code": -32600, "message": "Invalid JSON-RPC 2.0 request"}}
    if "id" not in msg:
        return None
    req_id, method = msg["id"], msg["method"]
    try:
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                },
            }
        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
        if method == "tools/call":
            params = msg.get("params") or {}
            data = handle_tool_call(params.get("name", ""), params.get("arguments") or {}, token=token, http_post=http_post)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                    "structuredContent": data,
                    "isError": False,
                },
            }
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    except Exception as exc:
        if method == "tools/call":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}}
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}}


def main() -> int:
    for line in sys.stdin:
        trimmed = line.strip()
        if not trimmed:
            continue
        try:
            parsed = json.loads(trimmed)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_message(parsed)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
