from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import CalendarConnection, CalendarEvent
from .services import get_calendar_service
from notifications.parsers import parser
from notifications.models import ScheduledNotification, NotificationError
import logging

logger = logging.getLogger(__name__)


@shared_task
def sync_all_calendars():
    """
    Periodic task to sync all connected calendars.
    Runs every hour via Celery Beat.
    """
    connections = CalendarConnection.objects.all()
    logger.info(f"Syncing {connections.count()} calendar connections")

    for connection in connections:
        sync_calendar_events.delay(connection.id)

    return f"Triggered sync for {connections.count()} calendars"


@shared_task
def sync_calendar_events(connection_id: int):
    """
    Sync events from a specific calendar connection.

    Args:
        connection_id: CalendarConnection ID
    """
    try:
        connection = CalendarConnection.objects.get(id=connection_id)
        logger.info(f"Syncing calendar for user {connection.user.username}")

        # Create calendar service
        service = get_calendar_service(connection)

        # Refresh token if needed
        if connection.expiry and connection.expiry < timezone.now():
            connection = service.refresh_access_token(connection)
            if not connection:
                logger.error(
                    f"Failed to refresh token for user {connection.user.username}")
                return

        # Fetch upcoming events (next 7 days)
        events = service.fetch_upcoming_events(days_ahead=7)

        for event_data in events:
            process_calendar_event.delay(connection.id, event_data)

        logger.info(f"Queued {len(events)} events for processing")
        return f"Synced {len(events)} events"

    except CalendarConnection.DoesNotExist:
        logger.error(f"Calendar connection {connection_id} not found")
    except Exception as e:
        logger.error(f"Error syncing calendar {connection_id}: {str(e)}")


@shared_task
def process_calendar_event(connection_id: int, event_data: dict):
    """
    Process a single calendar event: save it and schedule notifications.

    Args:
        connection_id: CalendarConnection ID
        event_data: Event dictionary from Google Calendar API
    """
    try:
        connection = CalendarConnection.objects.get(id=connection_id)
        service = get_calendar_service(connection)

        # Parse event times
        start_time = service.parse_event_datetime(event_data.get('start', {}))
        end_time = service.parse_event_datetime(event_data.get('end', {}))

        # Check if event is in the past
        if start_time < timezone.now():
            logger.debug(f"Skipping past event: {event_data.get('summary')}")
            return

        # Create or update event
        event, created = CalendarEvent.objects.update_or_create(
            event_id=event_data['id'],
            defaults={
                'calendar_connection': connection,
                'summary': event_data.get('summary', 'Untitled Event'),
                'description': event_data.get('description', ''),
                'location': event_data.get('location', ''),
                'start_time': start_time,
                'end_time': end_time,
                'is_all_day': 'date' in event_data.get('start', {}),
                'reminders': event_data.get('reminders', {}),
                'status': event_data.get('status', 'confirmed'),
            }
        )

        action = "Created" if created else "Updated"
        logger.info(f"{action} event: {event.summary}")

        # Schedule notifications for this event
        schedule_event_notifications.delay(event.id)

    except Exception as e:
        logger.error(f"Error processing event: {str(e)}")


@shared_task
def schedule_event_notifications(event_id: int):
    """
    Schedule WhatsApp notifications for an event based on reminders and phone numbers.

    Args:
        event_id: CalendarEvent ID
    """
    try:
        event = CalendarEvent.objects.get(id=event_id)

        # Skip cancelled events
        if event.status == 'cancelled':
            logger.debug(f"Skipping cancelled event: {event.summary}")
            return

        # Parse phone numbers from description
        parse_result = parser.parse(event.description)
        phone_numbers = parse_result['phones']
        errors = parse_result['errors']

        # Log parsing errors
        for error in errors:
            NotificationError.objects.create(
                event=event,
                error_type=error['type'],
                error_message=error['message'],
                field_name=error.get('field'),
                field_value=error.get('value')
            )

        # If no phone numbers found, skip
        if not phone_numbers:
            logger.debug(f"No phone numbers found for event: {event.summary}")
            return

        # Get reminders for this event
        service = get_calendar_service(event.calendar_connection)
        reminders = service.get_event_reminders(
            event_data={'reminders': event.reminders})

        if not reminders:
            logger.debug(f"No reminders set for event: {event.summary}")
            return

        # Schedule notification for each phone number and reminder
        scheduled_count = 0
        for phone_number in phone_numbers:
            for reminder in reminders:
                # Calculate notification time
                reminder_minutes = reminder.get('minutes', 0)
                notification_time = event.start_time - \
                    timedelta(minutes=reminder_minutes)

                # Skip if notification time is in the past
                if notification_time < timezone.now():
                    logger.debug(
                        f"Skipping past notification time for {event.summary}")
                    continue

                # Create or update scheduled notification
                scheduled_notification, created = ScheduledNotification.objects.update_or_create(
                    event=event,
                    phone_number=phone_number,
                    reminder_minutes=reminder_minutes,
                    defaults={
                        'reminder_method': reminder.get('method', 'popup'),
                        'notification_time': notification_time,
                        'status': 'scheduled'
                    }
                )

                # Schedule Celery task to send at specific time
                from notifications.tasks import send_whatsapp_notification
                result = send_whatsapp_notification.apply_async(
                    args=[scheduled_notification.id],
                    eta=notification_time
                )

                # Save task ID for revocation if needed
                scheduled_notification.celery_task_id = result.id
                scheduled_notification.save()

                scheduled_count += 1
                logger.info(
                    f"Scheduled notification for {event.summary} to {phone_number} "
                    f"at {notification_time} (task: {result.id})"
                )

        return f"Scheduled {scheduled_count} notifications"

    except CalendarEvent.DoesNotExist:
        logger.error(f"Event {event_id} not found")
    except Exception as e:
        logger.error(f"Error scheduling notifications: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
