# Documentation Index

Welcome to the Notify documentation! This guide will help you understand, deploy, and extend the calendar-to-WhatsApp notification system.

## 📖 Documentation Structure

### Getting Started

- **[Quick Start Guide](QUICKSTART.md)** - Get up and running in 5 minutes
  - Installation steps
  - Basic configuration
  - First calendar connection
  - Testing your setup

### Technical Documentation

- **[Architecture](ARCHITECTURE.md)** - System design and technical overview
  - System overview diagram
  - Data flow diagrams
  - Component architecture
  - Database schema
  - Celery task architecture
  - Technology stack

- **[API Documentation](API.md)** - API endpoints and integration
  - Web endpoints
  - Management commands
  - Celery tasks
  - Python API (services)
  - Model API
  - Webhooks
  - Error codes

- **[Code Summary](CODE_SUMMARY.md)** - Implementation details
  - Project structure
  - Core components
  - Key features
  - Configuration
  - Testing utilities

### Deployment & Operations

- **[Deployment Guide](DEPLOYMENT.md)** - Production deployment
  - Traditional server (Ubuntu/Debian)
  - Docker deployment
  - Heroku deployment
  - AWS deployment
  - Post-deployment checklist
  - Security hardening
  - Scaling strategies

## 🎯 Quick Navigation

### I want to...

#### Set up for development
→ Start with [Quick Start Guide](QUICKSTART.md)

#### Understand the system
→ Read [Architecture](ARCHITECTURE.md)

#### Integrate with the API
→ Check [API Documentation](API.md)

#### Deploy to production
→ Follow [Deployment Guide](DEPLOYMENT.md)

#### Understand the code
→ Review [Code Summary](CODE_SUMMARY.md)

## 📋 Cheat Sheets

### Common Commands

```bash
# Development
python manage.py runserver
celery -A notify worker -l info
celery -A notify beat -l info

# Testing
python manage.py test_whatsapp "+14155552671"
python manage.py test

# Database
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser

# Celery inspection
celery -A notify inspect active
celery -A notify inspect scheduled
```

### Event Description Format

```
Event Title

Your event description goes here.

notify.phone[+14155552671, +19175551234]

Additional notes...
```

### Environment Variables

```env
# Required
TWILIO_ACCOUNT_SID=<your-sid>
TWILIO_AUTH_TOKEN=<your-token>
GOOGLE_CLIENT_ID=<your-client-id>
GOOGLE_CLIENT_SECRET=<your-secret>

# Optional (with defaults)
CELERY_BROKER_URL=redis://localhost:6379/0
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
DEBUG=True
```

## 🔍 Search by Topic

### Google Calendar
- [Connecting calendar](QUICKSTART.md#4-connect-google-calendar-1-min)
- [OAuth setup](API.md#authorize-calendar-connection)
- [Syncing events](API.md#sync-single-calendar)
- [Reminder extraction](ARCHITECTURE.md#calendar-sync-flow)

### WhatsApp Integration
- [Twilio setup](QUICKSTART.md#twilio-2-minutes)
- [Sending messages](API.md#whatsappservice)
- [Message formatting](API.md#format_event_reminder_messageevent_summary-event_start-event_locationnone-minutes_untilnone)
- [Delivery tracking](API.md#sentnotification)

### Phone Numbers
- [Adding to events](README.md#2-add-phone-numbers-to-events)
- [Validation](API.md#eventdescriptionparser)
- [International format](API.md#phone-validation)

### Celery Tasks
- [Periodic tasks](API.md#periodic-tasks-auto-executed)
- [Manual tasks](API.md#manual-tasks)
- [Task scheduling](ARCHITECTURE.md#celery-task-architecture)

### Deployment
- [Traditional server](DEPLOYMENT.md#option-1-traditional-server-ubuntudebian)
- [Docker](DEPLOYMENT.md#option-2-docker-deployment)
- [Heroku](DEPLOYMENT.md#option-3-heroku-deployment)
- [AWS](DEPLOYMENT.md#option-4-aws-deployment)

## 🐛 Troubleshooting

### Common Issues

| Issue | Documentation |
|-------|--------------|
| OAuth errors | [Quick Start](QUICKSTART.md#oauth-error) |
| Celery not running | [Quick Start](QUICKSTART.md#celery-not-running) |
| WhatsApp not sending | [Quick Start](QUICKSTART.md#whatsapp-not-sending) |
| Phone validation errors | [Quick Start](QUICKSTART.md#phone-number-validation-errors) |
| Deployment issues | [Deployment](DEPLOYMENT.md#troubleshooting) |

## 📊 Diagrams

### System Overview
See [Architecture > System Overview](ARCHITECTURE.md#system-overview)

### Data Flow
- [Calendar Sync Flow](ARCHITECTURE.md#1-calendar-sync-flow)
- [Notification Sending Flow](ARCHITECTURE.md#2-notification-sending-flow)

### Database Schema
See [Architecture > Database Schema](ARCHITECTURE.md#database-schema)

### Task Execution
See [Architecture > Task Execution Flow](ARCHITECTURE.md#task-execution-flow)

## 🔐 Security

- [Authentication & Authorization](ARCHITECTURE.md#authentication--authorization)
- [Data Protection](ARCHITECTURE.md#data-protection)
- [Security Hardening](DEPLOYMENT.md#security-hardening)

## 📈 Performance & Scaling

- [Scalability Considerations](ARCHITECTURE.md#scalability-considerations)
- [Optimization Strategies](ARCHITECTURE.md#optimization-strategies)
- [Scaling](DEPLOYMENT.md#scaling)

## 🧪 Testing

- [Test WhatsApp](API.md#test-whatsapp-connection)
- [Testing Best Practices](API.md#testing)
- [Quick Test](QUICKSTART.md#quick-test)

## 📝 Contributing

Want to contribute? Check out:
1. [Code Summary](CODE_SUMMARY.md) - Understand the codebase
2. [Architecture](ARCHITECTURE.md) - System design principles
3. [API Documentation](API.md) - Integration points

## 💬 Getting Help

- Check relevant documentation section above
- Search for error codes in [API Documentation](API.md#error-codes)
- Review [Troubleshooting](DEPLOYMENT.md#troubleshooting) sections
- Open an issue on GitHub

## 📅 Documentation Updates

This documentation is version controlled along with the code. Last updated: December 2025.

For the latest documentation, always refer to the `docs/` directory in the repository.
