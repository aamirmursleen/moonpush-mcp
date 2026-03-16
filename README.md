<div align="center">

# MoonPush MCP Server

### Upload and download files from AI agents via [moonpush.com](https://moonpush.com)

[![Live](https://img.shields.io/badge/🌐_Live-moonpush.com-000?style=for-the-badge)](https://moonpush.com)
[![MCP](https://img.shields.io/badge/MCP-Compatible-000?style=for-the-badge)](https://modelcontextprotocol.io)
[![Python](https://img.shields.io/badge/Python-3.10+-000?style=for-the-badge)](https://python.org)

</div>

---

An [MCP](https://modelcontextprotocol.io) server that lets Claude, GPT, and other AI agents upload and download files through [moonpush.com](https://moonpush.com).

## Tools

| Tool | What it does |
|------|-------------|
| `upload_file(path)` | Upload a file from disk. Returns a shareable download link. |
| `upload_text(content, filename)` | Upload text, code, or CSV as a file. Returns a download link. |
| `download_file(id_or_url, save_path?)` | Download a file by ID or URL. |

## Setup

### Claude Code

```bash
pip install "mcp[cli]"
claude mcp add moonpush python3 /path/to/server.py
```

### Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "moonpush": {
      "command": "python3",
      "args": ["/path/to/server.py"]
    }
  }
}
```

## Usage

Once connected, just ask Claude:

- *"Upload this file and give me a link"*
- *"Save this code as a file I can download"*
- *"Download the file at moonpush.com/api/dl/abc-123"*

## How it works

The server uses the [moonpush.com](https://moonpush.com) API:

```
POST https://moonpush.com/api/upload    → upload a file
GET  https://moonpush.com/api/dl/{id}   → download a file
```

Files auto-delete after 30 minutes. Up to 1 GB. No signup required.

Full API docs: [moonpush.com/llm.md](https://moonpush.com/llm.md)

## Requirements

- Python 3.10+
- `pip install "mcp[cli]"`
- No other dependencies (uses only `urllib`)

## License

MIT
