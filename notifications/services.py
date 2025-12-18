from django.conf import settings
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
import logging

logger = logging.getLogger(__name__)


class WhatsAppService:
    """
    Service for sending WhatsApp messages via Twilio API.
    """

    def __init__(self):
        """Initialize Twilio client with credentials from settings."""
        self.account_sid = settings.TWILIO_ACCOUNT_SID
        self.auth_token = settings.TWILIO_AUTH_TOKEN
        self.from_number = settings.TWILIO_WHATSAPP_NUMBER

        if not self.account_sid or not self.auth_token:
            logger.warning(
                "Twilio credentials not configured. WhatsApp messaging will not work.")
            self.client = None
        else:
            self.client = Client(self.account_sid, self.auth_token)

    def send_message(self, to_number: str, body: str, status_callback: str = None) -> dict:
        """
        Send a WhatsApp message to a phone number.

        Args:
            to_number: E.164 formatted phone number (e.g., +14155552671)
            body: Message text to send
            status_callback: Optional webhook URL for delivery status updates

        Returns:
            Dictionary with message details:
            {
                'success': bool,
                'message_sid': str or None,
                'error_code': str or None,
                'error_message': str or None
            }
        """
        if not self.client:
            return {
                'success': False,
                'message_sid': None,
                'error_code': 'CONFIG_ERROR',
                'error_message': 'Twilio credentials not configured'
            }

        try:
            # Ensure phone number has whatsapp: prefix
            if not to_number.startswith('whatsapp:'):
                to_number = f'whatsapp:{to_number}'

            # Prepare message parameters
            message_params = {
                'from_': self.from_number,
                'to': to_number,
                'body': body
            }

            # Add status callback if provided
            if status_callback:
                message_params['status_callback'] = status_callback

            # Send message via Twilio
            message = self.client.messages.create(**message_params)

            logger.info(
                f"WhatsApp message sent successfully. SID: {message.sid}, To: {to_number}")

            return {
                'success': True,
                'message_sid': message.sid,
                'error_code': None,
                'error_message': None
            }

        except TwilioRestException as e:
            logger.error(f"Twilio API error: {e.code} - {e.msg}")
            return {
                'success': False,
                'message_sid': None,
                'error_code': str(e.code),
                'error_message': e.msg
            }

        except Exception as e:
            logger.error(
                f"Unexpected error sending WhatsApp message: {str(e)}")
            return {
                'success': False,
                'message_sid': None,
                'error_code': 'UNKNOWN_ERROR',
                'error_message': str(e)
            }

    def format_event_reminder_message(self, event_summary: str, event_start: str,
                                      event_location: str = None, minutes_until: int = None) -> str:
        """
        Format a reminder message for a calendar event.

        Args:
            event_summary: Event title
            event_start: Event start time (formatted string)
            event_location: Optional event location
            minutes_until: Minutes until event starts

        Returns:
            Formatted message string
        """
        message_parts = ["📅 *Calendar Reminder*\n"]

        if minutes_until is not None:
            if minutes_until == 0:
                message_parts.append("🔔 Your event is starting now!\n")
            else:
                message_parts.append(
                    f"🔔 Your event starts in {minutes_until} minutes\n")

        message_parts.append(f"\n*{event_summary}*\n")
        message_parts.append(f"⏰ {event_start}")

        if event_location:
            message_parts.append(f"\n📍 {event_location}")

        return "\n".join(message_parts)

    def get_message_status(self, message_sid: str) -> dict:
        """
        Get the current status of a sent message.

        Args:
            message_sid: Twilio message SID

        Returns:
            Dictionary with message status information
        """
        if not self.client:
            return {'success': False, 'error': 'Twilio client not configured'}

        try:
            message = self.client.messages(message_sid).fetch()
            return {
                'success': True,
                'status': message.status,
                'error_code': message.error_code,
                'error_message': message.error_message,
                'date_sent': message.date_sent,
                'date_updated': message.date_updated
            }
        except TwilioRestException as e:
            logger.error(f"Error fetching message status: {e.code} - {e.msg}")
            return {
                'success': False,
                'error': f"{e.code}: {e.msg}"
            }


# Singleton instance for easy import
whatsapp_service = WhatsAppService()
