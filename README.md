# Gmail MCP Server

Production-ready MCP server for Gmail API integration with HomePilot AI.

## Architecture

```
HomePilot AI  ──JSON-RPC──▶  gmail-mcp-server (:9107)  ──OAuth──▶  Gmail API
```

Direct integration — no intermediate routers or proxies. Register this server in HomePilot and your persona gets full Gmail access.

## Setup

### 1. Google Cloud Console

1. Create a project at https://console.cloud.google.com
2. Enable the **Gmail API**
3. Create **OAuth 2.0 credentials** → Application type: **Desktop app**
4. Download the JSON and save as `data/google_client_secret.json`

### 2. Configure

```bash
cp .env.example .env
make generate-key          # prints a Fernet key
# Paste the key into .env as GMAIL_MCP_TOKEN_KEY
```

### 3. Run

```bash
make install
make run
# Server starts at http://localhost:9107
```

### 4. Register with HomePilot

- **Name:** `gmail-mcp-server`
- **URL:** `http://localhost:9107/rpc`

### 5. Authenticate

From your persona, call `gmail.auth.begin_oauth` → open the URL → approve → call `gmail.auth.finish_oauth` with the code. Done.

## Tools

### Authentication

| Tool | Description |
|---|---|
| `gmail.auth.begin_oauth` | Returns Google authorization URL |
| `gmail.auth.finish_oauth` | Exchanges code for tokens (encrypted + stored) |
| `gmail.auth.status` | Check if authenticated |
| `gmail.auth.logout` | Clear stored tokens |

### Gmail Operations

| Tool | Description |
|---|---|
| `gmail.messages.list_inbox` | List inbox with headers + snippets |
| `gmail.messages.search` | Search with Gmail query syntax |
| `gmail.messages.get` | Full message: headers, body, labels |
| `gmail.messages.send` | Send with CC, BCC, reply threading |

## API

```bash
# Health check
curl http://localhost:9107/health

# List tools
curl -X POST http://localhost:9107/rpc \
  -H "Content-Type: application/json" \
  -d '{"id":1, "method":"tools/list", "params":{}}'

# Check auth status
curl -X POST http://localhost:9107/rpc \
  -H "Content-Type: application/json" \
  -d '{"id":2, "method":"tools/call", "params":{"name":"gmail.auth.status","arguments":{}}}'
```

## Docker

```bash
# Set your token key in the environment
export GMAIL_MCP_TOKEN_KEY=$(make generate-key)

# Build and run
make docker-up

# View logs
make docker-logs
```

## Security

- **Encrypted tokens** — Fernet symmetric encryption at rest
- **No embedded secrets** — all credentials via env vars or local files
- **Non-root container** — Docker runs as unprivileged `mcp` user
- **Auto-refresh** — expired OAuth tokens refresh transparently
- **Clean logout** — `gmail.auth.logout` wipes stored tokens

## Project Structure

```
gmail-mcp-server/
├── src/gmail_mcp/
│   ├── main.py              # Entry point
│   ├── config.py            # Settings from env vars
│   ├── logging.py           # Structured logging
│   ├── rpc/
│   │   ├── server.py        # FastAPI JSON-RPC endpoint
│   │   └── types.py         # ToolDef, content helpers
│   ├── auth/
│   │   ├── oauth.py         # Google OAuth installed-app flow
│   │   ├── token_store.py   # Fernet-encrypted file storage
│   │   └── scopes.py        # Gmail API scopes
│   ├── gmail/
│   │   ├── client.py        # Gmail API service builder
│   │   └── mime.py          # Email MIME construction
│   └── tools/
│       ├── tools_auth.py    # Auth MCP tools
│       └── tools_gmail.py   # Gmail MCP tools
├── tests/
├── docker/
├── data/                    # Tokens + client secret (gitignored)
├── pyproject.toml
├── Makefile
└── .env.example
```

## License

MIT
