from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from django.conf import settings
from datetime import datetime, timedelta
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class GoogleCalendarService:
    """
    Service for interacting with Google Calendar API.
    """

    SCOPES = settings.GOOGLE_SCOPES

    def __init__(self, calendar_connection=None):
        """
        Initialize service with optional calendar connection.

        Args:
            calendar_connection: CalendarConnection model instance
        """
        self.calendar_connection = calendar_connection
        self.service = None

        if calendar_connection:
            self.service = self._build_service_from_connection(
                calendar_connection)

    def _build_service_from_connection(self, connection):
        """Build Google Calendar service from stored credentials."""
        try:
            creds = Credentials(
                token=connection.access_token,
                refresh_token=connection.refresh_token,
                token_uri=connection.token_uri,
                client_id=connection.client_id,
                client_secret=connection.client_secret,
                scopes=connection.scopes
            )

            return build('calendar', 'v3', credentials=creds)
        except Exception as e:
            logger.error(f"Error building calendar service: {str(e)}")
            return None

    def get_oauth_flow(self, redirect_uri: str) -> Flow:
        """
        Create OAuth2 flow for user authentication.

        Args:
            redirect_uri: Redirect URI for OAuth callback

        Returns:
            Google OAuth2 Flow object
        """
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
            },
            scopes=self.SCOPES,
            redirect_uri=redirect_uri
        )
        return flow

    def fetch_upcoming_events(self, days_ahead: int = 7, calendar_id: str = 'primary') -> list:
        """
        Fetch upcoming calendar events.

        Args:
            days_ahead: Number of days to look ahead
            calendar_id: Calendar ID to fetch from (default: 'primary')

        Returns:
            List of event dictionaries
        """
        if not self.service:
            logger.error("Calendar service not initialized")
            return []

        try:
            # Calculate time range
            now = timezone.now()
            time_min = now.isoformat()
            time_max = (now + timedelta(days=days_ahead)).isoformat()

            # Fetch events
            events_result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                maxResults=100,
                singleEvents=True,  # Expand recurring events
                orderBy='startTime',
                fields='items(id,summary,description,location,start,end,reminders,status)'
            ).execute()

            events = events_result.get('items', [])
            logger.info(f"Fetched {len(events)} events from Google Calendar")

            return events

        except HttpError as e:
            logger.error(f"Google Calendar API error: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error fetching events: {str(e)}")
            return []

    def get_event_reminders(self, event: dict, calendar_id: str = 'primary') -> list:
        """
        Get reminders for an event, handling both custom and default reminders.

        Args:
            event: Event dictionary from Google Calendar API
            calendar_id: Calendar ID (for fetching default reminders)

        Returns:
            List of reminder dictionaries with 'method' and 'minutes' keys
        """
        reminders = event.get('reminders', {})

        # If event uses default reminders, fetch calendar's default settings
        if reminders.get('useDefault', False):
            return self._get_calendar_default_reminders(calendar_id)

        # Otherwise, return custom reminders
        return reminders.get('overrides', [])

    def _get_calendar_default_reminders(self, calendar_id: str = 'primary') -> list:
        """
        Fetch calendar's default reminder settings.

        Args:
            calendar_id: Calendar ID

        Returns:
            List of default reminder dictionaries
        """
        if not self.service:
            return []

        try:
            calendar = self.service.calendars().get(calendarId=calendar_id).execute()
            return calendar.get('defaultReminders', [])
        except HttpError as e:
            logger.error(f"Error fetching calendar default reminders: {e}")
            return []

    def parse_event_datetime(self, event_time: dict) -> datetime:
        """
        Parse event start/end time from Google Calendar format.

        Args:
            event_time: Dictionary with 'dateTime' or 'date' key

        Returns:
            Timezone-aware datetime object
        """
        # Check if it's a timed event or all-day event
        if 'dateTime' in event_time:
            # Parse ISO format datetime
            dt = datetime.fromisoformat(
                event_time['dateTime'].replace('Z', '+00:00'))
            return dt
        else:
            # All-day event - use date at 9 AM in event's timezone
            date_str = event_time['date']
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            # Make timezone aware (UTC)
            return timezone.make_aware(dt.replace(hour=9, minute=0))

    def refresh_access_token(self, connection):
        """
        Refresh expired access token.

        Args:
            connection: CalendarConnection model instance

        Returns:
            Updated connection or None if refresh failed
        """
        try:
            creds = Credentials(
                token=connection.access_token,
                refresh_token=connection.refresh_token,
                token_uri=connection.token_uri,
                client_id=connection.client_id,
                client_secret=connection.client_secret,
                scopes=connection.scopes
            )

            # Refresh if expired
            if creds.expired and creds.refresh_token:
                from google.auth.transport.requests import Request
                creds.refresh(Request())

                # Update connection with new token
                connection.access_token = creds.token
                connection.expiry = creds.expiry
                connection.save()

                logger.info(
                    f"Refreshed access token for user {connection.user.username}")
                return connection

            return connection

        except Exception as e:
            logger.error(f"Error refreshing access token: {str(e)}")
            return None


# Helper function to create service instance
def get_calendar_service(calendar_connection):
    """Factory function to create calendar service."""
    return GoogleCalendarService(calendar_connection)
