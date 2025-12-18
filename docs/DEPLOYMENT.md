# Deployment Guide

## Production Deployment Checklist

### Pre-Deployment

- [ ] Environment variables configured in production
- [ ] Database migrated to PostgreSQL/MySQL
- [ ] Redis server configured and secured
- [ ] Twilio WhatsApp Business Account verified
- [ ] Google OAuth credentials for production domain
- [ ] SSL certificate configured
- [ ] Static files collected
- [ ] SECRET_KEY regenerated for production
- [ ] DEBUG=False in production settings
- [ ] ALLOWED_HOSTS configured

---

## Environment Variables

Create a `.env` file in production with:

```env
# Django
SECRET_KEY=<strong-random-secret-key>
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database (PostgreSQL)
DATABASE_URL=postgresql://user:password@localhost:5432/notify_db

# Twilio
TWILIO_ACCOUNT_SID=<your-production-sid>
TWILIO_AUTH_TOKEN=<your-production-token>
TWILIO_WHATSAPP_NUMBER=whatsapp:+<your-verified-number>

# Google Calendar
GOOGLE_CLIENT_ID=<your-production-client-id>
GOOGLE_CLIENT_SECRET=<your-production-secret>
GOOGLE_REDIRECT_URI=https://yourdomain.com/calendar/oauth2callback

# Celery & Redis
CELERY_BROKER_URL=redis://:password@localhost:6379/0
CELERY_RESULT_BACKEND=redis://:password@localhost:6379/0

# Email (for Django admin)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

---

## Option 1: Traditional Server (Ubuntu/Debian)

### 1. Install System Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install -y python3.10 python3-pip python3-venv
sudo apt install -y postgresql postgresql-contrib
sudo apt install -y redis-server
sudo apt install -y nginx
sudo apt install -y supervisor

# Install Git
sudo apt install -y git
```

### 2. Setup PostgreSQL

```bash
# Create database and user
sudo -u postgres psql

CREATE DATABASE notify_db;
CREATE USER notify_user WITH PASSWORD 'strong_password';
ALTER ROLE notify_user SET client_encoding TO 'utf8';
ALTER ROLE notify_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE notify_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE notify_db TO notify_user;
\q
```

### 3. Setup Application

```bash
# Create app user
sudo useradd -m -s /bin/bash notify
sudo su - notify

# Clone repository
git clone https://github.com/yourusername/notify.git
cd notify

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install gunicorn psycopg2-binary

# Create .env file
nano .env
# (Add production environment variables)

# Run migrations
python manage.py migrate

# Collect static files
python manage.py collectstatic --noinput

# Create superuser
python manage.py createsuperuser
```

### 4. Configure Gunicorn

Create `/home/notify/gunicorn_config.py`:

```python
bind = "127.0.0.1:8000"
workers = 4
worker_class = "sync"
worker_connections = 1000
timeout = 30
keepalive = 2
errorlog = "/home/notify/logs/gunicorn-error.log"
accesslog = "/home/notify/logs/gunicorn-access.log"
loglevel = "info"
```

Create log directory:
```bash
mkdir -p /home/notify/logs
```

### 5. Configure Supervisor

Create `/etc/supervisor/conf.d/notify.conf`:

```ini
[program:notify-django]
command=/home/notify/notify/venv/bin/gunicorn notify.wsgi:application -c /home/notify/gunicorn_config.py
directory=/home/notify/notify
user=notify
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/home/notify/logs/django.log

[program:notify-celery]
command=/home/notify/notify/venv/bin/celery -A notify worker -l info
directory=/home/notify/notify
user=notify
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/home/notify/logs/celery.log

[program:notify-celery-beat]
command=/home/notify/notify/venv/bin/celery -A notify beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
directory=/home/notify/notify
user=notify
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/home/notify/logs/celery-beat.log
```

Start services:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start all
```

### 6. Configure Nginx

Create `/etc/nginx/sites-available/notify`:

```nginx
upstream notify_app {
    server 127.0.0.1:8000 fail_timeout=0;
}

