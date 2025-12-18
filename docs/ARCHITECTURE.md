# Architecture

## System Overview

```mermaid
flowchart TD
    GCal["📅 User's Google Calendar<br/>(Events with notify.phone[] tags)"]
    
    subgraph NotifySystem["🔔 NOTIFY SYSTEM"]
        Django["⚙️ Django Web App<br/>• OAuth Views<br/>• Admin UI<br/>• API Endpoints"]
        Celery["🔄 Celery Workers<br/>• Sync Tasks<br/>• Send Tasks<br/>• Cleanup Tasks"]
        
        DB[("💾 PostgreSQL/SQLite<br/>• CalendarConnection<br/>• CalendarEvent<br/>• ScheduledNotification<br/>• SentNotification<br/>• NotificationError")]
        
        Redis[("🔴 Redis<br/>Celery Broker/Backend")]
        
        Django <--> DB
        Celery <--> DB
        Celery <--> Redis
    end
    
    GCalAPI["🔌 Google Calendar API<br/>• Event Fetching<br/>• Reminder Extraction"]
    TwilioAPI["📤 Twilio WhatsApp API<br/>• Message Sending<br/>• Status Callbacks"]
    Users["📱 End Users' Phones<br/>(WhatsApp Recipients)"]
    
    GCal -->|OAuth2 + Sync<br/>Hourly| NotifySystem
    NotifySystem -->|Fetch Events| GCalAPI
    NotifySystem -->|Send Messages| TwilioAPI
    TwilioAPI -->|WhatsApp Message| Users
    
    style GCal fill:#4285f4,color:#fff
    style NotifySystem fill:#e8f4f8
    style Django fill:#0c4b33,color:#fff
    style Celery fill:#37814a,color:#fff
    style DB fill:#336791,color:#fff
    style Redis fill:#dc382d,color:#fff
    style GCalAPI fill:#4285f4,color:#fff
    style TwilioAPI fill:#f22f46,color:#fff
    style Users fill:#25d366,color:#fff
```

## Data Flow

### 1. Calendar Sync Flow

```mermaid
sequenceDiagram
    participant Beat as ⏰ Celery Beat
    participant API as 🔌 Google Calendar API
    participant Event as 📅 Calendar Event
    participant Parser as 🔍 Parser
    participant DB as 💾 Database
    
    Beat->>API: Hourly Trigger
    API->>Event: Fetch Events (OAuth2)
    Event-->>API: Event Data
    API->>Parser: Event Data
    Parser->>Parser: Extract:<br/>- Phone Numbers<br/>- Reminders
    Parser->>DB: Parse Result
    DB->>DB: • Save Event<br/>• Schedule Notifications
```

### 2. Notification Sending Flow

```mermaid
sequenceDiagram
    participant Sched as 📋 Scheduled Notification<br/>(in DB)
    participant Task as 🔄 Celery Task
    participant Format as ✍️ Message Formatter
    participant Twilio as 📤 Twilio WhatsApp API
    participant User as 📱 WhatsApp User
    participant DB as 💾 Database
    
    Sched->>Task: ETA Trigger<br/>(at reminder time)
    Task->>Format: Load Event Data
    Format->>Format: Format Message<br/>"📅 Event starts<br/>in 30 mins"
    Format->>Twilio: Send via Twilio
    Twilio->>User: Delivery
    User-->>Twilio: Status Callback
    Twilio-->>DB: Update:<br/>• sent<br/>• delivered<br/>• read
```

## Component Architecture

### Django Apps

#### calendar_sync
**Purpose:** Google Calendar integration and event synchronization

**Components:**
- `models.py`
  - `CalendarConnection`: OAuth credentials storage
  - `CalendarEvent`: Cached event data with reminders
- `services.py`
  - `GoogleCalendarService`: API wrapper
- `views.py`
  - OAuth authorization flow
- `tasks.py`
  - Periodic sync tasks
  - Event processing tasks

