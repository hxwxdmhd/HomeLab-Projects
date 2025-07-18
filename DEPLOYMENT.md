# NoxPanel AI Integration Suite - Deployment Guide

## Overview

This document provides comprehensive instructions for deploying the NoxPanel AI Integration Suite in development, staging, and production environments. The deployment process follows best practices for security, scalability, and maintainability.

## Prerequisites

### System Requirements
- **Operating System:** Linux (Ubuntu 20.04+ recommended), macOS, or Windows 10/11
- **Python:** 3.10 or higher
- **Node.js:** 18 or higher
- **Git:** Latest version
- **VS Code:** 1.74.0 or higher

### Infrastructure Requirements
- **Development:** Local machine with 4GB RAM minimum
- **Staging:** Virtual machine with 8GB RAM, 2 CPU cores
- **Production:** Load-balanced setup with 16GB RAM, 4 CPU cores minimum

### Access Requirements
- GitHub repository access
- OpenAI API key
- Production server access (SSH keys)
- Container registry access (if using containerization)

## Environment Setup

### 1. Local Development Environment

#### Clone Repository
```bash
git clone https://github.com/hxwxdmhd/HomeLab-Projects.git
cd HomeLab-Projects
```

#### Setup Middleware Service
```bash
cd src/middleware

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export NOXPANEL_API_KEY="your-development-api-key"
export ENVIRONMENT="development"
export LOG_LEVEL="DEBUG"
```

#### Setup VS Code Extension
```bash
cd src/vscode-extension

# Install dependencies
npm install

# Compile TypeScript
npm run compile

# Run tests
npm test
```

### 2. Environment Variables

Create a `.env` file in the middleware directory:

```env
# API Configuration
NOXPANEL_API_KEY=your-secure-api-key-here
ENVIRONMENT=production
LOG_LEVEL=INFO

# Database Configuration (if using database)
DATABASE_URL=postgresql://user:password@localhost/noxpanel

# Security Configuration
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Performance Configuration
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_PERIOD=60
CACHE_TTL=300

# Monitoring Configuration
SENTRY_DSN=your-sentry-dsn
METRICS_ENDPOINT=http://prometheus:9090
```

### 3. Security Configuration

#### API Key Management
```bash
# Generate secure API key
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Store in environment variable
export NOXPANEL_API_KEY="generated-secure-key"
```

#### SSL/TLS Setup (Production)
```bash
# Install certbot for Let's Encrypt
sudo apt-get install certbot

# Generate SSL certificate
sudo certbot certonly --standalone -d your-domain.com

# Configure nginx/apache with SSL
```

## Deployment Procedures

### 1. Development Deployment

#### Start Middleware Service
```bash
cd src/middleware
source venv/bin/activate
python main.py
```

#### Install VS Code Extension
```bash
cd src/vscode-extension
npm run compile
code --install-extension .
```

#### Verify Deployment
```bash
# Test API health
curl -H "X-API-Key: your-api-key" http://localhost:8000/health

# Test context endpoints
curl -X POST -H "X-API-Key: your-api-key" -H "Content-Type: application/json" \
  -d '{"session_id": "test", "content": {"code": "print(\"hello\")"}}' \
  http://localhost:8000/context/push
```

### 2. Staging Deployment

#### Using Docker (Recommended)
```bash
# Build middleware image
cd src/middleware
docker build -t noxpanel-middleware:staging .

# Run container
docker run -d \
  --name noxpanel-middleware \
  -p 8000:8000 \
  -e NOXPANEL_API_KEY=staging-api-key \
  -e ENVIRONMENT=staging \
  noxpanel-middleware:staging
```

#### Docker Compose Setup
```yaml
# docker-compose.yml
version: '3.8'

services:
  middleware:
    build: ./src/middleware
    ports:
      - "8000:8000"
    environment:
      - NOXPANEL_API_KEY=staging-api-key
      - ENVIRONMENT=staging
      - LOG_LEVEL=INFO
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - middleware
```

### 3. Production Deployment

#### Prerequisites
- Load balancer configured
- SSL certificates installed
- Database setup complete
- Monitoring stack deployed

#### Blue-Green Deployment
```bash
# Deploy to green environment
kubectl apply -f k8s/green-deployment.yaml

# Validate green deployment
kubectl get pods -l environment=green
kubectl logs -l environment=green

# Switch traffic to green
kubectl patch service noxpanel-middleware -p '{"spec":{"selector":{"environment":"green"}}}'

# Monitor for issues
kubectl get events --watch

# Rollback if needed
kubectl patch service noxpanel-middleware -p '{"spec":{"selector":{"environment":"blue"}}}'
```

#### Kubernetes Deployment
```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: noxpanel-middleware
  labels:
    app: noxpanel-middleware
spec:
  replicas: 3
  selector:
    matchLabels:
      app: noxpanel-middleware
  template:
    metadata:
      labels:
        app: noxpanel-middleware
    spec:
      containers:
      - name: middleware
        image: noxpanel-middleware:latest
        ports:
        - containerPort: 8000
        env:
        - name: NOXPANEL_API_KEY
          valueFrom:
            secretKeyRef:
              name: noxpanel-secrets
              key: api-key
        - name: ENVIRONMENT
          value: "production"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
```

## Testing Procedures

