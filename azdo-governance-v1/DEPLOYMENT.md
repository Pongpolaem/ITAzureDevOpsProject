# Production Deployment Guide

Complete guide for deploying Azure DevOps Governance Platform v1.0 to production.

## Pre-Deployment Checklist

- [ ] Python 3.9+ installed on target server
- [ ] Azure DevOps organization and project access
- [ ] Azure Key Vault provisioned (recommended)
- [ ] Database provisioned (if using PostgreSQL/SQL Server)
- [ ] Network access to Azure DevOps API
- [ ] Appropriate permissions and access

## Deployment Steps

### 1. Server Preparation

```bash
# Update system
sudo apt update && sudo apt upgrade -y  # Ubuntu/Debian
# or
sudo yum update -y  # RHEL/CentOS

# Install Python 3.9+
sudo apt install python3.9 python3.9-venv python3-pip -y

# Create application user
sudo useradd -m -s /bin/bash azdo-governance
sudo su - azdo-governance
```

### 2. Application Installation

```bash
# Create application directory
mkdir -p /opt/azdo-governance
cd /opt/azdo-governance

# Copy application files
# (upload your azdo-governance-v1 directory here)

# Create virtual environment
python3.9 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create required directories
mkdir -p data logs reports
```

### 3. Azure Key Vault Setup

```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Login to Azure
az login

# Create Key Vault (if not exists)
az keyvault create \
  --name "kv-azdo-gov-prod" \
  --resource-group "rg-governance-prod" \
  --location "southeastasia"

# Store PAT token
az keyvault secret set \
  --vault-name "kv-azdo-gov-prod" \
  --name "AzureDevOpsPAT" \
  --value "YOUR_PAT_TOKEN_HERE"

# Grant access to application identity
# (Use Managed Identity in Azure or Service Principal)
```

### 4. Configuration

```bash
# Copy production config
cp config/config.yaml config/config.production.yaml

# Edit production config
nano config/config.production.yaml
```

**Production Configuration Example:**
```yaml
azure_devops:
  organization: "MuangthaiinsurancePCL"
  projects:
    - "IT-Develop2025"
    - "Project2"

database:
  type: "postgresql"  # or sqlserver
  host: "db-server.example.com"
  port: 5432
  database: "governance"
  username: "governance_app"

use_key_vault: true
key_vault_url: "https://kv-azdo-gov-prod.vault.azure.net/"

alerting:
  enabled: true
  email_recipients:
    - "governance@company.com"

log_level: "INFO"
```

### 5. Database Setup

**PostgreSQL:**
```sql
-- Create database
CREATE DATABASE governance;

-- Create user
CREATE USER governance_app WITH PASSWORD 'secure_password';

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE governance TO governance_app;

-- Connect and verify
\c governance
\dt  -- Should show tables after first run
```

**SQL Server:**
```sql
-- Create database
CREATE DATABASE governance;

-- Create user
CREATE LOGIN governance_app WITH PASSWORD = 'SecurePassword123!';
USE governance;
CREATE USER governance_app FOR LOGIN governance_app;

-- Grant permissions
ALTER ROLE db_owner ADD MEMBER governance_app;
```

### 6. Security Hardening

```bash
# Set proper file permissions
chmod 700 /opt/azdo-governance
chmod 600 config/*.yaml
chmod 755 logs reports data

# Restrict log access
chmod 600 logs/*.log

# Set ownership
chown -R azdo-governance:azdo-governance /opt/azdo-governance
```

### 7. Test Run

```bash
# Activate environment
source /opt/azdo-governance/venv/bin/activate

# Test configuration
cd /opt/azdo-governance
python -m src.main --environment production --help

# Dry run
python -m src.main --environment production --projects "IT-Develop2025"

# Check logs
tail -f logs/governance_*.log

# Verify reports
ls -lh reports/
```

### 8. Automation Setup

**Option A: Cron (Linux)**
```bash
# Edit crontab as azdo-governance user
crontab -e

# Add daily run at 2 AM
0 2 * * * cd /opt/azdo-governance && /opt/azdo-governance/venv/bin/python -m src.main --environment production >> /var/log/governance-cron.log 2>&1
```

**Option B: Systemd Timer (Linux)**
```bash
# Create service file
sudo nano /etc/systemd/system/azdo-governance.service
```

```ini
[Unit]
Description=Azure DevOps Governance Analysis
After=network.target

[Service]
Type=oneshot
User=azdo-governance
WorkingDirectory=/opt/azdo-governance
Environment="PATH=/opt/azdo-governance/venv/bin:/usr/bin"
ExecStart=/opt/azdo-governance/venv/bin/python -m src.main --environment production
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
# Create timer file
sudo nano /etc/systemd/system/azdo-governance.timer
```

```ini
[Unit]
Description=Run Azure DevOps Governance Analysis Daily
Requires=azdo-governance.service

[Timer]
OnCalendar=daily
OnCalendar=02:00
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
# Enable and start timer
sudo systemctl daemon-reload
sudo systemctl enable azdo-governance.timer
sudo systemctl start azdo-governance.timer

# Check status
sudo systemctl status azdo-governance.timer
sudo systemctl list-timers
```

**Option C: Windows Task Scheduler**
```powershell
# Create scheduled task
$action = New-ScheduledTaskAction `
  -Execute 'C:\Python39\python.exe' `
  -Argument '-m src.main --environment production' `
  -WorkingDirectory 'C:\azdo-governance'