#### notifications
**Purpose:** WhatsApp messaging and notification management

**Components:**
- `models.py`
  - `ScheduledNotification`: Pending notifications with task IDs
  - `SentNotification`: Delivery logs
  - `NotificationError`: Error tracking
- `services.py`
  - `WhatsAppService`: Twilio API wrapper
- `parsers.py`
  - `EventDescriptionParser`: Extract phone numbers
- `tasks.py`
  - Message sending tasks
  - Status update tasks

### External Services

#### Google Calendar API
- **Authentication:** OAuth2 with refresh tokens
- **Endpoints Used:**
  - `events.list()` - Fetch upcoming events
  - `calendars.get()` - Get default reminders
- **Rate Limits:** 1,000,000 requests/day

#### Twilio WhatsApp API
- **Authentication:** Account SID + Auth Token
- **Endpoints Used:**
  - `messages.create()` - Send WhatsApp messages
  - `messages(sid).fetch()` - Get message status
- **Rate Limits:**
  - Sandbox: 1 message/3 seconds
  - Production: 80-400 MPS

#### Redis
- **Purpose:** Celery message broker and result backend
- **Data Stored:**
  - Task queue
  - Task results
  - Beat schedule

## Database Schema

```
┌──────────────────────────────┐
│ calendar_sync_calendarconnection │
├──────────────────────────────┤
│ id (PK)                      │
│ user_id (FK) ────────┐       │
│ access_token         │       │
│ refresh_token        │       │
│ client_id            │       │
│ client_secret        │       │
│ scopes (JSON)        │       │
│ expiry               │       │
│ created_at           │       │
│ updated_at           │       │
└──────────┬───────────┘       │
           │                   │
           │ 1:N               │
           ▼                   │
┌──────────────────────────────┤
│ calendar_sync_calendarevent  │
├───────────────────��──────────┤
│ id (PK)                      │
│ event_id (UNIQUE)            │
│ calendar_connection_id (FK)  │
│ summary                      │
│ description                  │◄── "notify.phone[+123]"
│ location                     │
│ start_time                   │
│ end_time                     │
│ timezone                     │
│ is_all_day                   │
│ reminders (JSON)             │
│ status                       │
│ created_at                   │
│ updated_at                   │
└──────────┬───────────────────┘
           │
           │ 1:N
           ▼
┌──────────────────────────────────┐
│ notifications_schedulednotification │
├──────────────────────────────────┤
│ id (PK)                          │
│ event_id (FK)                    │
│ phone_number                     │
│ reminder_method                  │
│ reminder_minutes                 │
│ notification_time                │
│ celery_task_id ──────┐           │
│ status               │           │
│ created_at           │           │
│ updated_at           │           │
└──────────┬───────────┘           │
           │                       │
           │ 1:1                   │
           ▼                       │
┌──────────────────────────────────┤
│ notifications_sentnotification   │
├──────────────────────────────────┤
│ id (PK)                          │
│ scheduled_notification_id (FK)   │
│ twilio_message_sid (UNIQUE)      │
│ phone_number                     │
│ message_body                     │
│ delivery_status                  │
│ error_code                       │
│ error_message                    │
│ sent_at                          │
│ delivered_at                     │
│ read_at                          │
└──────────────────────────────────┘

┌──────────────────────────────────┐
│ notifications_notificationerror  │
├──────────────────────────────────┤
│ id (PK)                          │
│ event_id (FK, nullable)          │
│ error_type                       │
│ error_message                    │
│ field_name                       │
│ field_value                      │
│ phone_number                     │
│ traceback                        │
│ created_at                       │
│ resolved                         │
└──────────────────────────────────┘
```

## Celery Task Architecture

### Task Types

#### Periodic Tasks (Celery Beat)
```python
{
    'sync-calendar-events-hourly': {
        'schedule': crontab(minute=0),  # Every hour
        'task': 'calendar_sync.tasks.sync_all_calendars'
    },
    'cleanup-old-notifications': {
        'schedule': crontab(hour=2, minute=0),  # Daily 2 AM
        'task': 'notifications.tasks.cleanup_old_notifications'
    }
}
```