server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;
    
    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    
    client_max_body_size 10M;
    
    # Static files
    location /static/ {
        alias /home/notify/notify/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    # Media files
    location /media/ {
        alias /home/notify/notify/media/;
    }
    
    # Application
    location / {
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Host $http_host;
        proxy_redirect off;
        proxy_pass http://notify_app;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/notify /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 7. Setup SSL with Let's Encrypt

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

---

## Option 2: Docker Deployment

### 1. Create Dockerfile

```dockerfile
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn psycopg2-binary

# Copy application
COPY . .

# Collect static files
RUN python manage.py collectstatic --noinput

EXPOSE 8000

CMD ["gunicorn", "notify.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4"]
```

### 2. Create docker-compose.yml

```yaml
version: '3.8'

services:
  db:
    image: postgres:15
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: notify_db
      POSTGRES_USER: notify_user
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    command: redis-server --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    restart: unless-stopped

  web:
    build: .
    command: gunicorn notify.wsgi:application --bind 0.0.0.0:8000 --workers 4
    volumes:
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "8000:8000"
    env_file:
      - .env
    depends_on:
      - db
      - redis
    restart: unless-stopped

  celery:
    build: .
    command: celery -A notify worker -l info
    volumes:
      - ./:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis
    restart: unless-stopped

  celery-beat:
    build: .
    command: celery -A notify beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
    volumes:
      - ./:/app
    env_file:
      - .env
    depends_on:
      - db
      - redis
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - static_volume:/app/staticfiles
      - media_volume:/app/media
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - web
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
  static_volume:
  media_volume:
```

### 3. Deploy with Docker

```bash
# Build and start
docker-compose up -d --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

---

## Option 3: Heroku Deployment

### 1. Prepare Files

Create `Procfile`:
```
web: gunicorn notify.wsgi
worker: celery -A notify worker -l info
beat: celery -A notify beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

Create `runtime.txt`:
```
python-3.10.12
```

Update `requirements.txt`:
```txt
# Add to existing requirements
gunicorn==21.2.0
psycopg2-binary==2.9.9
dj-database-url==2.1.0
whitenoise==6.6.0
```

Update `settings.py`:
```python
import dj_database_url

# Database
DATABASES = {
    'default': dj_database_url.config(
        default=env('DATABASE_URL'),
        conn_max_age=600
    )
}

# Static files
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
```

### 2. Deploy to Heroku

```bash
# Login
heroku login

# Create app
heroku create your-app-name

# Add addons
heroku addons:create heroku-postgresql:mini
heroku addons:create heroku-redis:mini

# Set environment variables
heroku config:set SECRET_KEY=<random-key>
heroku config:set DEBUG=False
heroku config:set TWILIO_ACCOUNT_SID=<your-sid>
heroku config:set TWILIO_AUTH_TOKEN=<your-token>
heroku config:set GOOGLE_CLIENT_ID=<your-client-id>
heroku config:set GOOGLE_CLIENT_SECRET=<your-secret>
# ... set all other env vars

# Deploy
git push heroku main

# Run migrations
heroku run python manage.py migrate

# Create superuser
heroku run python manage.py createsuperuser

# Scale workers
heroku ps:scale web=1 worker=1 beat=1

# View logs
heroku logs --tail
```

---

## Option 4: AWS Deployment

### Using Elastic Beanstalk

1. **Install EB CLI:**
```bash
pip install awsebcli
```

2. **Initialize EB:**
```bash
eb init -p python-3.10 notify
```

3. **Create environment:**
```bash
eb create notify-prod
```

4. **Configure environment variables:**
```bash
eb setenv SECRET_KEY=<key> \
  DEBUG=False \
  TWILIO_ACCOUNT_SID=<sid> \
  # ... all other vars
```

5. **Deploy:**
```bash
eb deploy
```

---

## Post-Deployment

### 1. Verify Services

```bash
# Check Django
curl https://yourdomain.com/admin/

# Check Celery
sudo supervisorctl status notify-celery
sudo supervisorctl status notify-celery-beat

# Check Redis
redis-cli ping
```

### 2. Setup Monitoring

Install monitoring tools:
```bash
pip install sentry-sdk
```

Add to `settings.py`:
```python
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

if not DEBUG:
    sentry_sdk.init(
        dsn="your-sentry-dsn",
        integrations=[DjangoIntegration()],
        traces_sample_rate=0.1,
    )
```

### 3. Setup Backups

```bash
# PostgreSQL backup cron
sudo crontab -e

# Add daily backup at 3 AM
0 3 * * * pg_dump -U notify_user notify_db | gzip > /backup/notify_$(date +\%Y\%m\%d).sql.gz
```

### 4. Setup Logging

Update `settings.py`:
```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/home/notify/logs/django.log',
            'maxBytes': 1024 * 1024 * 10,  # 10 MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['file'],
        'level': 'INFO',
    },
}
```

---

## Troubleshooting

### Application won't start
```bash
# Check logs
sudo supervisorctl tail -f notify-django stderr

# Check environment
cd /home/notify/notify
source venv/bin/activate
python manage.py check
```

### Celery not processing tasks
```bash
# Check Celery logs
sudo supervisorctl tail -f notify-celery stderr

# Check Redis connection
redis-cli -h localhost -p 6379 ping

# Inspect Celery
cd /home/notify/notify
source venv/bin/activate
celery -A notify inspect active
```

### Database connection issues
```bash
# Test connection
psql -U notify_user -h localhost -d notify_db

# Check Django database settings
python manage.py dbshell
```

### Static files not loading
```bash
# Recollect static files
python manage.py collectstatic --noinput

# Check Nginx configuration
sudo nginx -t
sudo systemctl reload nginx
```

---

## Security Hardening

### 1. Firewall
```bash
sudo ufw enable
sudo ufw allow 22
sudo ufw allow 80
sudo ufw allow 443
```

### 2. Fail2ban
```bash
sudo apt install fail2ban
sudo systemctl enable fail2ban
```

### 3. Django Security Settings

```python
# settings.py
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'
```

---

## Scaling

### Horizontal Scaling

Add more Celery workers:
```bash
# supervisor config
[program:notify-celery-worker-1]
# ... same config ...

[program:notify-celery-worker-2]
# ... same config ...
```

### Vertical Scaling

Increase Gunicorn workers:
```python
# gunicorn_config.py
workers = multiprocessing.cpu_count() * 2 + 1
```

### Database Scaling

- Add read replicas
- Enable connection pooling with pgbouncer
- Optimize queries with indexes
