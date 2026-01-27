# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Model Context Protocol (MCP) server that provides Google Calendar integration. It's a Python-based MCP server that exposes calendar operations (list, search, create events) as MCP tools for AI assistants to use.

## Architecture

### Core Components

**server.py** - Main MCP server implementation
- Single-file architecture using the `mcp` Python library
- Implements MCP server using stdio transport (`stdio_server`)
- Defines 5 tools via `@app.list_tools()`: list_events, get_event, search_events, create_event, list_calendars
- Handles tool invocations via `@app.call_tool()` decorator
- Uses global `calendar_service` singleton for Google API client

**Authentication Flow** (server.py:31-66)
- Lazy initialization: `get_calendar_service()` creates service on first tool call
- OAuth2 credentials stored in `~/.config/google-calendar-mcp/credentials.json`
- Access/refresh tokens cached in `~/.config/google-calendar-mcp/token.json`
- On first run or expired token: launches browser OAuth flow via `InstalledAppFlow.run_local_server()`
- Scopes: calendar.readonly + calendar.events (defined at server.py:22-23)

**Tool Implementation Pattern**
- All tools return `list[types.TextContent]` with JSON-serialized responses
- Default calendar_id is 'primary' for most operations
- Time ranges default to "now until end of day" for list_events
- max_results capped at 250 to prevent API abuse
- Errors caught and returned as text (HttpError and generic Exception)

### Key Design Decisions

1. **Synchronous Google API + Async MCP**: Google Calendar API calls are synchronous but wrapped in async MCP handlers. This works because the MCP framework handles the async context.

2. **Global Service Instance**: The `calendar_service` is a module-level global, initialized once and reused. No connection pooling or per-request auth.

3. **Minimal Error Handling**: Errors are caught broadly and returned as text. No retry logic or detailed error categorization.

4. **ISO 8601 Time Format**: All datetime parameters expect ISO 8601 strings. The server adds 'Z' suffix for UTC times when generating defaults.

## Development Commands

### Install Dependencies
```bash
pip install -r requirements.txt
```
On systems with externally-managed Python (like Manjaro):
```bash
pip install -r requirements.txt --break-system-packages
```

### Run the Server
```bash
python server.py
```
Note: MCP servers use stdio transport - they're not meant to be run directly for testing. They're invoked by MCP clients (Claude Desktop, etc.).

### Test Setup
```bash
python test_setup.py
```
Validates: dependencies installed, credentials file exists, OAuth flow works, can fetch calendar events.

### Setup Script
```bash
bash setup.sh
```
Creates config directory, installs dependencies, prints setup instructions.

## Configuration

### MCP Client Configuration
Add to MCP client config (e.g., Claude Desktop config):
```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```
Use absolute paths - MCP clients may have different working directories.

### Google Cloud Setup Required
Before first use:
1. Create Google Cloud project
2. Enable Google Calendar API
3. Create OAuth 2.0 credentials (Desktop app type)
4. Download credentials JSON → save as `~/.config/google-calendar-mcp/credentials.json`
5. Configure OAuth consent screen (can use "Testing" mode for personal use)

## Testing Strategy

This project uses manual testing via `test_setup.py` rather than unit tests:
- No pytest or unittest files
- `test_setup.py` performs integration testing: checks dependencies, credentials, runs OAuth flow, makes real API call
- To verify changes: run `test_setup.py` and ensure it completes successfully

## Common Modification Patterns

### Adding a New Tool
1. Add tool definition to `list_tools()` return list (server.py:72-194)
2. Add handler case to `call_tool()` (server.py:197-381)
3. Follow existing pattern: parse arguments, call Google Calendar API, return TextContent with JSON

### Modifying Time Defaults
Default time ranges are set in `call_tool()` for list_events (server.py:204-213):
- time_min defaults to `datetime.utcnow().isoformat() + 'Z'`
- time_max defaults to end of day (23:59:59)

### Changing OAuth Scopes
Update SCOPES constant (server.py:22-23) then delete `~/.config/google-calendar-mcp/token.json` to force re-authentication with new scopes.

## Important Constraints

- **Python 3.7+** required (uses async/await, type hints)
- **No cross-platform credential paths**: Uses Unix-style `~/.config/` - won't work on Windows without modification
- **No concurrent request handling**: Global service instance is not thread-safe
- **No rate limiting**: Relies on Google Calendar API quotas
- **Stdio transport only**: Cannot be accessed via HTTP

## Dependencies

Key dependencies (from requirements.txt):
- `mcp>=1.25.0` - Model Context Protocol framework
- `google-auth*` packages - OAuth2 and Google API authentication
- `google-api-python-client>=2.110.0` - Google Calendar API client

Note: `mcp>=1.25.0` specifically required (was recently bumped from 1.1.2 due to security finding per PR #1).