#### On-Demand Tasks
- `sync_calendar_events(connection_id)` - Sync one user
- `process_calendar_event(connection_id, event_data)` - Process one event
- `schedule_event_notifications(event_id)` - Create notification schedule

#### Scheduled Tasks (ETA)
- `send_whatsapp_notification(scheduled_notification_id)` - Runs at reminder time

### Task Execution Flow

```mermaid
sequenceDiagram
    participant Beat as ⏰ Celery Beat
    participant Worker as 🔄 Celery Worker
    participant DB as 💾 Database
    participant API as 🔌 Google API
    participant Twilio as 📤 Twilio
    
    rect rgb(240, 248, 255)
        Note over Beat,DB: Hourly Sync Process
        Beat->>Worker: Hourly Trigger<br/>sync_all_calendars()
        Worker->>DB: Query connections
        DB-->>Worker: Connection list
        
        loop For each connection
            Worker->>Worker: sync_calendar_events.delay()
            Worker->>API: Fetch events
            API-->>Worker: Event data
            
            loop For each event
                Worker->>Worker: process_calendar_event()
                Worker->>DB: Save event
                Worker->>Worker: Parse description<br/>Extract phone numbers
                
                loop For each phone + reminder
                    Worker->>DB: Schedule notification<br/>(save with task_id)
                end
            end
        end
    end
    
    rect rgb(255, 250, 240)
        Note over Beat,Twilio: Notification Send Process (at reminder time)
        Beat->>Worker: ETA Trigger<br/>send_whatsapp_notification()
        Worker->>DB: Load notification
        DB-->>Worker: Notification data
        Worker->>Twilio: Send via Twilio
        Twilio-->>Worker: Delivery status
        Worker->>DB: Log sent notification
    end
```

## Security Architecture

### Authentication & Authorization
- **Django Admin:** Username/password with session cookies
- **Google Calendar:** OAuth2 with refresh tokens (stored encrypted)
- **Twilio API:** Account SID + Auth Token (environment variables)

### Data Protection
- **Secrets:** Stored in `.env` (not in version control)
- **OAuth Tokens:** Database-encrypted by Django
- **Phone Numbers:** Validated and normalized
- **CSRF Protection:** Enabled for all POST endpoints

### Error Handling
- **Graceful Degradation:** Single event failure doesn't break sync
- **Error Logging:** All errors stored in NotificationError model
- **Retry Logic:** Celery automatic retries for transient failures
- **Validation:** Phone numbers validated before scheduling

## Scalability Considerations

### Current Limitations
- SQLite: Single-file database (suitable for development)
- Single Redis: No high availability
- Single Celery worker: Limited throughput

### Production Scaling

```mermaid
flowchart TD
    LB["⚖️ Load Balancer"]
    
    Django1["⚙️ Django App Server 1"]
    Django2["⚙️ Django App Server 2"]
    DjangoN["⚙️ Django App Server N"]
    
    PG[("💾 PostgreSQL<br/>Primary + Replicas")]
    Redis[("🔴 Redis Cluster<br/>Broker")]
    Celery["🔄 Celery Workers<br/>Auto-scaled"]
    
    LB --> Django1
    LB --> Django2
    LB --> DjangoN
    
    Django1 --> PG
    Django2 --> PG
    DjangoN --> PG
    
    Django1 --> Redis
    Django2 --> Redis
    DjangoN --> Redis
    
    Django1 --> Celery
    Django2 --> Celery
    DjangoN --> Celery
    
    style LB fill:#5a67d8,color:#fff
    style Django1 fill:#0c4b33,color:#fff
    style Django2 fill:#0c4b33,color:#fff
    style DjangoN fill:#0c4b33,color:#fff
    style PG fill:#336791,color:#fff
    style Redis fill:#dc382d,color:#fff
    style Celery fill:#37814a,color:#fff
```