$trigger = New-ScheduledTaskTrigger -Daily -At 2am

$principal = New-ScheduledTaskPrincipal `
  -UserId "NT AUTHORITY\SYSTEM" `
  -LogonType ServiceAccount `
  -RunLevel Highest

Register-ScheduledTask `
  -Action $action `
  -Trigger $trigger `
  -Principal $principal `
  -TaskName "AzDO Governance Analysis" `
  -Description "Daily Azure DevOps governance analysis"
```

### 9. Monitoring Setup

**Log Rotation:**
```bash
# Create logrotate config
sudo nano /etc/logrotate.d/azdo-governance
```

```
/opt/azdo-governance/logs/*.log {
    daily
    rotate 90
    compress
    delaycompress
    missingok
    notifempty
    create 0640 azdo-governance azdo-governance
}
```

**Health Check Script:**
```bash
#!/bin/bash
# /opt/azdo-governance/healthcheck.sh

LOG_FILE="/opt/azdo-governance/logs/governance_$(date +%Y%m%d).log"

# Check if analysis ran today
if grep -q "Analysis completed" "$LOG_FILE"; then
    echo "OK: Analysis completed successfully today"
    exit 0
else
    echo "CRITICAL: No successful analysis today"
    exit 2
fi
```

### 10. Backup Strategy

```bash
# Database backup (PostgreSQL)
pg_dump -U governance_app -h localhost governance > backup_$(date +%Y%m%d).sql

# Application backup
tar -czf governance_backup_$(date +%Y%m%d).tar.gz \
  /opt/azdo-governance/config \
  /opt/azdo-governance/data \
  /opt/azdo-governance/logs

# Automated backup script
cat > /opt/azdo-governance/backup.sh <<'EOF'
#!/bin/bash
BACKUP_DIR="/backup/azdo-governance"
DATE=$(date +%Y%m%d)

mkdir -p $BACKUP_DIR

# Backup database
pg_dump -U governance_app governance | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Backup data
tar -czf $BACKUP_DIR/data_$DATE.tar.gz /opt/azdo-governance/data

# Keep only last 30 days
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete
EOF

chmod +x /opt/azdo-governance/backup.sh

# Add to crontab (daily at 1 AM)
0 1 * * * /opt/azdo-governance/backup.sh
```

## Post-Deployment Validation

```bash
# 1. Check service status
sudo systemctl status azdo-governance.timer  # Linux
# or
Get-ScheduledTask -TaskName "AzDO Governance Analysis"  # Windows

# 2. Verify database connection
python -c "from src.core.database import DatabaseClient; db = DatabaseClient(); print('DB OK')"

# 3. Test Azure DevOps connection
python -c "from src.clients.azdo_client import AzureDevOpsClient; from src.core.config import get_config, get_config_loader; config = get_config(environment='production'); loader = get_config_loader(); client = AzureDevOpsClient(config.azure_devops, loader.get_azdo_pat()); print('AZDO OK' if client.test_connection() else 'AZDO FAIL')"

# 4. Check report generation
ls -lh reports/

# 5. Verify logs
tail -n 50 logs/governance_*.log
```

## Troubleshooting

### Database Connection Issues
```bash
# Test database connectivity
psql -h db-server.example.com -U governance_app -d governance

# Check network
telnet db-server.example.com 5432
```

### Key Vault Authentication Issues
```bash
# Verify Azure CLI login
az account show

# Test secret retrieval
az keyvault secret show --vault-name "kv-azdo-gov-prod" --name "AzureDevOpsPAT"

# Check Managed Identity (if in Azure)
curl 'http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://vault.azure.net' -H Metadata:true
```

### Performance Issues
```bash
# Check system resources
htop
df -h
free -m

# Monitor database size
du -sh /opt/azdo-governance/data/

# Check database performance
EXPLAIN ANALYZE SELECT * FROM work_items LIMIT 100;
```

## Rollback Procedure

```bash
# Stop scheduled task
sudo systemctl stop azdo-governance.timer  # Linux

# Restore from backup
cd /backup/azdo-governance
tar -xzf data_YYYYMMDD.tar.gz -C /
gunzip -c db_YYYYMMDD.sql.gz | psql -U governance_app governance

# Restart
sudo systemctl start azdo-governance.timer
```

## Scaling Considerations

For large-scale deployments (10+ projects, 100K+ work items):

1. **Use PostgreSQL or SQL Server** instead of SQLite
2. **Implement database partitioning** for work_items table
3. **Add caching layer** (Redis) for frequently accessed data
4. **Run parallel analyses** for different projects
5. **Archive old data** (>1 year) to separate storage
6. **Monitor resource usage** and scale as needed

## Security Audit Checklist

- [ ] PAT tokens rotated every 90 days
- [ ] Key Vault access logs reviewed monthly
- [ ] Database credentials stored securely
- [ ] Application logs reviewed for unauthorized access
- [ ] File permissions verified (no world-readable sensitive files)
- [ ] Network access restricted (firewall rules)
- [ ] Backups encrypted and stored securely
- [ ] Service account has minimum required permissions

---

**Deployment Version**: 1.0.0  
**Last Updated**: October 2025  
**Maintained By**: IT Governance Team
