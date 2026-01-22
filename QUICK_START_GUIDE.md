# Google Calendar MCP Server - Quick Start Guide

## What You Have

I've created a complete Google Calendar MCP server for your Docker environment. This will allow Claude to access your Google Calendar directly.

## Files Included

- `server.py` - The main MCP server implementation
- `requirements.txt` - Python dependencies
- `setup.sh` - Automated setup script
- `test_setup.py` - Test script to verify everything works
- `README.md` - Detailed documentation
- `.gitignore` - Protects your credentials from being committed

## Setup Steps (15-20 minutes)

### Step 1: Get Google Calendar API Credentials (10 min)

1. Go to https://console.cloud.google.com/
2. Create a new project or select existing one
3. Click "Enable APIs and Services"
4. Search for "Google Calendar API" and enable it
5. Go to "Credentials" tab
6. Click "Create Credentials" → "OAuth client ID"
7. If prompted, configure OAuth consent screen:
   - User Type: External (for personal) or Internal (for workspace)
   - App name: "Google Calendar MCP"
   - User support email: Your email
   - Developer contact: Your email
   - Save and continue through scopes (no special scopes needed)
   - Add yourself as a test user if in testing mode
8. Back to Create OAuth client ID:
   - Application type: "Desktop app"
   - Name: "Google Calendar MCP Desktop"
9. Click "Download JSON"

### Step 2: Install on Your System

```bash
# Copy the entire google-calendar-mcp folder to your local machine
# For example, to your home directory:
cd ~
# Copy the folder from downloads/outputs

# Navigate to the folder
cd google-calendar-mcp

# Create config directory
mkdir -p ~/.config/google-calendar-mcp

# Copy your downloaded credentials file
# Rename it to credentials.json and move it:
cp ~/Downloads/client_secret_*.json ~/.config/google-calendar-mcp/credentials.json

# Run the setup script
bash setup.sh
```

### Step 3: Test the Setup

```bash
# Run the test script
python test_setup.py
```

This will:
- Check all dependencies are installed
- Verify your credentials file exists
- Open a browser for OAuth authentication
- Test accessing your calendar
- Show a few upcoming events

### Step 4: Add to Your MCP Configuration

You need to add this server to your MCP Docker configuration. Based on your n8n experience, you'll want to add this to your MCP config file (likely in your Docker compose or MCP configuration):

```json
{
  "mcpServers": {
    "google-calendar": {
      "command": "python",
      "args": ["/absolute/path/to/google-calendar-mcp/server.py"]
    }
  }
}
```

**Important:** Use the absolute path to where you saved the server.py file.

### Step 5: Restart Your MCP Docker Instance

After updating the configuration, restart your MCP Docker container to load the new server.

## How to Use

Once connected, Claude will have access to these tools:

1. **list_events** - See your calendar for today or any date range
2. **search_events** - Search for specific meetings
3. **get_event** - Get details of a specific event
4. **create_event** - Add new calendar events
5. **list_calendars** - See all your calendars

## Examples

Once set up, you can ask Claude:
- "What's on my calendar for today?"
- "Show me all meetings with 'Akamai' next week"
- "Create a meeting tomorrow at 2pm for 1 hour called 'Prep for interview'"
- "What calendars do I have access to?"

## Troubleshooting

### "Credentials file not found"
- Make sure you saved the JSON to `~/.config/google-calendar-mcp/credentials.json`
- Check the path with: `ls -la ~/.config/google-calendar-mcp/`

### "Access blocked: This app's request is invalid"
- Make sure you configured the OAuth consent screen
- Add yourself as a test user
- Check that Google Calendar API is enabled

### "Module not found" errors
- Run: `pip install -r requirements.txt --break-system-packages`

### Authentication window doesn't open
- The script will show a URL - copy and paste it into your browser manually

## Security Notes

⚠️ **IMPORTANT:**
- Never commit or share your `credentials.json` file
- Never commit or share your `token.json` file
- The `.gitignore` file is configured to protect these
- These files contain sensitive authentication data

## Next Steps

After setup, you can:
1. Ask Claude to summarize your day
2. Search for specific meetings
3. Create calendar events through Claude
4. Integrate with your n8n workflows

## Support

If you run into issues:
1. Check the README.md for detailed documentation
2. Run test_setup.py to diagnose problems
3. Check Google Cloud Console for API quota limits
4. Verify OAuth consent screen is properly configured

---

**Created for David Homoney**
*Senior Sales Engineer at Apiiro*
*Preparing for Akamai Senior Solutions Engineer II (API Security) interview*
