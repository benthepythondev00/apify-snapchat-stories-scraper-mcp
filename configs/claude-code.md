# Claude Code MCP Setup

Add the local Node.js stdio server:

```bash
claude mcp add apify-snapchat-stories-scraper \
  -e APIFY_TOKEN=YOUR_APIFY_TOKEN \
  -- node "/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/src/server.mjs"
```

Or add the local Python stdio server:

```bash
claude mcp add apify-snapchat-stories-scraper \
  -e APIFY_TOKEN=YOUR_APIFY_TOKEN \
  -- python3 "/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/python/snapchat_stories_apify_mcp.py"
```

Or connect directly to Hosted Apify MCP without cloning:

```bash
claude mcp add --transport http apify-snapchat-stories \
  "https://mcp.apify.com/?actors=benthepythondev/snapchat-stories-scraper" \
  --header "Authorization: Bearer YOUR_APIFY_TOKEN"
```
