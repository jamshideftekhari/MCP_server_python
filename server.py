"""
A simple MCP (Model Context Protocol) server written in Python.

It exposes the three basic kinds of things an MCP server can offer:
  - Tools     -> functions the AI can call (like "add two numbers")
  - Resources -> read-only data the AI can look at (like a file or a note)
  - Prompts   -> reusable prompt templates the user can pick

Run it directly with:   python server.py
(It will sit silently waiting for an MCP client to talk to it over stdin/stdout.)
"""

from datetime import datetime

from mcp.server.mcpserver import MCPServer

# 1. Create the server. The name is what clients will show to the user.
#    (In older 1.x versions of the SDK this class was called FastMCP.)
mcp = MCPServer("Simple Demo Server")


# ---------------------------------------------------------------------------
# TOOLS
# A tool is a normal Python function with the @mcp.tool() decorator.
# The type hints become the input schema, and the docstring becomes the
# description the AI reads to decide when to use the tool.
# ---------------------------------------------------------------------------

@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers together and return the result."""
    return a + b


@mcp.tool()
def get_current_time() -> str:
    """Return the current local date and time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# A tiny in-memory "database" so we have some state to play with.
notes: dict[str, str] = {}


@mcp.tool()
def save_note(title: str, content: str) -> str:
    """Save a note with a title. Overwrites any note with the same title."""
    notes[title] = content
    return f"Saved note '{title}'. You now have {len(notes)} note(s)."


@mcp.tool()
def list_notes() -> list[str]:
    """List the titles of all saved notes."""
    return list(notes.keys())


# ---------------------------------------------------------------------------
# RESOURCES
# A resource is data identified by a URI. The client (or AI) can read it.
# "{title}" in the URI makes it a template: notes://shopping -> title="shopping"
# ---------------------------------------------------------------------------

@mcp.resource("notes://{title}")
def read_note(title: str) -> str:
    """Read the content of a saved note."""
    return notes.get(title, f"No note called '{title}' exists.")


@mcp.resource("info://server")
def server_info() -> str:
    """Static information about this server."""
    return "This is a simple demo MCP server built with the Python MCP SDK."


# ---------------------------------------------------------------------------
# PROMPTS
# A prompt is a reusable message template. Clients often show these as
# slash-commands or menu items the user can pick.
# ---------------------------------------------------------------------------

@mcp.prompt()
def summarize_notes() -> str:
    """Ask the AI to summarize all saved notes."""
    if not notes:
        return "There are no notes yet. Tell the user how to save one."
    all_notes = "\n".join(f"- {t}: {c}" for t, c in notes.items())
    return f"Please summarize these notes in a few sentences:\n{all_notes}"


# 2. Start the server. By default it uses the "stdio" transport: the client
#    launches this script as a subprocess and they talk JSON-RPC over
#    stdin/stdout. That's why you should never print() to stdout in a
#    stdio MCP server - it would corrupt the messages!
if __name__ == "__main__":
    mcp.run()
