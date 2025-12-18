# Notify 📅 → 📱

> Automated WhatsApp notifications for your Google Calendar events

[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/) [![Django](https://img.shields.io/badge/django-4.2-green.svg)](https://www.djangoproject.com/) [![Celery](https://img.shields.io/badge/celery-5.4-brightgreen.svg)](https://docs.celeryproject.org/) [![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) 

A Django application that automatically sends WhatsApp notifications for Google Calendar events at their reminder times. Simply add phone numbers to event descriptions and let the system handle the rest.

## ✨ Features

- 📅 **Google Calendar Sync** - OAuth2 integration with automatic hourly syncing
- 📱 **WhatsApp Notifications** - Powered by Twilio WhatsApp API
- 🔔 **Smart Phone Parsing** - Extract phone numbers from event descriptions: `notify.phone[+1234567890]`
- ⏰ **Reminder-Based** - Honors Google Calendar's native reminder settings
- 🔄 **Background Processing** - Celery + Redis for reliable async tasks
- 📊 **Admin Dashboard** - Monitor notifications, events, and errors
- ✅ **International Support** - Validates phone numbers in E.164 format

## 🏗️ Architecture

```mermaid
flowchart LR
    GC["📅 Google Calendar"] -->|Sync Hourly| Django["⚙️ Django + Redis"]
    Django -->|Parse notify.phone| Celery["🔄 Celery Tasks<br/>(Scheduled)"]
    Celery -->|Send| Twilio["📤 Twilio<br/>WhatsApp API"]
    Twilio -->|Deliver| Users["📱 End Users"]
    
    style GC fill:#4285f4,color:#fff
    style Django fill:#0c4b33,color:#fff
    style Celery fill:#37814a,color:#fff
    style Twilio fill:#f22f46,color:#fff
    style Users fill:#25d366,color:#fff
```

**Tech Stack:** Django · Celery · Redis · PostgreSQL · Google Calendar API · Twilio

📖 [View Detailed Architecture](docs/ARCHITECTURE.md)

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Redis
- Twilio account
- Google Cloud project with Calendar API enabled

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/notify.git
cd notify

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Run migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Start services (3 terminals)
python manage.py runserver           # Terminal 1
celery -A notify worker -l info      # Terminal 2
celery -A notify beat -l info        # Terminal 3
```

📖 [Detailed Setup Guide](docs/QUICKSTART.md)

## 📝 Usage

### 1. Connect Google Calendar

Visit `http://localhost:8000/calendar/authorize` and authorize access to your calendar.

### 2. Add Phone Numbers to Events

In your Google Calendar event description, add:

```
Meeting with team

notify.phone[+14155552671, +19175551234]

Agenda: Q4 Planning
```

### 3. Set Reminders

Set reminders in Google Calendar as usual:

- 15 minutes before
- 1 hour before
- 1 day before

The system will automatically send WhatsApp notifications at those times to all specified phone numbers!

### 4. Monitor Notifications

Access Django admin at `http://localhost:8000/admin` to:

- View scheduled notifications
- Check delivery status
- Debug errors

## 📚 Documentation

- [Quick Start Guide](docs/QUICKSTART.md) - Get up and running in 5 minutes
- [Architecture](docs/ARCHITECTURE.md) - System design and data flow
- [API Documentation](docs/API.md) - API endpoints and Python SDK
- [Deployment Guide](docs/DEPLOYMENT.md) - Production deployment instructions
- [Code Summary](docs/CODE_SUMMARY.md) - Implementation details

## 🔧 Configuration

Key environment variables in `.env`:

```env
# Twilio
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886

# Google Calendar  
GOOGLE_CLIENT_ID=your-client-id
GOOGLE_CLIENT_SECRET=your-client-secret

# Celery & Redis
CELERY_BROKER_URL=redis://localhost:6379/0
```

See [`.env.example`](.env.example) for full configuration options.

## 🧪 Testing

```bash
# Test WhatsApp connection
python manage.py test_whatsapp "+14155552671" --message "Test"

# Run tests
python manage.py test

# Check Celery status
celery -A notify inspect active
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Django](https://www.djangoproject.com/) - Web framework
- [Celery](https://docs.celeryproject.org/) - Distributed task queue
- [Twilio](https://www.twilio.com/) - WhatsApp API
- [Google Calendar API](https://developers.google.com/calendar) - Calendar integration

## 📧 Support

For issues and questions:

- 🐛 [Report bugs](https://github.com/yourusername/notify/issues)
- 💡 [Request features](https://github.com/yourusername/notify/issues)
- 📖 [Read documentation](docs/)

## 🗺️ Roadmap

- [ ] Support for multiple calendars per user
- [ ] Custom message templates
- [ ] Support for WhatsApp Business API (official)
- [ ] Web UI for non-admin users
- [ ] SMS fallback option
- [ ] Support for other calendar providers (Outlook, iCal)
- [ ] Mobile app integration

---

<div align="center">
Made with ❤️ by <a href="https://github.com/yourusername">Your Name</a>
</div>
