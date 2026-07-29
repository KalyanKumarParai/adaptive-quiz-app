# Adaptive Quiz Application - Production Deployment Guide

## 🚀 Deployment Checklist

- [ ] Database migration to PostgreSQL
- [ ] Environment variables configured
- [ ] SSL/HTTPS enabled
- [ ] Static files collected
- [ ] Media files configured
- [ ] CORS properly configured
- [ ] Logging setup
- [ ] Monitoring configured
- [ ] Backups automated
- [ ] Load testing completed

---

## 🐘 Step 1: Database Migration to PostgreSQL

### Install PostgreSQL
```bash
# macOS
brew install postgresql
brew services start postgresql

# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# Windows
Download from https://www.postgresql.org/download/windows/
```

### Create Database & User
```bash
psql postgres

-- In psql:
CREATE DATABASE adaptive_quiz;
CREATE USER quiz_user WITH PASSWORD 'secure_password_here';
ALTER ROLE quiz_user SET client_encoding TO 'utf8';
ALTER ROLE quiz_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE quiz_user SET default_transaction_deferrable TO on;
ALTER ROLE quiz_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE adaptive_quiz TO quiz_user;
\q
```

### Update Django Settings
Edit `backend/config/settings.py`:

```python
# OLD (SQLite)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# NEW (PostgreSQL)
import os
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'adaptive_quiz'),
        'USER': os.getenv('DB_USER', 'quiz_user'),
        'PASSWORD': os.getenv('DB_PASSWORD', ''),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}
```

### Install PostgreSQL Adapter
```bash
pip install psycopg2-binary
pip freeze > requirements.txt
```

### Run Migrations
```bash
python manage.py migrate
python manage.py createsuperuser
```

---

## 🔐 Step 2: Environment Configuration

### Create .env File
```bash
# backend/.env

# Django
DEBUG=False
SECRET_KEY=your-super-secret-key-here
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,localhost

# Database
DB_NAME=adaptive_quiz
DB_USER=quiz_user
DB_PASSWORD=secure_password
DB_HOST=your-db-host.com
DB_PORT=5432

# Email (Optional)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
EMAIL_USE_TLS=True

# CORS
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
```

### Update settings.py
```python
import os
from pathlib import Path
from decouple import config

DEBUG = config('DEBUG', default=False, cast=bool)
SECRET_KEY = config('SECRET_KEY')
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost').split(',')

# Security
if not DEBUG:
    SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
    SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=True, cast=bool)
    CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=True, cast=bool)
    SECURE_HSTS_SECONDS = config('SECURE_HSTS_SECONDS', default=31536000, cast=int)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = config('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=True, cast=bool)
```

---

## 🐳 Step 3: Docker Deployment

### Create Dockerfile (Backend)
```dockerfile
# Dockerfile (place in backend/)
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Run migrations and start server
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
```

### Create docker-compose.yml
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: adaptive_quiz
      POSTGRES_USER: quiz_user
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  backend:
    build: ./backend
    environment:
      DEBUG: 'False'
      SECRET_KEY: your-secret-key
      DB_NAME: adaptive_quiz
      DB_USER: quiz_user
      DB_PASSWORD: secure_password
      DB_HOST: postgres
      DB_PORT: 5432
    ports:
      - "8000:8000"
    depends_on:
      - postgres
    volumes:
      - ./backend:/app

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    environment:
      REACT_APP_API_URL: http://localhost:8000/api
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  postgres_data:
```

### Create Frontend Dockerfile
```dockerfile
# frontend/Dockerfile
FROM node:18-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM node:18-alpine
WORKDIR /app
RUN npm install -g serve
COPY --from=build /app/build ./build
EXPOSE 3000
CMD ["serve", "-s", "build"]
```

### Deploy with Docker
```bash
docker-compose up -d
```

---

## ☁️ Step 4: Cloud Deployment Options

### Heroku
```bash
# Install Heroku CLI
brew install heroku/brew/heroku

# Login
heroku login

# Create app
heroku create your-app-name

# Set environment variables
heroku config:set SECRET_KEY=your-secret-key
heroku config:set DEBUG=False

# Deploy
git push heroku main
```

### AWS EC2
```bash
# Launch EC2 instance (Ubuntu 22.04)

