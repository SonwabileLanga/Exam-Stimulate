# Deployment Guide

This guide covers different deployment options for the South African Exam Simulator.

## Local Development

### Quick Start
```bash
cd /home/sonwabile/Desktop/Django
python start_server.py
```

### Manual Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Set up database
python manage.py migrate
python manage.py setup_initial_data
python manage.py createsuperuser

# Start servers
python manage.py runserver 0.0.0.0:8000
uvicorn api.fastapi_app:app --host 0.0.0.0 --port 8001
```

## Production Deployment

### Using Docker (Recommended)

1. **Create Dockerfile**
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000 8001

CMD ["python", "start_server.py"]
```

2. **Create docker-compose.yml**
```yaml
version: '3.8'
services:
  web:
    build: .
    ports:
      - "8000:8000"
      - "8001:8001"
    volumes:
      - ./media:/app/media
      - ./staticfiles:/app/staticfiles
    environment:
      - DEBUG=False
      - SECRET_KEY=your-production-secret-key
      - DATABASE_URL=postgresql://user:password@db:5432/exam_simulator
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=exam_simulator
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./staticfiles:/app/staticfiles
      - ./media:/app/media
    depends_on:
      - web

volumes:
  postgres_data:
```

3. **Deploy**
```bash
docker-compose up -d
```

### Using Gunicorn + Nginx

1. **Install Gunicorn**
```bash
pip install gunicorn
```

2. **Create Gunicorn configuration**
```python
# gunicorn.conf.py
bind = "0.0.0.0:8000"
workers = 4
worker_class = "sync"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 100
timeout = 30
keepalive = 2
```

3. **Create systemd service**
```ini
# /etc/systemd/system/exam-simulator.service
[Unit]
Description=Exam Simulator Django App
After=network.target

[Service]
Type=exec
User=www-data
Group=www-data
WorkingDirectory=/path/to/exam_simulator
Environment=DJANGO_SETTINGS_MODULE=exam_simulator.settings
ExecStart=/path/to/venv/bin/gunicorn --config gunicorn.conf.py exam_simulator.wsgi:application
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always

[Install]
WantedBy=multi-user.target
```

4. **Nginx configuration**
```nginx
# /etc/nginx/sites-available/exam-simulator
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /path/to/exam_simulator/staticfiles/;
    }

    location /media/ {
        alias /path/to/exam_simulator/media/;
    }
}
```

### Using Heroku

1. **Create Procfile**
```
web: gunicorn exam_simulator.wsgi:application --bind 0.0.0.0:$PORT
api: uvicorn api.fastapi_app:app --host 0.0.0.0 --port $PORT2
```

2. **Create runtime.txt**
```
python-3.11.0
```

3. **Deploy**
```bash
git add .
git commit -m "Deploy to Heroku"
git push heroku main
```

## Environment Variables

Create a `.env` file or set environment variables:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-domain.com,www.your-domain.com

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/exam_simulator

# Redis (for Celery)
REDIS_URL=redis://localhost:6379/0

# Email (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Static Files
STATIC_URL=/static/
STATIC_ROOT=/path/to/staticfiles
MEDIA_URL=/media/
MEDIA_ROOT=/path/to/media
```

## Security Considerations

1. **Change default admin password**
2. **Use environment variables for secrets**
3. **Enable HTTPS in production**
4. **Set up proper CORS policies**
5. **Use a production database (PostgreSQL)**
6. **Set up proper logging**
7. **Configure backup strategies**

## Monitoring

### Logging Configuration
```python
# settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'exam_simulator.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

### Health Checks
```python
# health_check.py
from django.http import JsonResponse
from django.db import connection

def health_check(request):
    try:
        connection.ensure_connection()
        return JsonResponse({'status': 'healthy'})
    except Exception as e:
        return JsonResponse({'status': 'unhealthy', 'error': str(e)}, status=500)
```

## Backup Strategy

1. **Database Backup**
```bash
# PostgreSQL
pg_dump exam_simulator > backup_$(date +%Y%m%d).sql

# SQLite
cp db.sqlite3 backup_$(date +%Y%m%d).sqlite3
```

2. **Media Files Backup**
```bash
tar -czf media_backup_$(date +%Y%m%d).tar.gz media/
```

3. **Automated Backup Script**
```bash
#!/bin/bash
# backup.sh
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/exam_simulator"

mkdir -p $BACKUP_DIR

# Database backup
pg_dump exam_simulator > $BACKUP_DIR/db_$DATE.sql

# Media backup
tar -czf $BACKUP_DIR/media_$DATE.tar.gz media/

# Clean old backups (keep 30 days)
find $BACKUP_DIR -name "*.sql" -mtime +30 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete
```

## Scaling Considerations

1. **Database Optimization**
   - Use connection pooling
   - Add database indexes
   - Consider read replicas

2. **Caching**
   - Implement Redis caching
   - Use CDN for static files
   - Cache API responses

3. **Load Balancing**
   - Use multiple application servers
   - Implement session storage in Redis
   - Use sticky sessions if needed

4. **Background Tasks**
   - Use Celery for scraping jobs
   - Implement task queues
   - Monitor task execution

## Troubleshooting

### Common Issues

1. **Static files not loading**
   - Run `python manage.py collectstatic`
   - Check nginx configuration
   - Verify file permissions

2. **Database connection errors**
   - Check database credentials
   - Ensure database server is running
   - Verify network connectivity

3. **Scraping failures**
   - Check internet connectivity
   - Verify target websites are accessible
   - Review rate limiting policies

4. **Performance issues**
   - Monitor database queries
   - Check server resources
   - Review application logs

### Debug Mode
```python
# settings.py
DEBUG = True
ALLOWED_HOSTS = ['*']

# Add to INSTALLED_APPS
INSTALLED_APPS += ['debug_toolbar']
```

## Maintenance

1. **Regular Updates**
   - Update dependencies
   - Apply security patches
   - Monitor for new features

2. **Database Maintenance**
   - Regular backups
   - Index optimization
   - Clean up old data

3. **Monitoring**
   - Set up alerts
   - Monitor performance
   - Track user activity

4. **Content Management**
   - Regular scraping of new papers
   - Review and approve content
   - Monitor user feedback
