# Azure DevOps Governance Platform v1.0

**Production-ready standalone version** of the Azure DevOps governance analysis tool. This platform analyzes demand/supply imbalances, identifies governance issues, and generates comprehensive reports to support IT governance committees.

## 🚀 What's New in v1.0

This production-ready version addresses all critical issues from the POC:

- ✅ **Secure credential management** (Azure Key Vault integration, no hardcoded PATs)
- ✅ **Database persistence** (SQLite, PostgreSQL, SQL Server support)
- ✅ **Automated scheduling ready** (can run as cron job or scheduled task)
- ✅ **Multi-project support** (analyze multiple projects in one run)
- ✅ **Comprehensive error handling** and logging
- ✅ **Multiple report formats** (HTML, CSV, Excel)
- ✅ **Configurable thresholds** and alerts
- ✅ **Historical data tracking**

## 📋 Prerequisites

- **Python 3.9+**
- **Azure DevOps** access with PAT token
- **Azure Key Vault** (recommended for production) OR environment variables
- **Disk space**: ~100MB for application + database storage

## 🔧 Installation

### Option 1: Quick Setup (Recommended)

```bash
# Clone or extract the application
cd azdo-governance-v1

# Run setup script
python setup.py install

# Set up your PAT token (choose one method)
# Method 1: Environment variable (development)
export AZDO_PAT="your-pat-token-here"

# Method 2: Azure Key Vault (production)
# Store your PAT in Key Vault with name "AzureDevOpsPAT"
az keyvault secret set --vault-name "kv-azdo-gov-prod" --name "AzureDevOpsPAT" --value "your-pat-token"
```

### Option 2: Manual Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Create required directories
mkdir -p data logs reports config

# Copy configuration template
cp config/config.yaml config/config.development.yaml

# Edit configuration with your settings
nano config/config.development.yaml
```

## ⚙️ Configuration

### 1. Basic Configuration

Edit `config/config.yaml` or create environment-specific configs:

```yaml
azure_devops:
  organization: "YourOrganization"
  projects:
    - "Project1"
    - "Project2"

database:
  type: "sqlite"  # or postgresql, sqlserver
  database: "./data/governance.db"

use_key_vault: false  # Set true for production
```

### 2. Security Configuration

**Development (Environment Variable):**
```bash
export AZDO_PAT="your-pat-token"
python -m src.main
```

**Production (Azure Key Vault):**
1. Create Azure Key Vault
2. Store PAT: `az keyvault secret set --vault-name "your-vault" --name "AzureDevOpsPAT" --value "token"`
3. Update config:
```yaml
use_key_vault: true
key_vault_url: "https://your-vault.vault.azure.net/"
```
4. Authenticate: `az login` or use Managed Identity

### 3. Database Configuration

**SQLite (Default - Good for < 50k work items):**
```yaml
database:
  type: "sqlite"
  database: "./data/governance.db"
```

**PostgreSQL (Recommended for production):**
```yaml
database:
  type: "postgresql"
  host: "localhost"
  port: 5432
  database: "governance"
  username: "governance_user"
  # password retrieved from Key Vault or env var DB_PASSWORD
```

**SQL Server:**
```yaml
database:
  type: "sqlserver"
  host: "sql-server.database.windows.net"
  port: 1433
  database: "governance"
  username: "governance_user"
```

## 🎯 Usage

### Basic Usage

```bash
# Analyze all configured projects
python -m src.main

# Analyze specific projects
python -m src.main --projects "IT-Develop2025" "Project2"

# Use production config
python -m src.main --environment production

# Use custom config file
python -m src.main --config /path/to/config.yaml
```

### Command-Line Options

```bash
Options:
  --config PATH              Path to configuration file
  --environment ENV          Environment (development/test/production)
  --projects PROJECT [...]   List of projects to analyze
  --version                  Show version
  --help                     Show help message
```

### Examples

```bash
# Development run
export AZDO_PAT="your-dev-token"
python -m src.main --environment development

# Production run with Key Vault
python -m src.main --environment production

# Analyze single project
python -m src.main --projects "IT-Develop2025"

