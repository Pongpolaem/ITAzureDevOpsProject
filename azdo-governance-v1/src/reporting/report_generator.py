# src/reporting/report_generator.py
"""
Report generation for governance analysis
Supports HTML, CSV, and Excel formats
"""

import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional
import csv
import json
import logging

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter

from ..models.models import ProjectSummary, DemandSupplyMetrics, GovernanceIssue, TeamMemberLoad
from ..core.config import ReportingConfig

logger = logging.getLogger("governance.reporting")


class ReportGenerator:
    """Generate governance analysis reports in multiple formats"""
    
    def __init__(self, config: ReportingConfig):
        """
        Initialize report generator
        
        Args:
            config: Reporting configuration
        """
        self.config = config
        self.output_dir = Path(config.output_directory)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Report generator initialized. Output: {self.output_dir}")
    
    def generate_all_reports(self, summaries: List[ProjectSummary]) -> dict:
        """
        Generate all configured report types
        
        Args:
            summaries: List of project summaries
            
        Returns:
            Dictionary of generated report paths
        """
        report_paths = {}
        
        if self.config.generate_html:
            html_path = self.generate_html_report(summaries)
            report_paths['html'] = html_path
        
        if self.config.generate_csv:
            csv_paths = self.generate_csv_reports(summaries)
            report_paths['csv'] = csv_paths
        
        if self.config.generate_excel:
            excel_path = self.generate_excel_report(summaries)
            report_paths['excel'] = excel_path
        
        logger.info(f"Generated reports: {list(report_paths.keys())}")
        return report_paths
    
    def generate_html_report(self, summaries: List[ProjectSummary]) -> str:
        """
        Generate HTML report
        Migrated from PowerShell Generate-GovernanceJustificationReport
        
        Args:
            summaries: List of project summaries
            
        Returns:
            Path to generated HTML file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"governance_report_{timestamp}.html"
        filepath = self.output_dir / filename
        
        html = self._build_html_content(summaries)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        logger.info(f"Generated HTML report: {filepath}")
        return str(filepath)
    
    def _build_html_content(self, summaries: List[ProjectSummary]) -> str:
        """Build HTML content"""
        html_parts = [self._html_header()]
        
        # Executive summary
        html_parts.append(self._html_executive_summary(summaries))
        
        # Per-project analysis
        for summary in summaries:
            html_parts.append(self._html_project_section(summary))
        
        html_parts.append(self._html_footer())
        
        return '\n'.join(html_parts)
    
    def _html_header(self) -> str:
        """HTML header with CSS"""
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Azure DevOps Governance Report</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #0078d4;
            border-bottom: 3px solid #0078d4;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #333;
            margin-top: 30px;
            border-left: 4px solid #0078d4;
            padding-left: 15px;
        }}
        h3 {{
            color: #555;
        }}
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }}
        .kpi-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .kpi-card.warning {{
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }}
        .kpi-card.critical {{
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        }}
        .kpi-label {{
            font-size: 14px;
            opacity: 0.9;
            margin-bottom: 5px;
        }}
        .kpi-value {{
            font-size: 32px;
            font-weight: bold;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{
            background-color: #0078d4;
            color: white;
            font-weight: 600;
        }}
        tr:hover {{
            background-color: #f5f5f5;
        }}
        .severity-critical {{
            color: #d13438;
            font-weight: bold;
        }}
        .severity-high {{
            color: #ff8c00;
            font-weight: bold;
        }}
        .severity-medium {{
            color: #ffd700;
        }}
        .severity-low {{
            color: #90ee90;
        }}
        .section {{
            margin: 30px 0;
            padding: 20px;
            background-color: #fafafa;
            border-radius: 8px;
        }}
        .footer {{
            margin-top: 50px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            text-align: center;
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 Azure DevOps Governance Analysis Report</h1>
        <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
"""
    
    def _html_executive_summary(self, summaries: List[ProjectSummary]) -> str:
        """Generate executive summary section"""
        # Calculate aggregate metrics
        total_items = sum(s.metrics.total_work_items for s in summaries)
        total_backlog = sum(s.metrics.backlog_size for s in summaries)
        total_issues = sum(len(s.governance_issues) for s in summaries)
        avg_demand_ratio = sum(s.metrics.demand_supply_ratio for s in summaries) / len(summaries)
        
        return f"""
        <div class="section">
            <h2>Executive Summary</h2>
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-label">Total Projects</div>
                    <div class="kpi-value">{len(summaries)}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-label">Total Work Items</div>
                    <div class="kpi-value">{total_items:,}</div>
                </div>
                <div class="kpi-card {"critical" if total_backlog > 5000 else "warning" if total_backlog > 2000 else ""}">
                    <div class="kpi-label">Total Backlog</div>
                    <div class="kpi-value">{total_backlog:,}</div>
                </div>
                <div class="kpi-card {"critical" if avg_demand_ratio > 2 else "warning" if avg_demand_ratio > 1.5 else ""}">
                    <div class="kpi-label">Avg Demand/Supply Ratio</div>
                    <div class="kpi-value">{avg_demand_ratio:.2f}x</div>
                </div>
                <div class="kpi-card critical">
                    <div class="kpi-label">Governance Issues</div>
                    <div class="kpi-value">{total_issues:,}</div>
                </div>
            </div>
        </div>
"""
    
    def _html_project_section(self, summary: ProjectSummary) -> str:
        """Generate project-specific section"""
        metrics = summary.metrics
        
        return f"""
        <div class="section">
            <h2>📊 Project: {summary.project_name}</h2>
            
            <h3>Demand/Supply Metrics</h3>
            <table>
                <tr>
                    <th>Metric</th>
                    <th>Value</th>
                </tr>
                <tr>
                    <td>Total Work Items</td>
                    <td>{metrics.total_work_items:,}</td>
                </tr>
                <tr>
                    <td>Backlog Size</td>
                    <td>{metrics.backlog_size:,}</td>
                </tr>
                <tr>
                    <td>New Items (30d)</td>
                    <td>{metrics.new_items_30d:,}</td>
                </tr>
                <tr>
                    <td>Completed Items (30d)</td>
                    <td>{metrics.completed_items_30d:,}</td>
                </tr>
                <tr>
                    <td>Demand/Supply Ratio</td>
                    <td><span class="{'severity-critical' if metrics.demand_supply_ratio > 2 else 'severity-high' if metrics.demand_supply_ratio > 1.5 else ''}">{metrics.demand_supply_ratio:.2f}x</span></td>
                </tr>
                <tr>
                    <td>Weekly Demand Rate</td>
                    <td>{metrics.weekly_demand_rate} items/week</td>
                </tr>
                <tr>
                    <td>Weekly Completion Rate</td>
                    <td>{metrics.weekly_completion_rate} items/week</td>
                </tr>
                <tr>
                    <td>Average Age</td>
                    <td>{metrics.average_age_days:.1f} days</td>
                </tr>
                <tr>
                    <td>Team Size</td>
                    <td>{metrics.team_size}</td>
                </tr>
            </table>
            
            <h3>Top Overloaded Team Members</h3>
            <table>
                <tr>
                    <th>Team Member</th>
                    <th>Assigned Items</th>
                    <th>Completed (30d)</th>
                    <th>Avg Age (days)</th>
                    <th>High Priority</th>
                </tr>
                {self._html_team_loads_rows(summary.get_overloaded_members()[:10])}
            </table>
            
            <h3>Critical Governance Issues</h3>
            <table>
                <tr>
                    <th>Work Item ID</th>
                    <th>Type</th>
                    <th>Severity</th>
                    <th>Description</th>
                </tr>
                {self._html_issues_rows(summary.get_critical_issues()[:20])}
            </table>
        </div>
"""
    
    def _html_team_loads_rows(self, team_loads: List[TeamMemberLoad]) -> str:
        """Generate table rows for team loads"""
        if not team_loads:
            return '<tr><td colspan="5">No overloaded team members</td></tr>'
        
        rows = []
        for load in team_loads:
            rows.append(f"""
                <tr>
                    <td>{load.name}</td>
                    <td>{load.assigned_items}</td>
                    <td>{load.completed_items_30d}</td>
                    <td>{load.average_age_days:.1f}</td>
                    <td>{load.high_priority_items}</td>
                </tr>
            """)
        return '\n'.join(rows)
    
    def _html_issues_rows(self, issues: List[GovernanceIssue]) -> str:
        """Generate table rows for governance issues"""
        if not issues:
            return '<tr><td colspan="4">No critical issues found</td></tr>'
        
        rows = []
        for issue in issues:
            severity_class = f"severity-{issue.severity.lower()}"
            rows.append(f"""
                <tr>
                    <td>{issue.work_item_id}</td>
                    <td>{issue.issue_type}</td>
                    <td><span class="{severity_class}">{issue.severity}</span></td>
                    <td>{issue.description}</td>
                </tr>
            """)
        return '\n'.join(rows)
    
    def _html_footer(self) -> str:
        """HTML footer"""
        return """
        <div class="footer">
            <p>Generated by Azure DevOps Governance Platform v1.0</p>
            <p>For questions or support, contact your IT governance team</p>
        </div>
    </div>
</body>
</html>
"""
    
    def generate_csv_reports(self, summaries: List[ProjectSummary]) -> dict:
        """
        Generate CSV reports for each project
        
        Args:
            summaries: List of project summaries
            
        Returns:
            Dictionary of CSV file paths
        """
        csv_paths = {}
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for summary in summaries:
            # Metrics CSV
            metrics_filename = f"{summary.project_name}_metrics_{timestamp}.csv"
            metrics_path = self.output_dir / metrics_filename
            self._write_metrics_csv(summary.metrics, metrics_path)
            csv_paths[f'{summary.project_name}_metrics'] = str(metrics_path)
            
            # Issues CSV
            issues_filename = f"{summary.project_name}_issues_{timestamp}.csv"
            issues_path = self.output_dir / issues_filename
            self._write_issues_csv(summary.governance_issues, issues_path)
            csv_paths[f'{summary.project_name}_issues'] = str(issues_path)
        
        logger.info(f"Generated {len(csv_paths)} CSV files")
        return csv_paths
    
    def _write_metrics_csv(self, metrics: DemandSupplyMetrics, filepath: Path):
        """Write metrics to CSV"""
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Metric', 'Value'])
            
            for key, value in metrics.to_dict().items():
                writer.writerow([key, value])
    
    def _write_issues_csv(self, issues: List[GovernanceIssue], filepath: Path):
        """Write issues to CSV"""
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Work Item ID', 'Project', 'Type', 'Severity', 'Description', 'Detected Date', 'Status'])
            
            for issue in issues:
                writer.writerow([
                    issue.work_item_id,
                    issue.project_name,
                    issue.issue_type,
                    issue.severity,
                    issue.description,
                    issue.detected_date.isoformat(),
                    issue.status
                ])
    
    def generate_excel_report(self, summaries: List[ProjectSummary]) -> str:
        """
        Generate comprehensive Excel report
        
        Args:
            summaries: List of project summaries
            
        Returns:
            Path to generated Excel file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"governance_report_{timestamp}.xlsx"
        filepath = self.output_dir / filename
        
        wb = Workbook()
        
        # Remove default sheet
        if 'Sheet' in wb.sheetnames:
            del wb['Sheet']
        
        # Create summary sheet
        self._create_summary_sheet(wb, summaries)
        
        # Create per-project sheets
        for summary in summaries:
            self._create_project_sheet(wb, summary)
        
        wb.save(filepath)
        logger.info(f"Generated Excel report: {filepath}")
        
        return str(filepath)
    
    def _create_summary_sheet(self, wb: Workbook, summaries: List[ProjectSummary]):
        """Create executive summary sheet"""
        sheet = wb.create_sheet('Summary', 0)
        
        # Header
        sheet['A1'] = 'Azure DevOps Governance Summary'
        sheet['A1'].font = Font(size=16, bold=True, color='FFFFFF')
        sheet['A1'].fill = PatternFill('solid', fgColor='0078D4')
        sheet['A1'].alignment = Alignment(horizontal='center')
        sheet.merge_cells('A1:F1')
        
        sheet['A2'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        sheet.merge_cells('A2:F2')
        
        # Column headers
        row = 4
        headers = ['Project', 'Backlog', 'D/S Ratio', 'Team Size', 'Issues', 'Health']
        for col, header in enumerate(headers, start=1):
            cell = sheet.cell(row=row, column=col)
            cell.value = header
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='0078D4')
            cell.alignment = Alignment(horizontal='center')
        
        # Data rows
        for summary in summaries:
            row += 1
            sheet.cell(row=row, column=1).value = summary.project_name
            sheet.cell(row=row, column=2).value = summary.metrics.backlog_size
            sheet.cell(row=row, column=3).value = summary.metrics.demand_supply_ratio
            sheet.cell(row=row, column=4).value = summary.metrics.team_size
            sheet.cell(row=row, column=5).value = len([i for i in summary.governance_issues if i.status == 'Open'])
            
            # Health indicator
            if summary.metrics.demand_supply_ratio > 2:
                health = 'Critical'
                color = 'FF0000'
            elif summary.metrics.demand_supply_ratio > 1.5:
                health = 'Warning'
                color = 'FFA500'
            else:
                health = 'Good'
                color = '00FF00'
            
            cell = sheet.cell(row=row, column=6)
            cell.value = health
            cell.font = Font(bold=True, color=color)
        
        # Adjust column widths
        for col in range(1, 7):
            sheet.column_dimensions[get_column_letter(col)].width = 15
    
    def _create_project_sheet(self, wb: Workbook, summary: ProjectSummary):
        """Create project-specific sheet"""
        sheet = wb.create_sheet(summary.project_name[:31])  # Excel limits sheet names to 31 chars
        
        # Project header
        sheet['A1'] = f"Project: {summary.project_name}"
        sheet['A1'].font = Font(size=14, bold=True)
        sheet.merge_cells('A1:D1')
        
        # Metrics section
        row = 3
        sheet.cell(row=row, column=1).value = "Key Metrics"
        sheet.cell(row=row, column=1).font = Font(bold=True, size=12)
        
        metrics_data = [
            ('Total Work Items', summary.metrics.total_work_items),
            ('Backlog Size', summary.metrics.backlog_size),
            ('New Items (30d)', summary.metrics.new_items_30d),
            ('Completed Items (30d)', summary.metrics.completed_items_30d),
            ('Demand/Supply Ratio', f"{summary.metrics.demand_supply_ratio:.2f}x"),
            ('Average Age', f"{summary.metrics.average_age_days:.1f} days"),
            ('Team Size', summary.metrics.team_size),
            ('Unassigned Items', summary.metrics.unassigned_items),
            ('Stale Items', summary.metrics.stale_items)
        ]
        
        for metric_name, metric_value in metrics_data:
            row += 1
            sheet.cell(row=row, column=1).value = metric_name
            sheet.cell(row=row, column=2).value = metric_value
        
        # Adjust column widths
        sheet.column_dimensions['A'].width = 25
        sheet.column_dimensions['B'].width = 15