# SSH into instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Install dependencies
sudo apt update
sudo apt install python3-pip python3-venv postgresql nginx

# Clone repository
git clone your-repo-url
cd adaptive-quiz-app

# Setup backend
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate

# Setup Gunicorn
pip install gunicorn
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

### DigitalOcean App Platform
```bash
# Connect GitHub repo
# Configure environment variables
# Deploy automatically
```

---

## 🔒 Step 5: SSL/HTTPS Configuration

### Using Let's Encrypt (Nginx)
```bash
sudo apt install certbot python3-certbot-nginx

sudo certbot certonly --nginx -d yourdomain.com -d www.yourdomain.com

sudo systemctl restart nginx
```

### Nginx Configuration
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;

    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 📊 Step 6: Monitoring & Logging

### Install Monitoring Stack
```bash
# Prometheus + Grafana
docker run -d \
  --name prometheus \
  -v $(pwd)/prometheus.yml:/etc/prometheus/prometheus.yml \
  -p 9090:9090 \
  prom/prometheus

docker run -d \
  --name grafana \
  -p 3001:3000 \
  grafana/grafana
```

### Configure Django Logging
```python
# settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': '/var/log/django/error.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR',
            'propagate': True,
        },
    },
}
```

---

## 🔄 Step 7: Automated Backups

### PostgreSQL Backups
```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups/adaptive-quiz"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_NAME="adaptive_quiz"
DB_USER="quiz_user"

mkdir -p $BACKUP_DIR

pg_dump -U $DB_USER $DB_NAME | gzip > $BACKUP_DIR/backup_$TIMESTAMP.sql.gz

# Keep only last 7 days
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +7 -delete

echo "Backup completed: $BACKUP_DIR/backup_$TIMESTAMP.sql.gz"
```

### Schedule with Cron
```bash
crontab -e

# Add this line (daily at 2 AM)
0 2 * * * /path/to/backup.sh
```

---

## ⚡ Step 8: Performance Optimization

### Redis Caching
```bash
docker run -d -p 6379:6379 redis:latest
```

```python
# settings.py
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}
```

### Compress Static Files
```bash
python manage.py collectstatic --compress
```

### Enable Gzip in Nginx
```nginx
gzip on;
gzip_types text/plain text/css application/json application/javascript text/xml application/xml;
gzip_min_length 1000;
```

---

## 🧪 Step 9: Testing & Validation

### Load Testing
```bash
pip install locust

# Create locustfile.py
```python
from locust import HttpUser, task, between

class QuizUser(HttpUser):
    wait_time = between(1, 3)

    @task
    def take_quiz(self):
        self.client.get("/api/quizzes/")
```

```bash
locust -f locustfile.py -u 100 -r 10 --headless -t 10m
```

### Security Testing
```bash
# OWASP ZAP Scanning
docker run -t owasp/zap2docker-stable \
  zap-baseline.py -t https://yourdomain.com
```

---

## 📋 Final Checklist

- [ ] Database migrated to PostgreSQL
- [ ] Environment variables configured
- [ ] SSL certificate installed and auto-renewal setup
- [ ] Static files collected and served
- [ ] Media uploads configured
- [ ] Logging configured and monitored
- [ ] Backups automated and tested
- [ ] Load testing completed (>100 users)
- [ ] Security testing completed
- [ ] Monitoring dashboards setup
- [ ] Documentation updated
- [ ] Team trained on deployment process

---

## 🆘 Troubleshooting Production Issues

### Application Won't Start
```bash
# Check logs
docker-compose logs backend

# Restart services
docker-compose restart backend
```

### High Memory Usage
```bash
# Check running processes
docker stats

# Restart with resource limits
docker-compose down
docker-compose up -d --scale backend=2
```

### Database Connection Issues
```bash
# Test connection
psql -h $DB_HOST -U $DB_USER -d $DB_NAME

# Check databases
\l

# Restart PostgreSQL
docker-compose restart postgres
```

---

## 📞 Support

For deployment questions or issues:
1. Check Django deployment checklist
2. Review cloud provider documentation
3. Check Docker and Docker Compose documentation
4. Review application logs

---

**Last Updated**: April 2026  
**Version**: 1.0  
**Maintained By**: Development Team
