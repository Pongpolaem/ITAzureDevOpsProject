# Quick Start Guide - Azure DevOps Governance Platform v1.0

Get up and running in 5 minutes!

## ⚡ Quick Install

```bash
# 1. Navigate to the application directory
cd azdo-governance-v1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your PAT token (IMPORTANT: Use your own token, not the one from POC!)
export AZDO_PAT="your-new-pat-token-here"
```

## 🔑 Get Your PAT Token

### Create a NEW PAT token (IMPORTANT!)
1. Go to https://dev.azure.com/YourOrganization/_usersSettings/tokens
2. Click "New Token"
3. Set these permissions:
   - **Work Items**: Read
   - **Project and Team**: Read
4. Set expiration (recommend 90 days)
5. Copy the token immediately (you won't see it again!)

**⚠️ NEVER use the hardcoded token from the POC - it's exposed and insecure!**

## ⚙️ Minimum Configuration

Edit `config/config.yaml`:

```yaml
azure_devops:
  organization: "MuangthaiinsurancePCL"  # Your org name
  projects:
    - "IT-Develop2025"  # Your project(s)

database:
  type: "sqlite"
  database: "./data/governance.db"

use_key_vault: false  # true for production

log_level: "INFO"
```

## 🚀 Run Your First Analysis

```bash
# Create data directory
mkdir -p data

# Run analysis
python -m src.main

# View results
# - Reports in: ./reports/
# - Logs in: ./logs/
# - Data in: ./data/governance.db
```

## 📊 View Reports

```bash
# Open HTML report (generated in ./reports/)
# On Mac/Linux:
open reports/governance_report_*.html

# On Windows:
start reports\governance_report_*.html
```

## 🔧 Troubleshooting

### "Failed to connect to Azure DevOps"
```bash
# Check your PAT token
echo $AZDO_PAT

# Verify organization name
# It should match the URL: https://dev.azure.com/YOUR_ORG_NAME

# Test connection manually
curl -u :$AZDO_PAT https://dev.azure.com/YOUR_ORG/_apis/projects?api-version=7.0
```

### "No work items found"
```bash
# Verify project name (case-sensitive!)
# Check spelling matches exactly in Azure DevOps
```

### "Module not found"
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

## 📈 What to Expect

**First Run (IT-Develop2025 example):**
- Duration: 1-5 minutes (depending on work item count)
- Output: 
  - 1 HTML report
  - 2 CSV files per project
  - 1 Excel report
  - Database with all data

**Key Metrics You'll See:**
- Demand/Supply Ratio (aim for < 1.5)
- Backlog Size
- Team Workload
- Governance Issues (stale items, unassigned, etc.)

## 🎯 Next Steps

1. **Review the report** - Open the HTML file in your browser
2. **Share with team** - Forward reports to governance committee
3. **Schedule automation** - Set up daily runs (see README.md)
4. **Configure alerts** - Enable email/Teams notifications
5. **Go to production** - Use Azure Key Vault for secrets

## 📚 More Information

- Full documentation: `README.md`
- Technical guide: See documentation files
- Configuration options: `config/config.yaml` comments

## 🆘 Need Help?

Common commands:

```bash
# View help
python -m src.main --help

# Check version
python -m src.main --version

# View logs
tail -f logs/governance_*.log

# Test with single project
python -m src.main --projects "IT-Develop2025"
```

---

**Ready?** Run `python -m src.main` and you're off! 🚀
