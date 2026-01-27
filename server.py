#!/usr/bin/env python3
"""
Google Calendar MCP Server
Provides tools to interact with Google Calendar API
"""

import os
import json
import asyncio
from datetime import datetime, timedelta
from typing import Any, Optional
import mcp.types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the token.json file.
SCOPES = ['https://www.googleapis.com/auth/calendar.readonly',
          'https://www.googleapis.com/auth/calendar.events']

app = Server("google-calendar-mcp")

# Global calendar service instance
calendar_service = None


def get_calendar_service():
    """Get or create the calendar service instance."""
    global calendar_service
    
    if calendar_service is not None:
        return calendar_service
    
    creds = None
    token_path = os.environ.get(
        'GOOGLE_CALENDAR_TOKEN_PATH',
        os.path.expanduser('~/.config/google-calendar-mcp/token.json')
    )
    credentials_path = os.environ.get(
        'GOOGLE_CALENDAR_CREDENTIALS_PATH',
        os.path.expanduser('~/.config/google-calendar-mcp/credentials.json')
    )
    
    # The token.json stores the user's access and refresh tokens
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                raise FileNotFoundError(
                    f"Credentials file not found at {credentials_path}. "
                    "Please download your OAuth2 credentials from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        os.makedirs(os.path.dirname(token_path), exist_ok=True)
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
    
    calendar_service = build('calendar', 'v3', credentials=creds)
    return calendar_service


@app.list_tools()
async def list_tools() -> list[types.Tool]:
    """List available Google Calendar tools."""
    return [
        types.Tool(
            name="list_events",
            description="List calendar events for a specified time range",
            inputSchema={
                "type": "object",
                "properties": {
                    "time_min": {
                        "type": "string",
                        "description": "Start time in ISO format (e.g., '2026-01-22T00:00:00Z'). Defaults to now."
                    },
                    "time_max": {
                        "type": "string",
                        "description": "End time in ISO format (e.g., '2026-01-23T23:59:59Z'). Defaults to end of today."
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of events to return (default: 10, max: 250)",
                        "default": 10
                    },
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID to query (default: 'primary')",
                        "default": "primary"
                    }
                }
            }
        ),
        types.Tool(
            name="get_event",
            description="Get details of a specific calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "The event ID"
                    },
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    }
                },
                "required": ["event_id"]
            }
        ),
        types.Tool(
            name="search_events",
            description="Search for calendar events by text query",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Text to search for in event summaries and descriptions"
                    },
                    "time_min": {
                        "type": "string",
                        "description": "Start time in ISO format"
                    },
                    "time_max": {
                        "type": "string",
                        "description": "End time in ISO format"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of events to return",
                        "default": 10
                    }
                },
                "required": ["query"]
            }
        ),
        types.Tool(
            name="create_event",
            description="Create a new calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "Event title/summary"
                    },
                    "start_time": {
                        "type": "string",
                        "description": "Start time in ISO format (e.g., '2026-01-22T10:00:00-06:00')"
                    },
                    "end_time": {
                        "type": "string",
                        "description": "End time in ISO format"
                    },
                    "description": {
                        "type": "string",
                        "description": "Event description (optional)"
                    },
                    "location": {
                        "type": "string",
                        "description": "Event location (optional)"
                    },
                    "attendees": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of attendee email addresses (optional)"
                    },
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    }
                },
                "required": ["summary", "start_time", "end_time"]
            }
        ),
        types.Tool(
            name="list_calendars",
            description="List all calendars accessible to the user",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[types.TextContent]:
    """Handle tool calls for Google Calendar operations."""
    try:
        service = get_calendar_service()
        
        if name == "list_events":
            # Set default time range if not provided
            time_min = arguments.get('time_min')
            time_max = arguments.get('time_max')
            
            if not time_min:
                time_min = datetime.utcnow().isoformat() + 'Z'
            if not time_max:
                # End of today
                end_of_day = datetime.utcnow().replace(hour=23, minute=59, second=59)
                time_max = end_of_day.isoformat() + 'Z'
            
            max_results = min(arguments.get('max_results', 10), 250)
            calendar_id = arguments.get('calendar_id', 'primary')
            
            events_result = service.events().list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            if not events:
                return [types.TextContent(
                    type="text",
                    text="No events found in the specified time range."
                )]
            
            result = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                summary = event.get('summary', 'No title')
                event_id = event.get('id')
                location = event.get('location', '')
                description = event.get('description', '')
                
                result.append({
                    'id': event_id,
                    'summary': summary,
                    'start': start,
                    'end': end,
                    'location': location,
                    'description': description
                })
            
            return [types.TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "get_event":
            event_id = arguments['event_id']
            calendar_id = arguments.get('calendar_id', 'primary')
            
            event = service.events().get(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
            return [types.TextContent(
                type="text",
                text=json.dumps(event, indent=2)
            )]
        
        elif name == "search_events":
            query = arguments['query']
            time_min = arguments.get('time_min')
            time_max = arguments.get('time_max')
            max_results = min(arguments.get('max_results', 10), 250)
            
            params = {
                'calendarId': 'primary',
                'q': query,
                'maxResults': max_results,
                'singleEvents': True,
                'orderBy': 'startTime'
            }
            
            if time_min:
                params['timeMin'] = time_min
            if time_max:
                params['timeMax'] = time_max
            
            events_result = service.events().list(**params).execute()
            events = events_result.get('items', [])
            
            if not events:
                return [types.TextContent(
                    type="text",
                    text=f"No events found matching '{query}'"
                )]
            
            result = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                summary = event.get('summary', 'No title')
                result.append({
                    'id': event.get('id'),
                    'summary': summary,
                    'start': start,
                    'location': event.get('location', ''),
                    'description': event.get('description', '')
                })
            
            return [types.TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        elif name == "create_event":
            calendar_id = arguments.get('calendar_id', 'primary')
            
            event = {
                'summary': arguments['summary'],
                'start': {
                    'dateTime': arguments['start_time'],
                },
                'end': {
                    'dateTime': arguments['end_time'],
                }
            }
            
            if 'description' in arguments:
                event['description'] = arguments['description']
            if 'location' in arguments:
                event['location'] = arguments['location']
            if 'attendees' in arguments:
                event['attendees'] = [{'email': email} for email in arguments['attendees']]
            
            created_event = service.events().insert(
                calendarId=calendar_id,
                body=event
            ).execute()
            
            return [types.TextContent(
                type="text",
                text=f"Event created: {created_event.get('htmlLink')}\n{json.dumps(created_event, indent=2)}"
            )]
        
        elif name == "list_calendars":
            calendars_result = service.calendarList().list().execute()
            calendars = calendars_result.get('items', [])
            
            result = []
            for calendar in calendars:
                result.append({
                    'id': calendar.get('id'),
                    'summary': calendar.get('summary'),
                    'description': calendar.get('description', ''),
                    'primary': calendar.get('primary', False),
                    'accessRole': calendar.get('accessRole')
                })
            
            return [types.TextContent(
                type="text",
                text=json.dumps(result, indent=2)
            )]
        
        else:
            return [types.TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]
    
    except HttpError as error:
        return [types.TextContent(
            type="text",
            text=f"An error occurred: {error}"
        )]
    except Exception as e:
        return [types.TextContent(
            type="text",
            text=f"Error: {str(e)}"
        )]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
