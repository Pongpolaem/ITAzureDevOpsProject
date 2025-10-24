# src/main.py
"""
Main application entry point for Azure DevOps Governance Platform v1.0
Production-ready standalone version
"""

import sys
import os
import argparse
from pathlib import Path
from datetime import datetime
from typing import List
import logging

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import get_config, get_config_loader
from src.core.logging_config import setup_logging, get_logger, LogContext
from src.core.database import DatabaseClient
from src.clients.azdo_client import AzureDevOpsClient
from src.analytics.analytics_engine import AnalyticsEngine
from src.reporting.report_generator import ReportGenerator
from src.models.models import ProjectSummary


class GovernancePlatform:
    """Main governance platform orchestrator"""
    
    def __init__(self, config_path: str = None, environment: str = None):
        """
        Initialize governance platform
        
        Args:
            config_path: Path to configuration file
            environment: Environment name (dev, test, prod)
        """
        # Load configuration
        self.config = get_config(config_path, environment)
        self.config_loader = get_config_loader()
        
        # Setup logging
        self.logger = setup_logging(
            log_level=self.config.log_level,
            log_dir="./logs"
        )
        
        self.logger.info("=" * 80)
        self.logger.info("Azure DevOps Governance Platform v1.0")
        self.logger.info(f"Environment: {self.config.environment}")
        self.logger.info("=" * 80)
        
        # Initialize components
        self.db_client = None
        self.azdo_client = None
        self.analytics_engine = None
        self.report_generator = None
        
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize all platform components"""
        with LogContext(self.logger, "Initializing components"):
            # Database
            if self.config.database.type == 'sqlite':
                connection_string = f"sqlite:///{self.config.database.database}"
            else:
                # Build connection string for other databases
                password = self.config_loader.get_database_password()
                connection_string = self.config.database.connection_string
                if not connection_string and self.config.database.host:
                    connection_string = (
                        f"{self.config.database.type}://{self.config.database.username}:{password}@"
                        f"{self.config.database.host}:{self.config.database.port}/{self.config.database.database}"
                    )
            
            self.db_client = DatabaseClient(
                connection_string=connection_string,
                db_type=self.config.database.type
            )
            
            # Azure DevOps client
            pat_token = self.config_loader.get_azdo_pat()
            self.azdo_client = AzureDevOpsClient(
                config=self.config.azure_devops,
                pat_token=pat_token
            )
            
            # Test Azure DevOps connection
            if not self.azdo_client.test_connection():
                raise RuntimeError("Failed to connect to Azure DevOps")
            
            # Analytics engine
            self.analytics_engine = AnalyticsEngine(self.config.analysis)
            
            # Report generator
            self.report_generator = ReportGenerator(self.config.reporting)
            
            self.logger.info("All components initialized successfully")
    
    def run_analysis(self, projects: List[str] = None) -> List[ProjectSummary]:
        """
        Run governance analysis for specified projects
        
        Args:
            projects: List of project names to analyze (None = all configured projects)
            
        Returns:
            List of project summaries
        """
        self.logger.info("Starting governance analysis")
        
        # Determine which projects to analyze
        if projects is None:
            projects = self.config.azure_devops.projects
        
        if not projects:
            self.logger.error("No projects specified for analysis")
            raise ValueError("No projects to analyze")
        
        self.logger.info(f"Analyzing {len(projects)} project(s): {', '.join(projects)}")
        
        summaries = []
        
        for project_name in projects:
            try:
                summary = self._analyze_project(project_name)
                summaries.append(summary)
            except Exception as e:
                self.logger.error(f"Failed to analyze project {project_name}: {e}")
                # Continue with other projects
        
        if not summaries:
            raise RuntimeError("Failed to analyze any projects")
        
        self.logger.info(f"Analysis completed for {len(summaries)} project(s)")
        return summaries
    
    def _analyze_project(self, project_name: str) -> ProjectSummary:
        """
        Analyze a single project
        
        Args:
            project_name: Name of the project
            
        Returns:
            Project summary
        """
        with LogContext(self.logger, f"Analyzing project: {project_name}"):
            # Step 1: Fetch work items from Azure DevOps
            work_items = self.azdo_client.get_work_items_for_project(project_name)
            
            if not work_items:
                self.logger.warning(f"No work items found for project: {project_name}")
                raise ValueError(f"No work items found for project: {project_name}")
            
            # Step 2: Save work items to database
            snapshot_date = datetime.now()
            self.db_client.save_work_items(work_items, snapshot_date)
            self.db_client.log_action(
                action="data_collection",
                details=f"Collected {len(work_items)} items for {project_name}"
            )
            
            # Step 3: Run analytics
            summary = self.analytics_engine.analyze_project(project_name, work_items)
            
            # Step 4: Save metrics to database
            self.db_client.save_metrics(summary.metrics)
            
            # Step 5: Save governance issues to database
            if summary.governance_issues:
                self.db_client.save_governance_issues(summary.governance_issues)
            
            self.db_client.log_action(
                action="analysis_complete",
                details=f"Project: {project_name}, Issues: {len(summary.governance_issues)}"
            )
            
            return summary
    
    def generate_reports(self, summaries: List[ProjectSummary]) -> dict:
        """
        Generate all configured reports
        
        Args:
            summaries: List of project summaries
            
        Returns:
            Dictionary of generated report paths
        """
        with LogContext(self.logger, "Generating reports"):
            report_paths = self.report_generator.generate_all_reports(summaries)
            
            self.db_client.log_action(
                action="reports_generated",
                details=f"Generated: {', '.join(report_paths.keys())}"
            )
            
            return report_paths
    
    def send_alerts(self, summaries: List[ProjectSummary]):
        """
        Send alerts for critical issues (if configured)
        
        Args:
            summaries: List of project summaries
        """
        if not self.config.alerting.enabled:
            self.logger.info("Alerting is disabled")
            return
        
        with LogContext(self.logger, "Checking alert conditions"):
            alerts_sent = 0
            
            for summary in summaries:
                # Check demand/supply ratio threshold
                if (self.config.alerting.alert_on_high_demand_ratio and
                    summary.metrics.demand_supply_ratio > self.config.analysis.demand_supply_threshold):
                    
                    self.logger.warning(
                        f"Alert: High demand/supply ratio for {summary.project_name}: "
                        f"{summary.metrics.demand_supply_ratio:.2f}x"
                    )
                    alerts_sent += 1
                
                # Check stale items
                if (self.config.alerting.alert_on_stale_items and
                    summary.metrics.stale_items > 0):
                    
                    self.logger.warning(
                        f"Alert: {summary.metrics.stale_items} stale items in {summary.project_name}"
                    )
                    alerts_sent += 1
            
            if alerts_sent > 0:
                self.logger.info(f"Generated {alerts_sent} alert(s)")
                # TODO: Implement actual email/Teams/Slack notifications
                self.logger.info("Note: Email/Teams notifications not yet implemented in v1.0")
    
    def run(self, projects: List[str] = None) -> dict:
        """
        Run complete governance analysis workflow
        
        Args:
            projects: List of project names to analyze
            
        Returns:
            Dictionary with analysis results and report paths
        """
        try:
            # Run analysis
            summaries = self.run_analysis(projects)
            
            # Generate reports
            report_paths = self.generate_reports(summaries)
            
            # Send alerts if configured
            self.send_alerts(summaries)
            
            # Print summary
            self._print_summary(summaries, report_paths)
            
            return {
                'success': True,
                'summaries': summaries,
                'report_paths': report_paths
            }
            
        except Exception as e:
            self.logger.error(f"Governance analysis failed: {e}", exc_info=True)
            self.db_client.log_action(
                action="analysis_failed",
                details=str(e),
                success=False
            )
            return {
                'success': False,
                'error': str(e)
            }
    
    def _print_summary(self, summaries: List[ProjectSummary], report_paths: dict):
        """Print analysis summary to console"""
        self.logger.info("")
        self.logger.info("=" * 80)
        self.logger.info("ANALYSIS SUMMARY")
        self.logger.info("=" * 80)
        
        for summary in summaries:
            metrics = summary.metrics
            critical_issues = len(summary.get_critical_issues())
            
            self.logger.info("")
            self.logger.info(f"Project: {summary.project_name}")
            self.logger.info(f"  Backlog: {metrics.backlog_size:,} items")
            self.logger.info(f"  Demand/Supply Ratio: {metrics.demand_supply_ratio:.2f}x")
            self.logger.info(f"  Team Size: {metrics.team_size}")
            self.logger.info(f"  Critical Issues: {critical_issues}")
            self.logger.info(f"  Avg Age: {metrics.average_age_days:.1f} days")
        
        self.logger.info("")
        self.logger.info("Reports Generated:")
        for report_type, path in report_paths.items():
            if isinstance(path, dict):
                self.logger.info(f"  {report_type}: {len(path)} files")
            else:
                self.logger.info(f"  {report_type}: {path}")
        
        self.logger.info("=" * 80)
    
    def close(self):
        """Cleanup resources"""
        if self.azdo_client:
            self.azdo_client.close()
        self.logger.info("Governance platform shutdown complete")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Azure DevOps Governance Analysis Platform v1.0',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default config
  python -m src.main
  
  # Run with specific config file
  python -m src.main --config config/config.prod.yaml
  
  # Run for specific projects
  python -m src.main --projects "IT-Develop2025" "Project2"
  
  # Run in test environment
  python -m src.main --environment test
        """
    )
    
    parser.add_argument(
        '--config',
        type=str,
        help='Path to configuration file'
    )
    
    parser.add_argument(
        '--environment',
        type=str,
        choices=['development', 'test', 'production'],
        help='Environment name'
    )
    
    parser.add_argument(
        '--projects',
        nargs='+',
        help='List of projects to analyze'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='Azure DevOps Governance Platform v1.0'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize platform
        platform = GovernancePlatform(
            config_path=args.config,
            environment=args.environment
        )
        
        # Run analysis
        result = platform.run(projects=args.projects)
        
        # Cleanup
        platform.close()
        
        # Exit with appropriate code
        sys.exit(0 if result['success'] else 1)
        
    except KeyboardInterrupt:
        print("\nAnalysis interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
