#!/usr/bin/env python3
"""
Test script for Google Calendar MCP Server
Run this to verify your setup is working correctly
"""

import os
import sys
from datetime import datetime, timedelta

def check_credentials():
    """Check if credentials file exists"""
    creds_path = os.path.expanduser('~/.config/google-calendar-mcp/credentials.json')
    if os.path.exists(creds_path):
        print("✓ Credentials file found")
        return True
    else:
        print("✗ Credentials file NOT found")
        print(f"  Please save your OAuth credentials to: {creds_path}")
        return False

def check_dependencies():
    """Check if required packages are installed"""
    required = ['mcp', 'google.oauth2', 'googleapiclient']
    missing = []
    
    for package in required:
        try:
            __import__(package)
            print(f"✓ {package} installed")
        except ImportError:
            print(f"✗ {package} NOT installed")
            missing.append(package)
    
    if missing:
        print("\nInstall missing packages with:")
        print("  pip install -r requirements.txt --break-system-packages")
        return False
    return True

def test_authentication():
    """Test authentication flow"""
    print("\nTesting authentication...")
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        
        SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']
        
        token_path = os.path.expanduser('~/.config/google-calendar-mcp/token.json')
        creds_path = os.path.expanduser('~/.config/google-calendar-mcp/credentials.json')
        
        creds = None
        if os.path.exists(token_path):
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
            print("✓ Found existing token")
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                print("Refreshing expired token...")
                creds.refresh(Request())
                print("✓ Token refreshed")
            else:
                print("\nNo valid token found. Starting OAuth flow...")
                print("A browser window will open for authentication.")
                flow = InstalledAppFlow.from_client_secrets_file(creds_path, SCOPES)
                creds = flow.run_local_server(port=0)
                print("✓ Authentication successful")
            
            # Save the token
            with open(token_path, 'w') as token:
                token.write(creds.to_json())
            print(f"✓ Token saved to {token_path}")
        
        # Test API call
        print("\nTesting Calendar API access...")
        service = build('calendar', 'v3', credentials=creds)
        
        # Get today's events
        now = datetime.utcnow().isoformat() + 'Z'
        end_of_day = (datetime.utcnow() + timedelta(days=1)).isoformat() + 'Z'
        
        events_result = service.events().list(
            calendarId='primary',
            timeMin=now,
            timeMax=end_of_day,
            maxResults=5,
            singleEvents=True,
            orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        print(f"✓ Successfully retrieved {len(events)} events")
        
        if events:
            print("\nUpcoming events:")
            for event in events[:3]:
                start = event['start'].get('dateTime', event['start'].get('date'))
                print(f"  - {event.get('summary', 'No title')} at {start}")
        else:
            print("  No events found for today")
        
        return True
        
    except Exception as e:
        print(f"✗ Authentication failed: {e}")
        return False

def main():
    print("Google Calendar MCP Server - Setup Test")
    print("=" * 50)
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    deps_ok = check_dependencies()
    print()
    
    # Check credentials
    print("Checking credentials...")
    creds_ok = check_credentials()
    print()
    
    if not deps_ok or not creds_ok:
        print("\n❌ Setup incomplete. Please fix the issues above.")
        sys.exit(1)
    
    # Test authentication
    auth_ok = test_authentication()
    print()
    
    if auth_ok:
        print("=" * 50)
        print("✓ All tests passed!")
        print("\nYour Google Calendar MCP server is ready to use.")
        print("\nNext steps:")
        print("1. Add the server to your MCP configuration")
        print("2. Run: python server.py")
        print("=" * 50)
        sys.exit(0)
    else:
        print("\n❌ Authentication test failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
