from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.conf import settings
from .models import CalendarConnection
from .services import GoogleCalendarService
import logging

logger = logging.getLogger(__name__)


@login_required
def oauth_authorize(request):
    """Initiate OAuth2 flow to connect Google Calendar."""
    service = GoogleCalendarService()
    flow = service.get_oauth_flow(settings.GOOGLE_REDIRECT_URI)

    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'  # Force consent to get refresh token
    )

    # Store state in session for verification
    request.session['oauth_state'] = state

    return redirect(authorization_url)


@login_required
def oauth_callback(request):
    """Handle OAuth2 callback and save credentials."""
    # Verify state
    state = request.session.get('oauth_state')
    if not state:
        return HttpResponse("Error: Missing OAuth state", status=400)

    try:
        service = GoogleCalendarService()
        flow = service.get_oauth_flow(settings.GOOGLE_REDIRECT_URI)
        flow.fetch_token(authorization_response=request.build_absolute_uri())

        credentials = flow.credentials

        # Save or update calendar connection
        connection, created = CalendarConnection.objects.update_or_create(
            user=request.user,
            defaults={
                'access_token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'token_uri': credentials.token_uri,
                'client_id': credentials.client_id,
                'client_secret': credentials.client_secret,
                'scopes': credentials.scopes,
                'expiry': credentials.expiry
            }
        )

        action = "connected" if created else "updated"
        logger.info(f"Calendar {action} for user {request.user.username}")

        # Trigger initial sync (optional - can be done via Celery task)
        # from .tasks import sync_calendar_events
        # sync_calendar_events.delay(connection.id)

        return HttpResponse(f"✅ Google Calendar {action} successfully! You can close this window.")

    except Exception as e:
        logger.error(f"OAuth callback error: {str(e)}")
        return HttpResponse(f"Error: {str(e)}", status=400)


@login_required
def calendar_status(request):
    """Show calendar connection status."""
    try:
        connection = CalendarConnection.objects.get(user=request.user)
        return HttpResponse(f"✅ Calendar connected. Last synced: {connection.updated_at}")
    except CalendarConnection.DoesNotExist:
        return HttpResponse("❌ Calendar not connected. <a href='/calendar/authorize'>Connect now</a>")