### Optimization Strategies
1. **Database:** Switch to PostgreSQL with connection pooling
2. **Caching:** Add Redis caching layer for frequently accessed data
3. **Celery:** Multiple workers, separate queues for sync vs send
4. **API Rate Limits:** Batch requests, exponential backoff
5. **Monitoring:** Add Prometheus metrics, Sentry error tracking

## Deployment Architecture

### Local Development
```
Terminal 1: Django (manage.py runserver)
Terminal 2: Celery Worker (celery -A notify worker)
Terminal 3: Celery Beat (celery -A notify beat)
Terminal 4: Redis (redis-server)
```

### Production (Example: AWS)

```mermaid
flowchart TD
    subgraph AWS["☁️ AWS Cloud"]
        R53["🌐 Route 53<br/>(DNS)"]
        ALB["⚖️ Application Load<br/>Balancer"]
        
        subgraph Compute["💻 Compute Layer"]
            EC2_1["🖥️ EC2/ECS<br/>Django App 1"]
            EC2_2["🖥️ EC2/ECS<br/>Django App 2"]
        end
        
        subgraph Data["💾 Data Layer"]
            RDS[("🗄️ RDS PostgreSQL<br/>Multi-AZ")]
            ElastiCache[("🔴 ElastiCache<br/>Redis Cluster")]
        end
        
        subgraph Workers["🔄 Worker Layer"]
            ASG["📊 EC2 Auto Scaling<br/>Celery Workers"]
        end
        
        subgraph Monitoring["📊 Monitoring"]
            CW["📈 CloudWatch<br/>+ Logs"]
        end
        
        R53 --> ALB
        ALB --> EC2_1
        ALB --> EC2_2
        
        EC2_1 --> RDS
        EC2_2 --> RDS
        EC2_1 --> ElastiCache
        EC2_2 --> ElastiCache
        
        ASG --> RDS
        ASG --> ElastiCache
        
        EC2_1 -.-> CW
        EC2_2 -.-> CW
        ASG -.-> CW
        RDS -.-> CW
        ElastiCache -.-> CW
    end
    
    style AWS fill:#f0f0f0
    style R53 fill:#8c4fff,color:#fff
    style ALB fill:#ff9900,color:#fff
    style EC2_1 fill:#ff9900,color:#fff
    style EC2_2 fill:#ff9900,color:#fff
    style RDS fill:#3b48cc,color:#fff
    style ElastiCache fill:#dc382d,color:#fff
    style ASG fill:#ff9900,color:#fff
    style CW fill:#ff4f8b,color:#fff
```

## Technology Stack

### Backend
- **Framework:** Django 4.2.27
- **Language:** Python 3.9+
- **Task Queue:** Celery 5.4.0
- **Message Broker:** Redis 5.2.0
- **Database:** SQLite (dev) / PostgreSQL (prod)

### External APIs
- **Google Calendar API:** google-api-python-client 2.154.0
- **Twilio WhatsApp:** twilio 9.3.7
- **Phone Validation:** phonenumbers 8.13.50

### Infrastructure
- **Web Server:** Django dev server (dev) / Gunicorn (prod)
- **Reverse Proxy:** None (dev) / Nginx (prod)
- **Process Manager:** None (dev) / Supervisor/systemd (prod)

## Monitoring & Observability

### Logging
- **Application Logs:** Python logging module
- **Celery Logs:** Task execution, failures, retries
- **Django Logs:** Requests, errors, admin actions

### Metrics
- **Database:** Event count, notification count, error rate
- **Celery:** Task success/failure rate, queue length
- **API:** Google/Twilio request count, error rate
- **Delivery:** Message sent/delivered/read rates

### Alerting
- **Critical:** OAuth token expired, API down
- **Warning:** High error rate, queue backlog
- **Info:** Daily sync summary, delivery report
