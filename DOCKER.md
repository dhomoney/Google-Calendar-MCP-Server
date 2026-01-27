# Docker Deployment Guide

This guide explains how to run the Google Calendar MCP Server in Docker using pre-authenticated credentials.

## Prerequisites

**You must authenticate locally before using Docker.** The Docker setup uses volume-mounted credentials, so you need to authenticate once on your host machine:

1. Ensure you have Google OAuth2 credentials:
   - Create a Google Cloud project
   - Enable Google Calendar API
   - Create OAuth 2.0 credentials (Desktop app type)
   - Download credentials JSON → save as `~/.config/google-calendar-mcp/credentials.json`

2. Authenticate locally (one-time):
   ```bash
   python server.py
   ```
   This will open a browser window for OAuth authentication and save your token to `~/.config/google-calendar-mcp/token.json`.

3. Verify credentials exist:
   ```bash
   ls -la ~/.config/google-calendar-mcp/
   ```
   You should see both `credentials.json` and `token.json`.

## Quick Start

Once you have authenticated locally:

```bash
# Build the Docker image
docker-compose build

# Start the container
docker-compose up -d

# Verify it's running
docker-compose ps
```

## Detailed Setup

### 1. Build the Docker Image

```bash
docker-compose build
```

This creates an image with:
- Python 3.11-slim base
- All required dependencies from `requirements.txt`
- Non-root user (uid 1000) for security
- Environment variables configured for credential paths

### 2. Start the Container

```bash
docker-compose up -d
```

The container will:
- Mount your credentials from `~/.config/google-calendar-mcp/` to `/config` inside the container
- Run as a persistent background service
- Automatically restart unless explicitly stopped
- Use resource limits (256M memory, 0.5 CPU)

### 3. Verify Container Status

```bash
# Check container is running
docker-compose ps

# View logs
docker logs google-calendar-mcp

# Verify credentials are mounted
docker exec google-calendar-mcp ls -la /config
```

You should see both `credentials.json` and `token.json` in `/config`.

### 4. Test MCP Communication

Test the stdio transport:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | docker exec -i google-calendar-mcp python -u server.py
```

Expected response: JSON with 5 tools (list_events, get_event, search_events, create_event, list_calendars).

## MCP Client Configuration

Configure your MCP client (e.g., Claude Desktop) to use the Dockerized server.

### Claude Desktop Configuration

Edit your Claude Desktop MCP config file:
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Linux**: `~/.config/Claude/claude_desktop_config.json`

Add or update the `mcpServers` section:

```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "docker",
      "args": ["exec", "-i", "google-calendar-mcp", "python", "-u", "server.py"]
    }
  }
}
```

**Important flags:**
- `-i`: Interactive mode (keeps stdin open for MCP stdio transport)
- `-u`: Unbuffered Python output (critical for real-time communication)

### Restart Your MCP Client

After updating the config:
1. Completely quit Claude Desktop (or your MCP client)
2. Restart the application
3. The MCP server should now be available

### Verify Integration

Ask Claude to interact with your calendar:
- "List my calendar events for today"
- "What meetings do I have this week?"
- "Create a test event tomorrow at 2pm"

## Container Management

### View Logs
```bash
docker logs google-calendar-mcp
docker logs -f google-calendar-mcp  # Follow logs in real-time
```

### Restart Container
```bash
docker-compose restart
```

### Stop Container
```bash
docker-compose stop
```

### Start Stopped Container
```bash
docker-compose start
```

### Remove Container (keeps image)
```bash
docker-compose down
```

### Rebuild After Code Changes
```bash
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## Troubleshooting

### Container Won't Start

**Check logs:**
```bash
docker logs google-calendar-mcp
```

**Common issues:**
- Missing credentials: Ensure `~/.config/google-calendar-mcp/credentials.json` exists
- Permission errors: Check file permissions on credentials directory
- Port conflicts: MCP uses stdio, not ports, so this shouldn't occur

### "Credentials not found" Error

**Verify credentials are mounted:**
```bash
docker exec google-calendar-mcp ls -la /config
```

