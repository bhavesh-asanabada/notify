from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import ScheduledNotification, SentNotification, NotificationError
from .services import whatsapp_service
from calendar_sync.models import CalendarEvent
import logging

logger = logging.getLogger(__name__)


@shared_task
def send_whatsapp_notification(scheduled_notification_id: int):
    """
    Send a WhatsApp notification for a scheduled reminder.
    This task is scheduled to run at the notification_time via ETA.

    Args:
        scheduled_notification_id: ScheduledNotification ID
    """
    try:
        notification = ScheduledNotification.objects.get(
            id=scheduled_notification_id)
        event = notification.event

        # Check if already sent
        if notification.status == 'sent':
            logger.warning(f"Notification {notification.id} already sent")
            return

        # Check if event was cancelled
        if event.status == 'cancelled':
            logger.info(
                f"Event {event.summary} was cancelled, skipping notification")
            notification.status = 'cancelled'
            notification.save()
            return

        # Format the reminder message
        minutes_until = int(
            (event.start_time - timezone.now()).total_seconds() / 60)
        message = whatsapp_service.format_event_reminder_message(
            event_summary=event.summary,
            event_start=event.start_time.strftime('%B %d, %Y at %I:%M %p'),
            event_location=event.location if event.location else None,
            minutes_until=max(0, minutes_until)
        )

        # Send WhatsApp message
        result = whatsapp_service.send_message(
            to_number=notification.phone_number,
            body=message
        )

        if result['success']:
            # Create sent notification record
            SentNotification.objects.create(
                scheduled_notification=notification,
                twilio_message_sid=result['message_sid'],
                phone_number=notification.phone_number,
                message_body=message,
                delivery_status='sent'
            )

            # Update scheduled notification status
            notification.status = 'sent'
            notification.save()

            logger.info(
                f"✅ Sent notification for '{event.summary}' to {notification.phone_number} "
                f"(SID: {result['message_sid']})"
            )
            return f"Notification sent successfully: {result['message_sid']}"
        else:
            # Log error
            NotificationError.objects.create(
                event=event,
                error_type='api',
                error_message=result['error_message'],
                phone_number=notification.phone_number,
                field_value=result.get('error_code')
            )

            notification.status = 'failed'
            notification.save()

            logger.error(
                f"❌ Failed to send notification for '{event.summary}' to {notification.phone_number}: "
                f"{result['error_code']} - {result['error_message']}"
            )
            return f"Failed to send notification: {result['error_message']}"

    except ScheduledNotification.DoesNotExist:
        logger.error(
            f"Scheduled notification {scheduled_notification_id} not found")
    except Exception as e:
        logger.error(f"Error sending WhatsApp notification: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())


@shared_task
def cleanup_old_notifications():
    """
    Clean up old sent notifications and scheduled notifications from past events.
    Runs daily at 2 AM via Celery Beat.
    """
    try:
        cutoff_date = timezone.now() - timedelta(days=30)

        # Delete old sent notifications (older than 30 days)
        deleted_sent = SentNotification.objects.filter(
            sent_at__lt=cutoff_date).delete()

        # Delete old scheduled notifications from past events
        deleted_scheduled = ScheduledNotification.objects.filter(
            notification_time__lt=cutoff_date
        ).delete()

        # Delete old resolved errors
        deleted_errors = NotificationError.objects.filter(
            created_at__lt=cutoff_date,
            resolved=True
        ).delete()

        logger.info(
            f"Cleanup complete: {deleted_sent[0]} sent notifications, "
            f"{deleted_scheduled[0]} scheduled notifications, "
            f"{deleted_errors[0]} resolved errors"
        )

        return "Cleanup completed successfully"

    except Exception as e:
        logger.error(f"Error during cleanup: {str(e)}")


@shared_task
def update_message_status(message_sid: str):
    """
    Update the delivery status of a sent message.
    Can be called from status callback webhook.

    Args:
        message_sid: Twilio message SID
    """
    try:
        sent_notification = SentNotification.objects.get(
            twilio_message_sid=message_sid)

        # Fetch current status from Twilio
        status_info = whatsapp_service.get_message_status(message_sid)

        if status_info['success']:
            sent_notification.delivery_status = status_info['status']

            # Update timestamps if available
            if status_info['status'] == 'delivered' and not sent_notification.delivered_at:
                sent_notification.delivered_at = timezone.now()
            elif status_info['status'] == 'read' and not sent_notification.read_at:
                sent_notification.read_at = timezone.now()
            elif status_info['status'] == 'failed':
                sent_notification.error_code = status_info.get('error_code')
                sent_notification.error_message = status_info.get(
                    'error_message')

            sent_notification.save()
            logger.info(
                f"Updated status for message {message_sid}: {status_info['status']}")
        else:
            logger.error(
                f"Failed to fetch status for message {message_sid}: {status_info.get('error')}")

    except SentNotification.DoesNotExist:
        logger.error(f"Sent notification with SID {message_sid} not found")
    except Exception as e:
        logger.error(f"Error updating message status: {str(e)}")
