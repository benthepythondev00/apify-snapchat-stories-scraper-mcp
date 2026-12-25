# Ready-to-Use Prompts for Snapchat Stories Scraper MCP

Copy any prompt below into Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, or Codex CLI once the MCP server is connected.

## 1. Check active public stories for a creator watchlist

> Use `get_active_snapchat_stories` for `["nasa", "jeremy-lynch"]` with `maxSnapsPerProfile: 10` and `maxTotalChargeUsd: 0.10`. List each snap's `creator_username`, `published_at`, `media_type`, `media_url`, and `preview_url`.

## 2. Audit curated profile highlights by topic

> Call `get_snapchat_highlights` for `["nasa"]` with `storyTitleQuery: "Moon"` and `mediaType: "video"`. Return a Markdown table with `record_id`, `story_title`, `snap_index`, `published_at`, and `media_url`.

## 3. Summarize creator activity and media mix

> Run `summarize_creator_stories` for `["nasa", "jeremy-lynch"]` with `maxSnapsPerProfile: 15`. Compare active story count, curated highlight count, video vs image split, distinct highlight titles, and `creator_subscriber_count`.

## 4. Export deduplication-ready metadata

> Use `get_snapchat_stories` for `["nasa"]` with `maxSnapsPerProfile: 5` and output a CSV block with columns `record_id,source_type,creator_username,story_title,media_type,published_at,media_url,source_url`.
