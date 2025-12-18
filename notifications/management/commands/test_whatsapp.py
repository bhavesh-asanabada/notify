from django.core.management.base import BaseCommand
from notifications.services import whatsapp_service


class Command(BaseCommand):
    help = 'Send a test WhatsApp message via Twilio'

    def add_arguments(self, parser):
        parser.add_argument('phone_number', type=str,
                            help='Phone number in E.164 format (e.g., +14155552671)')
        parser.add_argument(
            '--message', type=str, default='Test message from Notify app', help='Message to send')

    def handle(self, *args, **options):
        phone_number = options['phone_number']
        message = options['message']

        self.stdout.write(self.style.WARNING(
            f'Sending test message to {phone_number}...'))

        result = whatsapp_service.send_message(
            to_number=phone_number,
            body=message
        )

        if result['success']:
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ Message sent successfully!\n'
                    f'Message SID: {result["message_sid"]}'
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR(
                    f'❌ Failed to send message\n'
                    f'Error Code: {result["error_code"]}\n'
                    f'Error Message: {result["error_message"]}'
                )
            )
