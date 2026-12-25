"""Connect OpenAI Agents SDK to the local Snapchat Stories Scraper MCP stdio server."""
import asyncio
import os
from agents import Agent, Runner
from agents.mcp import MCPServerStdio


async def main() -> None:
    token = os.environ["APIFY_TOKEN"]
    async with MCPServerStdio(
        params={
            "command": "node",
            "args": ["/ABSOLUTE/PATH/TO/apify-snapchat-stories-scraper-mcp/src/server.mjs"],
            "env": {"APIFY_TOKEN": token},
        }
    ) as server:
        agent = Agent(
            name="Snapchat Creator Analyst",
            instructions="Use the Snapchat Stories MCP tools to inspect public active stories and curated profile highlights.",
            mcp_servers=[server],
        )
        result = await Runner.run(
            agent,
            "Summarize the public stories and curated highlights for @nasa with maxSnapsPerProfile 5 and list each highlight title and media URL.",
        )
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
