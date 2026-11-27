# Simple Python MCP Server

A beginner-friendly example of a **Model Context Protocol (MCP)** server written in Python, plus a tiny client that talks to it so you can see what happens.

## What is MCP?

MCP is an open standard that lets AI apps (Claude Desktop, Claude Code, VS Code Copilot, and others) connect to outside programs in **one standard way**. Without it, every AI app needs custom code for every tool. With MCP:

- You write a **server** once. It says "here is what I can do."
- Any AI app that is an MCP **client** can connect to it and use those features.

USB is a useful comparison: MCP is the standard plug, your server is the device, and the AI app is the computer.

```
┌──────────────────┐   JSON-RPC messages   ┌──────────────────┐
│  MCP Client      │ ────────────────────► │  MCP Server      │
│  (Claude, VS     │ ◄──────────────────── │  (server.py)     │
│  Code, or        │     over stdin/stdout │                  │
│  test_client.py) │                       │  tools/resources │
└──────────────────┘                       │  /prompts        │
                                           └──────────────────┘
```

## The three things a server can offer

| Feature | What it is | Who decides to use it | Example in `server.py` |
|---|---|---|---|
| **Tools** | Functions the AI can **call**; they can take actions or compute things | The **AI model** | `add`, `get_current_time`, `save_note`, `list_notes` |
| **Resources** | Read-only **data** identified by a URI, like files | The **app/user** (sometimes the AI) | `notes://{title}`, `info://server` |
| **Prompts** | Reusable **prompt templates** | The **user**, often as a slash command | `summarize_notes` |

Tools are the most important of the three and the one you will use most.

## Project files

| File | Purpose |
|---|---|
| `server.py` | The MCP server. **Start reading here.** |
| `test_client.py` | A small MCP client that launches the server and calls each feature |
| `requirements.txt` | Python dependency: the official `mcp` SDK (version 2.x) |

## Setup

From PowerShell in this folder:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Try it

```powershell
python test_client.py
```

Expected output:

```
Tools: ['add', 'get_current_time', 'save_note', 'list_notes']
Resource templates: ['notes://{title}']
Prompts: ['summarize_notes']
add(2, 3) -> 5.0
save_note -> Saved note 'shopping'. You now have 1 note(s).
notes://shopping -> milk, eggs, bread
summarize_notes prompt -> Please summarize these notes in a few sentences:
- shopping: milk, eggs, bread
```

> If you run `python server.py` by itself, it looks like it hangs. That is normal: it is waiting for a client to send messages on stdin. Press `Ctrl+C` to stop it.

## How the code works

### 1. Create the server

```python
from mcp.server.mcpserver import MCPServer
mcp = MCPServer("Simple Demo Server")
```

`MCPServer` is the high-level helper in the official SDK. It handles the protocol details (handshake, message format, errors) so you only write normal Python functions.

> In version 1.x of the SDK this class was called `FastMCP` (`from mcp.server.fastmcp import FastMCP`). Many online tutorials still use that name. Here it is the same thing.

### 2. Add a tool with a decorator

```python
@mcp.tool()
def add(a: float, b: float) -> float:
    """Add two numbers together and return the result."""
    return a + b
```

The decorator reads your function and builds a tool definition automatically:

- **Function name** becomes the tool name (`add`)
- **Type hints** become a JSON Schema for the inputs (`a` and `b` must be numbers)
- **Docstring** becomes the description. **This matters:** the AI reads it to decide *when* to use the tool, so write it clearly.

### 3. Add resources and prompts

```python
@mcp.resource("notes://{title}")   # {title} is filled in from the URI
def read_note(title: str) -> str: ...

@mcp.prompt()
def summarize_notes() -> str: ...
```

### 4. Run it

```python
mcp.run()   # uses the "stdio" transport by default
```

**stdio transport** means the client starts your script as a subprocess, writes JSON requests to its **stdin**, and reads JSON replies from its **stdout**.

⚠️ **Never `print()` in a stdio server.** Anything printed to stdout gets mixed into the protocol messages and breaks the connection. Use `logging` (it writes to stderr) for debug output.

## What happens on the wire

`test_client.py` runs the same steps a real AI app does:

1. **Launch**: start `python server.py` as a subprocess.
2. **Initialize (handshake)**: the client sends `initialize`; the server replies with its name and capabilities (tools, resources, prompts).
3. **Discover**: the client calls `tools/list`, `resources/templates/list`, and `prompts/list`.
4. **Use**: the client calls `tools/call`, `resources/read`, or `prompts/get`.

For example, a tool call looks like this as JSON-RPC:

```json
// client → server
{"jsonrpc": "2.0", "id": 3, "method": "tools/call",
 "params": {"name": "add", "arguments": {"a": 2, "b": 3}}}

// server → client
{"jsonrpc": "2.0", "id": 3,
 "result": {"content": [{"type": "text", "text": "5.0"}]}}
```

In a real AI app, the **model** sees the tool list in step 3, decides on its own to call `add` when you ask "what's 2 + 3?", and the app sends the request for it.

## Use it from a real AI app

### Claude Code

```powershell
claude mcp add simple-demo -- C:\Users\<you>\source\repos\MCP_server_python\.venv\Scripts\python.exe C:\Users\<you>\source\repos\MCP_server_python\server.py
```

Then start `claude`, type `/mcp` to check that it is connected, and ask something like *"save a note called todo that says learn MCP"*.

### Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "simple-demo": {
      "command": "C:\\Users\\<you>\\source\\repos\\MCP_server_python\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\<you>\\source\\repos\\MCP_server_python\\server.py"]
    }
  }
}
```

Restart Claude Desktop and the tools appear in the tools menu.

### VS Code (Copilot agent mode)

Create `.vscode/mcp.json` in this folder:

```json
{
  "servers": {
    "simple-demo": {
      "type": "stdio",
      "command": "${workspaceFolder}\\.venv\\Scripts\\python.exe",
      "args": ["${workspaceFolder}\\server.py"]
    }
  }
}
```

> Use **full paths** to the venv's `python.exe` so the app uses the Python that has `mcp` installed.

## Exercises to learn more

1. Add a `multiply` tool, then restart the client and watch it show up.
2. Make `save_note` write to a JSON file so notes survive a restart (they are only kept in memory right now).
3. Add a tool that calls a web API, such as the weather for a city.
4. Switch to HTTP: change `mcp.run()` to `mcp.run(transport="streamable-http")` to serve over the network instead of stdio.

## Learn more

- MCP docs: https://modelcontextprotocol.io
- Python SDK: https://github.com/modelcontextprotocol/python-sdk
