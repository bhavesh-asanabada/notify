# Quick Start Guide

## Prerequisites Check

Before starting, ensure you have:

- [ ] Python 3.9+ installed
- [ ] Redis installed and running
- [ ] Twilio account (free trial works)
- [ ] Google Cloud project with Calendar API enabled

## Step-by-Step Setup (5 minutes)

### 1. Environment Variables (2 min)

Copy the example file:

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:

```env
TWILIO_ACCOUNT_SID=your-twilio-sid-here
TWILIO_AUTH_TOKEN=your-twilio-token-here
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
```

### 2. Create Admin User (1 min)

```bash
python manage.py createsuperuser
# Enter username, email, and password
```

### 3. Start Services (1 min)

**Terminal 1 - Django:**

```bash
python manage.py runserver
```

**Terminal 2 - Celery Worker:**

```bash
celery -A notify worker -l info
```

**Terminal 3 - Celery Beat:**

```bash
celery -A notify beat -l info
```

### 4. Connect Google Calendar (1 min)

1. Visit: http://localhost:8000/admin
2. Login with your superuser credentials
3. Visit: http://localhost:8000/calendar/authorize
4. Authorize Google Calendar access

### 5. Test WhatsApp (Optional)

Join Twilio sandbox first (text "join [code]" to sandbox number), then:

```bash
python manage.py test_whatsapp "+14155552671" --message "Hello from Notify!"
```

## Quick Test

1. Create a calendar event in Google Calendar with:

   - Title: "Test Event"
   - Description: `notify.phone[YOUR_PHONE_NUMBER]`
   - Reminder: 5 minutes before
   - Start time: 10 minutes from now
2. Wait for hourly sync or manually trigger:

   ```bash
   python manage.py shell
   >>> from calendar_sync.tasks import sync_all_calendars
   >>> sync_all_calendars.delay()
   ```
3. Check Django admin for scheduled notifications:
   http://localhost:8000/admin/notifications/schedulednotification/
4. Wait for the reminder time and check your WhatsApp!

## Troubleshooting

**Celery not running?**

```bash
# Check if Redis is running
redis-cli ping  # Should return PONG
```

**OAuth error?**

- Check redirect URI matches exactly in Google Cloud Console
- Must be: `http://localhost:8000/calendar/oauth2callback`

**WhatsApp not sending?**

- Verify you joined Twilio sandbox
- Check phone number format: `+[country code][number]`
- View errors in admin: http://localhost:8000/admin/notifications/notificationerror/

## Next Steps

- Add more calendar events with `notify.phone[]` in descriptions
- Monitor notifications in Django admin
- Check Celery worker logs for debugging
- Read full README.md for advanced configuration

## Getting Credentials

### Twilio (2 minutes)

1. Sign up: https://www.twilio.com/try-twilio
2. Go to Console Dashboard
3. Copy Account SID and Auth Token
4. Go to Messaging → Try it out → Send a WhatsApp message
5. Follow sandbox join instructions

### Google Calendar API (3 minutes)

1. Go to: https://console.cloud.google.com/
2. Create new project or select existing
3. Enable Google Calendar API:
   - APIs & Services → Library → Search "Calendar" → Enable
4. Create OAuth credentials:
   - APIs & Services → Credentials → Create Credentials → OAuth client ID
   - Application type: Web application
   - Authorized redirect URIs: `http://localhost:8000/calendar/oauth2callback`
5. Copy Client ID and Client Secret

## Sample Calendar Event

```
Title: Team Meeting

Description:
Weekly team sync to discuss project progress and blockers.

notify.phone[+14155552671, +19175551234]

Agenda:
- Sprint review
- Planning next week
- Q&A

Location: Conference Room A

Reminders:
- 15 minutes before (popup)
- 1 day before (email)
```

The system will send WhatsApp messages 15 minutes before and 1 day before the meeting to both phone numbers!
