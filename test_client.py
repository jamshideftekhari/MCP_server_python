"""
A tiny MCP *client* that starts server.py and talks to it.

This is exactly what Claude Desktop / Claude Code / VS Code do behind the
scenes - just written out by hand so you can see every step.

Run it with:   python test_client.py
"""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# How to launch the server: "python server.py" as a subprocess.
server_params = StdioServerParameters(command=sys.executable, args=["server.py"])


async def main() -> None:
    # Start the server process and get read/write streams to it.
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Step 1: handshake. Client and server agree on protocol version
            # and tell each other what features they support.
            await session.initialize()

            # Step 2: discover what the server offers.
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            templates = await session.list_resource_templates()
            print("Resource templates:", [t.uri_template for t in templates.resource_templates])

            prompts = await session.list_prompts()
            print("Prompts:", [p.name for p in prompts.prompts])

            # Step 3: actually use things.
            result = await session.call_tool("add", {"a": 2, "b": 3})
            print("add(2, 3) ->", result.content[0].text)

            result = await session.call_tool(
                "save_note", {"title": "shopping", "content": "milk, eggs, bread"}
            )
            print("save_note ->", result.content[0].text)

            resource = await session.read_resource("notes://shopping")
            print("notes://shopping ->", resource.contents[0].text)

            prompt = await session.get_prompt("summarize_notes")
            print("summarize_notes prompt ->", prompt.messages[0].content.text)


if __name__ == "__main__":
    asyncio.run(main())
