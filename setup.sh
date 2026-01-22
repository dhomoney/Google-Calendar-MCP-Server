#!/bin/bash

set -e

echo "Google Calendar MCP Server Setup"
echo "================================="
echo ""

# Create config directory
CONFIG_DIR="$HOME/.config/google-calendar-mcp"
mkdir -p "$CONFIG_DIR"

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt --break-system-packages

echo ""
echo "Setup Instructions:"
echo ""
echo "1. Get Google Calendar API credentials:"
echo "   - Go to https://console.cloud.google.com/"
echo "   - Create a project and enable Google Calendar API"
echo "   - Create OAuth 2.0 credentials (Desktop app)"
echo "   - Download the credentials JSON file"
echo ""
echo "2. Save credentials to:"
echo "   $CONFIG_DIR/credentials.json"
echo ""
echo "3. Test the server:"
echo "   python server.py"
echo ""
echo "   On first run, you'll be prompted to authorize access"
echo ""
echo "4. Add to your MCP configuration:"
echo "   Add the following to your MCP config file:"
echo ""
echo '   "google-calendar": {'
echo '     "command": "python",'
echo "     \"args\": [\"$(pwd)/server.py\"]"
echo '   }'
echo ""
echo "Setup complete! Follow the instructions above to continue."