If empty, check:
- Host path exists: `ls -la ~/.config/google-calendar-mcp/`
- Docker Compose file uses correct path: `${HOME}/.config/google-calendar-mcp:/config`
- Environment variable `$HOME` is set correctly

### Token Refresh Issues

The container needs write access to refresh expired tokens.

**Check volume mount is read-write (not `:ro`):**
```bash
docker inspect google-calendar-mcp | grep -A 5 Mounts
```

**Manually refresh token:**
```bash
# Remove old token
rm ~/.config/google-calendar-mcp/token.json

# Re-authenticate locally
python server.py

# Restart container to pick up new token
docker-compose restart
```

### MCP Client Can't Connect

**Verify container is running:**
```bash
docker-compose ps
```

**Test stdio manually:**
```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | docker exec -i google-calendar-mcp python -u server.py
```

**Check MCP client config:**
- Ensure container name matches: `google-calendar-mcp`
- Verify command uses `-i` flag for interactive mode
- Confirm `-u` flag for unbuffered Python output

**Restart MCP client:**
- Completely quit the application (not just close window)
- Restart and try again

### Permission Errors Inside Container

Container runs as user `mcp` (uid 1000). If your host user has a different UID:

**Option 1: Rebuild with your UID**
Edit `Dockerfile`:
```dockerfile
RUN useradd -m -u YOUR_UID -s /bin/bash mcp && \
    chown -R mcp:mcp /app /config
```

**Option 2: Fix host permissions**
```bash
chmod 644 ~/.config/google-calendar-mcp/*.json
```

### "Invalid grant" or OAuth Errors

Token may be expired or scopes changed.

**Re-authenticate:**
```bash
rm ~/.config/google-calendar-mcp/token.json
python server.py  # Complete OAuth flow again
docker-compose restart
```

### Container Uses Too Much Memory

Adjust resource limits in `docker-compose.yaml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '0.5'
      memory: 128M  # Reduced from 256M
```

Then rebuild:
```bash
docker-compose down
docker-compose up -d
```

## Security Considerations

### Credentials Storage
- Credentials are stored on the **host**, not in the Docker image
- Volume mount provides secure access without embedding secrets
- Never commit `credentials.json` or `token.json` to version control

### Non-Root User
- Container runs as non-root user `mcp` (uid 1000)
- Limits potential security impact if container is compromised

### Network Isolation
- MCP uses stdio transport (no network ports exposed)
- Container only needs outbound HTTPS to Google Calendar API
- No inbound network access required

## Advanced Configuration

### Custom Credential Paths

Override default paths with environment variables:

```yaml
# docker-compose.yaml
environment:
  - GOOGLE_CALENDAR_CREDENTIALS_PATH=/custom/path/credentials.json
  - GOOGLE_CALENDAR_TOKEN_PATH=/custom/path/token.json

volumes:
  - /your/custom/path:/custom/path
```

### Multiple Calendar Accounts

Run separate containers for different Google accounts:

```yaml
# docker-compose.yaml
services:
  calendar-personal:
    build: .
    container_name: calendar-personal
    stdin_open: true
    tty: true
    volumes:
      - ${HOME}/.config/google-calendar-mcp-personal:/config

  calendar-work:
    build: .
    container_name: calendar-work
    stdin_open: true
    tty: true
    volumes:
      - ${HOME}/.config/google-calendar-mcp-work:/config
```

Configure each in your MCP client with different container names.

### Using Docker Run Instead of Compose

```bash
# Build
docker build -t google-calendar-mcp .

# Run
docker run -d \
  --name google-calendar-mcp \
  -v ~/.config/google-calendar-mcp:/config \
  -e GOOGLE_CALENDAR_CREDENTIALS_PATH=/config/credentials.json \
  -e GOOGLE_CALENDAR_TOKEN_PATH=/config/token.json \
  --restart unless-stopped \
  -it \
  google-calendar-mcp
```

## Support

For issues specific to:
- **Docker setup**: Check this guide and troubleshooting section
- **Google Calendar API**: See [Google Calendar API documentation](https://developers.google.com/calendar/api/guides/overview)
- **MCP protocol**: See [Model Context Protocol documentation](https://modelcontextprotocol.io/)
- **Server code**: See main README.md and CLAUDE.md