# Run with custom config
python -m src.main --config config/custom.yaml
```

## 📊 Output

### Reports Generated

The platform generates three types of reports in `./reports/`:

1. **HTML Report** (`governance_report_YYYYMMDD_HHMMSS.html`)
   - Interactive dashboard with KPIs
   - Demand/supply analysis
   - Team workload visualization
   - Governance issues list

2. **CSV Reports** (per project)
   - `ProjectName_metrics_YYYYMMDD_HHMMSS.csv` - Key metrics
   - `ProjectName_issues_YYYYMMDD_HHMMSS.csv` - Governance issues

3. **Excel Report** (`governance_report_YYYYMMDD_HHMMSS.xlsx`)
   - Executive summary sheet
   - Per-project detailed sheets
   - Charts and visualizations

### Database

All data is persisted in the configured database:
- **work_items**: Historical work item snapshots
- **daily_metrics**: Demand/supply metrics over time
- **governance_issues**: Identified issues
- **audit_log**: All operations and changes

### Logs

Detailed logs are written to `./logs/governance_YYYYMMDD.log`:
- INFO: Normal operations
- WARNING: Alert conditions
- ERROR: Failures and issues

## 🔄 Automation

### Cron Job (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add entry to run daily at 2 AM
0 2 * * * cd /path/to/azdo-governance-v1 && /usr/bin/python3 -m src.main --environment production >> /var/log/governance.log 2>&1
```

### Task Scheduler (Windows)

```powershell
# Create scheduled task
$action = New-ScheduledTaskAction -Execute 'python' -Argument '-m src.main --environment production' -WorkingDirectory 'C:\path\to\azdo-governance-v1'
$trigger = New-ScheduledTaskTrigger -Daily -At 2am
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "AzDO Governance Analysis"
```

### Azure DevOps Pipeline

```yaml
# azure-pipelines.yml
trigger:
  schedules:
  - cron: "0 2 * * *"  # 2 AM daily
    branches:
      include:
      - main

pool:
  vmImage: 'ubuntu-latest'

steps:
- task: UsePythonVersion@0
  inputs:
    versionSpec: '3.9'

- script: |
    pip install -r requirements.txt
    python -m src.main --environment production
  env:
    AZURE_TENANT_ID: $(TenantId)
    AZURE_CLIENT_ID: $(ClientId)
    AZURE_CLIENT_SECRET: $(ClientSecret)
  displayName: 'Run Governance Analysis'
```

## 🔍 Troubleshooting

### Common Issues

**"Failed to connect to Azure DevOps"**
- Verify PAT token is valid and not expired
- Check organization name in config
- Ensure PAT has "Work Items (Read)" permission

**"Key Vault authentication failed"**
- Run `az login` to authenticate
- Verify Key Vault URL is correct
- Ensure you have "Get" permission on secrets

**"No work items found"**
- Verify project name matches exactly (case-sensitive)
- Check that project exists in your organization
- Ensure PAT has access to the project

**"Database connection failed"**
- For SQLite: Ensure data/ directory exists
- For PostgreSQL/SQL Server: Verify connection string
- Check database password in Key Vault or environment

### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python -m src.main
```

### Check Logs

```bash
# View latest log
tail -f logs/governance_$(date +%Y%m%d).log

# Search for errors
grep ERROR logs/governance_*.log
```

## 📈 Key Metrics Explained

- **Demand/Supply Ratio**: New items vs. completed items (30-day window)
  - < 1.0: Supply exceeds demand (healthy)
  - 1.0-1.5: Balanced
  - 1.5-2.0: Warning - demand exceeding supply
  - \> 2.0: Critical - unsustainable backlog growth

- **Backlog Size**: Number of active (non-closed) work items

- **Average Age**: Mean age of active work items in days

- **Stale Items**: Items open > 180 days (configurable)

- **Team Size**: Number of unique people with assigned items

## 🔐 Security Best Practices

1. **Never commit PAT tokens** to version control
2. **Use Key Vault** for production deployments
3. **Rotate PAT tokens** every 90 days
4. **Limit PAT scope** to "Work Items (Read)" only
5. **Use Managed Identity** when running in Azure
6. **Review audit logs** regularly
7. **Secure database** with appropriate access controls

## 🚀 Roadmap to Phase 2

The current v1.0 is a production-ready standalone application. Future enhancements:

- [ ] Azure Functions deployment (serverless)
- [ ] Real-time email/Teams/Slack notifications
- [ ] Power BI dashboard integration
- [ ] Machine learning for predictive analytics
- [ ] REST API for programmatic access
- [ ] Web-based UI
- [ ] Multi-organization support
- [ ] Advanced forecasting models

## 📞 Support

For issues, questions, or feature requests:
1. Check the [troubleshooting section](#troubleshooting)
2. Review logs in `./logs/`
3. Contact your IT governance team

## 📝 License

Copyright (c) 2025 MuangthaiinsurancePCL. All rights reserved.

## 🙏 Acknowledgments

Migrated and enhanced from PowerShell POC v2.0 with:
- Security hardening (Key Vault integration)
- Production-grade error handling
- Database persistence layer
- Multi-format reporting
- Comprehensive logging

---

**Version**: 1.0.0  
**Last Updated**: October 2025  
**Status**: Production Ready ✅