### 1. Unit Testing
```bash
# Run middleware tests
cd src/middleware
python -m pytest tests/ -v --cov=. --cov-report=html

# Run extension tests
cd src/vscode-extension
npm test
```

### 2. Integration Testing
```bash
# Start middleware service
cd src/middleware
python main.py &

# Run integration tests
python -m pytest tests/integration/ -v

# Test VS Code extension
cd src/vscode-extension
npm run test:integration
```

### 3. Performance Testing
```bash
# Install load testing tool
pip install locust

# Run performance tests
locust -f tests/performance/locustfile.py --host=http://localhost:8000

# Performance benchmarks
# - API response time < 500ms
# - Error rate < 1%
# - Concurrent users: 100+
```

### 4. Security Testing
```bash
# Run security audit
cd src/middleware
pip install safety bandit
safety check -r requirements.txt
bandit -r .

# Run dependency audit
cd src/vscode-extension
npm audit
```

## Monitoring & Observability

### 1. Health Checks
```bash
# API health check
curl -f http://localhost:8000/health

# Kubernetes health check
kubectl get pods -l app=noxpanel-middleware

# Docker health check
docker ps --filter "name=noxpanel-middleware"
```

### 2. Logging Configuration
```python
# logging_config.py
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('noxpanel.log'),
        logging.StreamHandler()
    ]
)
```

### 3. Metrics Collection
```python
# metrics.py
from prometheus_client import Counter, Histogram, generate_latest

REQUEST_COUNT = Counter('noxpanel_requests_total', 'Total requests')
REQUEST_DURATION = Histogram('noxpanel_request_duration_seconds', 'Request duration')

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    REQUEST_COUNT.inc()
    REQUEST_DURATION.observe(time.time() - start_time)
    return response
```

## Troubleshooting

### Common Issues

#### 1. API Authentication Errors
```bash
# Check API key configuration
echo $NOXPANEL_API_KEY

# Verify API key in request headers
curl -H "X-API-Key: $NOXPANEL_API_KEY" http://localhost:8000/health

# Check logs for authentication errors
tail -f noxpanel.log | grep "401"
```

#### 2. VS Code Extension Issues
```bash
# Check extension installation
code --list-extensions | grep noxpanel

# View extension logs
code --log-level=trace

# Reinstall extension
npm run compile
code --install-extension .
```

#### 3. Performance Issues
```bash
# Check system resources
top -p $(pgrep python)

# Monitor API response times
curl -w "@curl-format.txt" -H "X-API-Key: your-key" http://localhost:8000/health

# Check database connections (if applicable)
psql -c "SELECT count(*) FROM pg_stat_activity;"
```

### Log Analysis
```bash
# Search for errors
grep -E "(ERROR|CRITICAL)" noxpanel.log

# Monitor real-time logs
tail -f noxpanel.log | grep -E "(ERROR|WARNING)"

# Analyze response times
awk '/response_time/ {print $NF}' noxpanel.log | sort -n
```

## Rollback Procedures

### 1. Application Rollback
```bash
# Kubernetes rollback
kubectl rollout undo deployment/noxpanel-middleware

# Docker rollback
docker stop noxpanel-middleware
docker run -d --name noxpanel-middleware noxpanel-middleware:previous-version

# Manual rollback
git checkout previous-stable-tag
./deploy.sh
```

### 2. Database Rollback
```bash
# Restore from backup
pg_restore -d noxpanel backup_file.sql

# Rollback migrations
alembic downgrade -1
```

### 3. Configuration Rollback
```bash
# Restore configuration files
git checkout HEAD~1 -- config/

# Restart services
systemctl restart noxpanel-middleware
```

## Maintenance Procedures

### 1. Regular Updates
```bash
# Update dependencies
pip install -r requirements.txt --upgrade
npm update

# Security updates
apt-get update && apt-get upgrade

# Certificate renewal
certbot renew --dry-run
```

### 2. Database Maintenance
```bash
# Backup database
pg_dump -Fc noxpanel > backup_$(date +%Y%m%d).sql

# Optimize database
VACUUM ANALYZE;

# Clean old sessions
DELETE FROM sessions WHERE last_accessed < NOW() - INTERVAL '30 days';
```

### 3. Log Rotation
```bash
# Configure logrotate
cat > /etc/logrotate.d/noxpanel << EOF
/var/log/noxpanel/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 noxpanel noxpanel
}
EOF
```

## Security Considerations

### 1. API Key Security
- Use environment variables for API keys
- Rotate API keys regularly
- Implement API key expiration
- Monitor API key usage

### 2. Network Security
- Use HTTPS for all communications
- Implement rate limiting
- Configure firewall rules
- Use VPN for internal communications

### 3. Data Protection
- Encrypt sensitive data at rest
- Use secure connections to database
- Implement proper access controls
- Regular security audits

## Support & Documentation

### 1. Documentation Links
- [API Documentation](./API_SPEC.yaml)
- [Project Charter](./PROJECT_CHARTER.md)
- [GitHub Repository](https://github.com/hxwxdmhd/HomeLab-Projects)

### 2. Support Channels
- **Issues:** GitHub Issues
- **Discussions:** GitHub Discussions
- **Emergency:** On-call rotation

### 3. Training Resources
- Developer onboarding guide
- User training materials
- Best practices documentation
- Video tutorials

---

**Document Version:** 1.0  
**Last Updated:** December 2024  
**Next Review:** January 2025