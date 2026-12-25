# Snapchat Stories Scraper MCP Wrapper Kit for Apify (MIT)

Snapchat Stories Scraper MCP is an open-source, MIT-licensed Model Context Protocol (MCP) stdio wrapper and hosted MCP configuration kit for the [Snapchat Stories Scraper - Active Stories and Highlights](https://apify.com/benthepythondev/snapchat-stories-scraper) Actor on Apify. It connects Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, Codex CLI, and OpenAI Agents SDK to active public Snapchat stories and durable curated profile highlights (39 structured fields per snap including `media_url`, `preview_url`, `source_type`, `story_title`, `published_at`, and creator metadata) without a Snapchat login, headless browser, or proxy pool.

- **Runtimes:** Zero-dependency Node.js (`>= 18`, `src/server.mjs`) and Python (`>= 3.10`, `python/snapchat_stories_apify_mcp.py`)
- **Apify Actor:** [benthepythondev/snapchat-stories-scraper](https://apify.com/benthepythondev/snapchat-stories-scraper) (Actor ID `aba9XCXsZIFezeYLL`, 2,325 total runs, 23 total users, 1,812/1,822 succeeded in the last 30 days)
- **Hosted Apify MCP:** `https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper` (tool `benthepythondev--snapchat-stories-scraper`)
- **REST Endpoint:** `POST https://api.apify.com/v2/acts/benthepythondev~snapchat-stories-scraper/run-sync-get-dataset-items?clean=true&format=json`
- **Companion templates:** [n8n and Make.com workflow templates](https://github.com/benthepythondev00/apify-snapchat-stories-scraper-n8n-make-templates)
- **License:** MIT (`LICENSE`)
- **Author:** [benthepythondev00](https://github.com/benthepythondev00)
- **Last verified:** 2026-12-25 (live Apify run `yEecENQbghoceCYiA`, dataset `SRmtujM90SuASS5sa`, 3 NASA highlight snaps, 39 fields per row)

## Why use this instead of building a custom Snapchat story scraper?

| Requirement | DIY Snapchat Scraper | Snapchat Stories Scraper on Apify |
|---|---|---|
| Browser and TLS maintenance | Headless browser, TLS fingerprinting, and HTML hydration parsing | Handled inside the Apify Actor runtime over plain HTTP; authenticate only with `APIFY_TOKEN` |
| Active stories vs highlights | Ad-hoc parsing that mixes ephemeral snaps with saved highlights | Explicit `source_type` (`active_story` or `curated_highlight`) plus `story_id`, `highlight_id`, `snap_index`, and deterministic `record_id` |
| Direct media and creator fields | Custom extractors for CDN links, thumbnails, and profile bios | 39 flat fields including `media_url`, `preview_url`, `overlay_url`, `attachment_url`, `transcript_url`, `published_at`, `creator_subscriber_count`, and `creator_badge` |
| Handle normalization | Manual URL and `@handle` cleanup | Accepts plain usernames, `@handles`, `/add/` links, and `snapchat.com/@...` URLs |
| Cost control | Uncapped compute and proxy bills | Transparent pay-per-event pricing ($0.002/snap on Free, down to $0.0016/snap on Gold+) with optional `maxTotalChargeUsd` spend cap |

This project is an independent open-source wrapper and is not affiliated with, endorsed by, or sponsored by Snapchat or Snap Inc. It accesses only anonymous public profile data.

## What tools does this MCP server provide?

All four tools are read-only (`readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: true`).

| Tool | Purpose | Key arguments |
|---|---|---|
| `get_snapchat_stories` | Fetch active public stories and/or curated profile highlights with all 39 raw fields | `usernames`, `includeActiveStory`, `includeCuratedHighlights`, `maxProfiles`, `maxSnapsPerProfile`, `maxTotalChargeUsd` |
| `get_active_snapchat_stories` | Fetch only currently live public story snaps (`source_type: active_story`) sorted newest first by `published_at` | `usernames`, `maxProfiles`, `maxSnapsPerProfile`, `maxTotalChargeUsd` |
| `get_snapchat_highlights` | Fetch durable curated highlights (`source_type: curated_highlight`) with optional `storyTitleQuery` and `mediaType` (`video` / `image`) filters | `usernames`, `maxProfiles`, `maxSnapsPerProfile`, `storyTitleQuery`, `mediaType`, `maxTotalChargeUsd` |
| `summarize_creator_stories` | Aggregate per-creator snap counts, active vs highlight breakdown, video vs image mix, distinct highlight titles, subscriber count, and newest `published_at` | `usernames`, `includeActiveStory`, `includeCuratedHighlights`, `maxProfiles`, `maxSnapsPerProfile`, `maxTotalChargeUsd` |

## Quick start (2 minutes)

1. Get your Apify API token from [Apify Console Integrations](https://console.apify.com/settings/integrations) and review the Actor on [Apify Store](https://apify.com/benthepythondev/snapchat-stories-scraper).
2. Clone this repository (no `npm install` or `pip install` needed):

```bash
git clone https://github.com/benthepythondev00/apify-snapchat-stories-scraper-mcp.git
cd apify-snapchat-stories-scraper-mcp
```

3. Run the offline test suite to verify both runtimes:

```bash
node --test tests/test_wrapper.mjs
python3 -m unittest discover -s tests -p "test_*.py" -v
```

4. Add the server to your MCP client using the copy-paste configs below, or connect directly to Hosted Apify MCP without cloning.

## Copy-paste MCP client configs

Ready-to-use config files live in `configs/`.

### Hosted Apify MCP (Streamable HTTP, no local clone)

```json
{
  "mcpServers": {
    "apify-snapchat-stories": {
      "url": "https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper",
      "headers": {
        "Authorization": "Bearer YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

### Claude Desktop (`configs/claude-desktop.json`)

```json
{
  "mcpServers": {
    "apify-snapchat-stories-scraper": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/src/server.mjs"],
      "env": {
        "APIFY_TOKEN": "YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

### Claude Code (`configs/claude-code.md`)

```bash
claude mcp add apify-snapchat-stories-scraper \
  -e APIFY_TOKEN=YOUR_APIFY_TOKEN \
  -- node "/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/src/server.mjs"
```

### Cursor (`configs/cursor.mcp.json`) and Windsurf (`configs/windsurf.mcp.json`)

```json
{
  "mcpServers": {
    "apify-snapchat-stories-scraper": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/src/server.mjs"],
      "env": {
        "APIFY_TOKEN": "YOUR_APIFY_TOKEN"
      }
    }
  }
}
```

### VS Code (`configs/vscode.mcp.json`)

Copy `configs/vscode.mcp.json` into `.vscode/mcp.json`. VS Code prompts for `APIFY_TOKEN` securely instead of storing it in plaintext.

### Codex CLI (`configs/codex-cli.toml`)

```toml
[mcp_servers.apify-snapchat-stories-scraper]
command = "node"
args = ["/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/src/server.mjs"]

[mcp_servers.apify-snapchat-stories-scraper.env]
APIFY_TOKEN = "YOUR_APIFY_TOKEN"
```

### Python runtime alternative

Replace `"command": "node"` and `"src/server.mjs"` with `"command": "python3"` and `"python/snapchat_stories_apify_mcp.py"` in any config above. Both runtimes expose the exact same four MCP tools and JSON-RPC 2.0 interface.

### OpenAI Responses API and Agents SDK

- Remote MCP config: `configs/chatgpt-responses-api.json`
- Python Agents SDK stdio script: `configs/openai-agents-sdk.py`
- Ready-to-run prompts: `prompts.md`

## Live sample output (verified 2026-12-25)

The full 3-snap JSON dataset from Apify run `yEecENQbghoceCYiA` (dataset `SRmtujM90SuASS5sa`) is committed in `examples/live-sample-snaps.json`. Request payload:

```json
{
  "usernames": ["nasa"],
  "includeActiveStory": true,
  "includeCuratedHighlights": true,
  "maxProfiles": 1,
  "maxSnapsPerProfile": 3
}
```

Excerpt from snap `dd37dcbc-afe9-49a0-9c62-147b61996089`:

```json
{
  "record_id": "dd37dcbc-afe9-49a0-9c62-147b61996089",
  "source_type": "curated_highlight",
  "highlight_id": "ddf02468-ae16-4fc6-b1bc-bde7e1e22218",
  "story_title": "Moon Joy",
  "story_canonical_suffix": "/@nasa/highlight/ddf02468-ae16-4fc6-b1bc-bde7e1e22218",
  "snap_id": "dd37dcbc-afe9-49a0-9c62-147b61996089",
  "snap_index": 0,
  "media_type": "video",
  "published_at": "2026-04-10T15:32:54+00:00",
  "creator_username": "nasa",
  "creator_name": "NASA",
  "creator_url": "https://www.snapchat.com/@nasa",
  "creator_subscriber_count": 741200,
  "creator_badge": 1,
  "creator_subcategory": "public-profile-subcategory-v3-government-org",
  "rank": 1,
  "source_url": "https://www.snapchat.com/@nasa"
}
```

## Apify pay-per-event pricing

Verified from [Snapchat Stories Scraper on Apify](https://apify.com/benthepythondev/snapchat-stories-scraper) on 2026-12-25:

| Apify Plan | Per Saved Snap (`apify-default-dataset-item`) | Per 1,000 Snaps | Run Start (`apify-actor-start`, per GB) |
|---|---|---|---|
| Free | $0.002 | $2.00 | $0.00005 |
| Bronze | $0.0018 | $1.80 | $0.000045 |
| Silver | $0.0017 | $1.70 | $0.0000425 |
| Gold | $0.0016 | $1.60 | $0.00004 |
| Platinum | $0.0016 | $1.60 | $0.00004 |
| Diamond | $0.0016 | $1.60 | $0.00004 |

## Frequently asked questions

### Does this MCP server require a Snapchat login or proxy pool?
No. Authentication uses your Apify API token (`APIFY_TOKEN`). The Apify Actor reads anonymous public Snapchat profile data over direct HTTP with no browser or proxy configuration required.

### What is the difference between `active_story` and `curated_highlight`?
An `active_story` snap is part of a creator's currently live public story and can expire quickly. A `curated_highlight` snap belongs to a saved public highlight on the creator's profile. Every row carries `source_type` so downstream workflows never mix the two.

### How do I cap Apify spend per MCP tool call?
Pass `maxTotalChargeUsd` (for example `0.10`) on any tool call. The wrapper forwards it as the `maxTotalChargeUsd` query parameter on the Apify synchronous run endpoint.
