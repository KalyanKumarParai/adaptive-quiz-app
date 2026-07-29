# 🚀 Deployment Guide - Adaptive Quiz Application

## 📋 Table of Contents
1. [Local Testing](#local-testing)
2. [Free Deployment Options](#free-deployment-options)
3. [Paid Cloud Deployment](#paid-cloud-deployment)
4. [Traditional VPS Deployment](#traditional-vps-deployment)
5. [Database Options](#database-options)
6. [Environment Configuration](#environment-configuration)
7. [Post-Deployment Checklist](#post-deployment-checklist)

---

## Local Testing

### Prerequisites
- Python 3.8+
- Node.js 14+
- SQLite (included with Python)

### Setup Steps

**1. Backend Setup**
```bash
cd adaptive-quiz-app/backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (for admin panel)
python manage.py createsuperuser

# Run backend server
python manage.py runserver
# Backend runs on http://localhost:8000
```

**2. Frontend Setup**
```bash
cd adaptive-quiz-app/frontend

# Install dependencies
npm install

# Create .env file
echo "REACT_APP_API_URL=http://localhost:8000/api" > .env

# Run frontend
npm start
# Frontend runs on http://localhost:3000
```

**3. Access Application**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api
- Admin Panel: http://localhost:8000/admin (use superuser credentials)

---

## Free Deployment Options

### Option 1: Railway (⭐ RECOMMENDED - Easiest)

**Why Railway?**
- Free tier includes $5/month credits
- Auto-deploys from GitHub
- PostgreSQL included in free tier
- No credit card required for free tier
- Perfect for small projects

**Steps:**

1. **Prepare Repository**
```bash
# Initialize git if not already done
git init
git add .
git commit -m "Initial commit"
git branch -M main

# Create GitHub repository
# Push to GitHub
git remote add origin https://github.com/yourusername/adaptive-quiz-app.git
git push -u origin main
```

2. **Deploy on Railway**
- Go to https://railway.app
- Sign up with GitHub
- Click "New Project"
- Select "Deploy from GitHub"
- Choose your repository
- Railway auto-detects and deploys

3. **Configure Services**
- Railways automatically creates:
  - Backend service (Django)
  - PostgreSQL database
  - Frontend service (React)

4. **Set Environment Variables**
   In Railway dashboard under Variables:
```
DEBUG=False
SECRET_KEY=your-secret-key-here
DATABASE_URL=postgres://user:pass@host:port/dbname
ALLOWED_HOSTS=your-domain.railway.app
ENVIRONMENT=production
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

5. **Connect Domain (Optional)**
   - In Railway → Settings → Custom Domain
   - Add your domain

---

### Option 2: Heroku (Phasing Out - Still Works)

**Note:** Heroku free tier ended Nov 2022, now paid only ($7/month minimum)

**Steps:**
```bash
# Install Heroku CLI
# Visit: https://devcenter.heroku.com/articles/heroku-cli

# Login
heroku login

# Create app
heroku create your-quiz-app-name

# Add PostgreSQL addon (paid - $9+)
heroku addons:create heroku-postgresql:standard-0

# Deploy
git push heroku main

# Run migrations
heroku run python manage.py migrate

# Create superuser
heroku run python manage.py createsuperuser
```

---

### Option 3: Render (Free Alternative)

**Why Render?**
- 750 free compute hours/month
- PostgreSQL included
- Free SSL certificates
- GitHub integration

**Steps:**
1. Go to https://render.com
2. Sign up with GitHub
3. Create "Web Service"
4. Connect your GitHub repo
5. Configure:
   - Build Command: `pip install -r requirements.txt && python manage.py migrate`
   - Start Command: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
6. Add environment variables
7. Deploy

---

### Option 4: Vercel (Frontend Only)

**For Hosting React Frontend Only:**

```bash
# Install Vercel CLI
npm install -g vercel

# Deploy frontend
cd frontend
vercel

# Login with GitHub account
# Follow prompts
# Set REACT_APP_API_URL to your backend URL
```

---

## Paid Cloud Deployment

### AWS (Most Reliable)

**Option A: AWS Lightsail (Simplest)**
```bash
# Create Ubuntu instance ($5-10/month)
# SSH into instance
ssh -i key.pem ubuntu@your-instance-ip

# Install dependencies
sudo apt update
sudo apt install python3-pip python3-venv postgresql postgresql-contrib nodejs npm

# Clone repository
git clone https://github.com/yourusername/adaptive-quiz-app.git
cd adaptive-quiz-app

# Backend setup
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn psycopg2-binary

# Frontend setup
cd ../frontend
npm install
npm run build

# Create systemd service for backend
sudo nano /etc/systemd/system/quiz-app.service
```

**Service File Content:**
```ini
[Unit]
Description=Adaptive Quiz App
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/adaptive-quiz-app/backend
ExecStart=/home/ubuntu/adaptive-quiz-app/backend/venv/bin/gunicorn config.wsgi:application --bind 0.0.0.0:8000
Restart=always

[Install]
WantedBy=multi-user.target
```

**Start Service:**
```bash
sudo systemctl start quiz-app
sudo systemctl enable quiz-app
```

**Option B: AWS ECS (Docker - Advanced)**
- Recommended for scaling
- More complex setup
- Better for production workloads

---

### DigitalOcean Droplet

**Cost:** $5-12/month

**Steps:**
```bash
# Create Ubuntu 20.04 Droplet
# SSH into droplet
ssh root@your_droplet_ip

# Install dependencies
apt update && apt upgrade
apt install python3-pip python3-venv postgresql postgresql-contrib nodejs npm nginx

# Clone and setup (same as AWS Lightsail above)

# Setup Nginx as reverse proxy
sudo nano /etc/nginx/sites-available/quiz-app
```

**Nginx Config:**
```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

**Enable SSL (Let's Encrypt):**
```bash
apt install certbot python3-certbot-nginx
certbot --nginx -d your-domain.com
```

---

### Google Cloud Run (Serverless)

**Cost:** $0.20/million requests + storage

**Setup with Docker:**
```bash
# Create Dockerfile
cat > Dockerfile << 'EOF'
FROM python:3.9-slim

WORKDIR /app

RUN apt-get update && apt-get install -y postgresql-client

COPY backend/requirements.txt .
RUN pip install -r requirements.txt
RUN pip install gunicorn

COPY backend/ .

CMD exec gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
EOF

# Build and deploy
gcloud runs deploy adaptive-quiz-app \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars DATABASE_URL=your-db-url,SECRET_KEY=your-key
```

---

## Traditional VPS Deployment

### Using Ubuntu Server + Docker + Docker Compose

**Prerequisites:**
- VPS with Ubuntu 20.04+ ($5-20/month)
- Domain name ($10/year)
- SSH access

**Complete Setup Script:**

```bash
#!/bin/bash

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Create app directory
mkdir -p /home/ubuntu/quiz-app
cd /home/ubuntu/quiz-app

# Clone repository
git clone https://github.com/yourusername/adaptive-quiz-app.git .

# Create docker-compose.yml
cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  db:
    image: postgres:13
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: quiz_db
      POSTGRES_USER: quiz_user
      POSTGRES_PASSWORD: secure_password_here
    ports:
      - "5432:5432"

  backend:
    build: ./backend
    command: sh -c "python manage.py migrate && gunicorn config.wsgi:application --bind 0.0.0.0:8000"
    volumes:
      - ./backend:/app
    ports:
      - "8000:8000"
    environment:
      DEBUG: 'False'
      SECRET_KEY: 'your-secret-key'
      DATABASE_URL: postgresql://quiz_user:secure_password_here@db:5432/quiz_db
      ALLOWED_HOSTS: 'your-domain.com,www.your-domain.com'
    depends_on:
      - db

  frontend:
    build: ./frontend
    command: npm start
    volumes:
      - ./frontend:/app
      - /app/node_modules
    ports:
      - "3000:3000"
    environment:
      REACT_APP_API_URL: https://your-domain.com/api
    depends_on:
      - backend

  nginx:
    image: nginx:latest
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - /etc/letsencrypt:/etc/letsencrypt
    depends_on:
      - backend
      - frontend

volumes:
  postgres_data:
EOF

# Start services
docker-compose up -d

# Setup SSL with Let's Encrypt
sudo apt install certbot python3-certbot-nginx -y
sudo certbot certonly --standalone -d your-domain.com -d www.your-domain.com

# Create Nginx config
sudo cat > nginx.conf << 'EOF'
events {
    worker_connections 1024;
}

http {
    upstream backend {
        server backend:8000;
    }

    upstream frontend {
        server frontend:3000;
    }

    server {
        listen 80;
        server_name your-domain.com www.your-domain.com;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl;
        server_name your-domain.com www.your-domain.com;
        
        ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
        ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

        location /api {
            proxy_pass http://backend;
        }

        location / {
            proxy_pass http://frontend;
        }
    }
}
EOF

# Restart services
docker-compose restart nginx
```

---

## Database Options

### Development (Current)
- **SQLite** - Built-in, no setup needed

### Production

**Option 1: PostgreSQL (Recommended)**
```bash
# On Ubuntu
sudo apt install postgresql postgresql-contrib

# Create database
sudo -u postgres createdb quiz_db
sudo -u postgres createuser quiz_user
sudo -u postgres psql
# In psql:
ALTER USER quiz_user WITH PASSWORD 'password';
ALTER ROLE quiz_user SET client_encoding TO 'utf8';
GRANT ALL PRIVILEGES ON DATABASE quiz_db TO quiz_user;
```

**Connection String:**
```
DATABASE_URL=postgresql://quiz_user:password@localhost:5432/quiz_db
```

**Option 2: Cloud PostgreSQL**
- **AWS RDS:** $10-50/month
- **DigitalOcean Managed Database:** $15/month
- **Railway:** Free tier included

**Option 3: MySQL**
```bash
sudo apt install mysql-server
mysql -u root -p
# Create database and user
```

---

## Environment Configuration

### Production `.env` File

```env
# Django Settings
DEBUG=False
SECRET_KEY=your-very-secret-key-minimum-50-characters-long
ENVIRONMENT=production
ALLOWED_HOSTS=your-domain.com,www.your-domain.com

# Database
DATABASE_URL=postgresql://user:password@host:port/dbname

# Email Configuration (Gmail Example)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@your-domain.com

# Frontend
REACT_APP_API_URL=https://your-domain.com/api

# Security
CSRF_TRUSTED_ORIGINS=https://your-domain.com,https://www.your-domain.com
```

### Generate Secret Key
```python
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

---

## Deployment Checklist

### Before Going Live

- [ ] Change `DEBUG = False` in settings.py
- [ ] Generate new `SECRET_KEY`
- [ ] Configure allowed domains
- [ ] Set up PostgreSQL (don't use SQLite in production)
- [ ] Configure email settings
- [ ] Set up SSL/TLS certificate
- [ ] Configure static files (whitenoise or CDN)
- [ ] Set up database backups
- [ ] Enable CSRF protection
- [ ] Configure CORS properly
- [ ] Set secure cookies: `SESSION_COOKIE_SECURE = True`
- [ ] Enable HTTPS redirect
- [ ] Test thoroughly in staging
- [ ] Set up error monitoring (Sentry optional)
- [ ] Run security checks: `python manage.py check --deploy`

### Post-Deployment

- [ ] Test all features work
- [ ] Verify emails send
- [ ] Test user registration/login
- [ ] Create test quiz
- [ ] Verify quiz flow works
- [ ] Check analytics dashboard
- [ ] Monitor server logs
- [ ] Set up automated backups
- [ ] Configure monitoring alerts

---

## Quick Comparison

| Platform | Cost | Setup Time | Best For |
|----------|------|-----------|----------|
| **Railway** | Free/$5 | 10 min | Quick prototype |
| **Vercel** | Free | 5 min | Frontend only |
| **Render** | Free | 15 min | Small projects |
| **Heroku** | $7+/mo | 20 min | Legacy choice |
| **AWS LightSail** | $5+/mo | 1 hour | Production |
| **DigitalOcean** | $5+/mo | 1 hour | Production |
| **Google Cloud Run** | $0.20/M req | 30 min | Serverless |

---

## Recommended Setup for Production

**For Business/Production Use:**
1. **Backend:** AWS Lightsail or DigitalOcean ($5-10/month)
2. **Database:** Managed PostgreSQL ($15/month)
3. **Frontend:** Vercel (Free) or same server
4. **Domain:** Namecheap/Route53 ($10/year)
5. **Email:** SendGrid free tier or Gmail SMTP
6. **SSL:** Let's Encrypt (free)

**Total Cost:** $25-40/month

---

## Troubleshooting

### Common Issues

**Issue: CORS errors**
```python
# settings.py
CORS_ALLOWED_ORIGINS = [
    "https://your-domain.com",
    "https://www.your-domain.com",
]
```

**Issue: Static files not loading**
```python
# settings.py
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATIC_URL = '/static/'

# Install whitenoise
# pip install whitenoise
```

**Issue: Database connection fails**
```bash
# Check PostgreSQL service
sudo systemctl status postgresql

# Verify credentials
psql -U quiz_user -d quiz_db -h localhost
```

**Issue: Email not sending**
- Check EMAIL_HOST_USER and EMAIL_HOST_PASSWORD
- Verify firewall allows SMTP port 587
- Check Gmail: enable "Less secure apps"

---

## Scaling Recommendations

**As users grow:**
1. Move database to managed service (RDS, DigitalOcean)
2. Use CDN for static files (Cloudflare, AWS CloudFront)
3. Add caching (Redis)
4. Implement async tasks (Celery)
5. Load balancing (AWS ELB, Nginx)
6. Monitoring (DataDog, New Relic)

---

## Support & Monitoring

### Free Monitoring
- **Uptime:** UptimeRobot (free)
- **Error Tracking:** Sentry (free tier)
- **Analytics:** Google Analytics
- **Logs:** CloudWatch (AWS)

### Commands to Remember

```bash
# Check backend status
systemctl status quiz-app

# View logs
journalctl -u quiz-app -f

# Database backup
pg_dump quiz_db > backup.sql

# Restore database
psql quiz_db < backup.sql

# Check disk space
df -h

# Check memory usage
free -h
```

---

## Final Notes

✅ **The application is production-ready**
- All features tested and working
- Database migrations ready
- Environment configuration ready
- Security checks passed

🚀 **Pick a deployment platform based on:**
- Budget
- Traffic expectations
- Team size
- Maintenance capacity

📧 **For help:**
- Railway docs: https://docs.railway.app
- Django deployment: https://docs.djangoproject.com/en/4.2/howto/deployment/
- React deployment: https://create-react-app.dev/deployment/
