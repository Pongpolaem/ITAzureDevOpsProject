# src/analytics/analytics_engine.py
"""
Analytics engine for demand/supply analysis and governance issue detection
Migrated and enhanced from PowerShell POC
"""

from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from collections import Counter
import statistics
import logging

from ..models.models import (
    WorkItem, DemandSupplyMetrics, GovernanceIssue, 
    TeamMemberLoad, ProjectSummary
)
from ..core.config import AnalysisConfig

logger = logging.getLogger("governance.analytics")


class AnalyticsEngine:
    """Analytics engine for governance analysis"""
    
    def __init__(self, config: AnalysisConfig):
        """
        Initialize analytics engine
        
        Args:
            config: Analysis configuration
        """
        self.config = config
        logger.info("Analytics engine initialized")
    
    def analyze_project(self, project_name: str, work_items: List[WorkItem]) -> ProjectSummary:
        """
        Perform complete analysis for a project
        
        Args:
            project_name: Name of the project
            work_items: List of work items
            
        Returns:
            Project summary with all analysis results
        """
        logger.info(f"Starting analysis for project: {project_name} ({len(work_items)} work items)")
        
        # Calculate demand/supply metrics
        metrics = self.calculate_demand_supply_metrics(project_name, work_items)
        
        # Analyze team workload
        team_loads = self.analyze_team_workload(work_items)
        
        # Identify governance issues
        issues = self.identify_governance_issues(work_items)
        
        # Calculate distributions
        items_by_type = self._calculate_distribution_by_type(work_items)
        items_by_state = self._calculate_distribution_by_state(work_items)
        
        summary = ProjectSummary(
            project_name=project_name,
            metrics=metrics,
            team_loads=team_loads,
            governance_issues=issues,
            work_items_by_type=items_by_type,
            work_items_by_state=items_by_state
        )
        
        logger.info(f"Analysis completed for {project_name}: "
                   f"{len(issues)} issues, D/S ratio: {metrics.demand_supply_ratio:.2f}")
        
        return summary
    
    def calculate_demand_supply_metrics(
        self, 
        project_name: str, 
        work_items: List[WorkItem]
    ) -> DemandSupplyMetrics:
        """
        Calculate demand/supply metrics
        Migrated from Get-DemandSupplyAnalysis PowerShell function
        
        Args:
            project_name: Name of the project
            work_items: List of work items
            
        Returns:
            Demand/supply metrics
        """
        now = datetime.now()
        
        # Define time windows
        days_30_ago = now - timedelta(days=30)
        days_60_ago = now - timedelta(days=60)
        days_90_ago = now - timedelta(days=90)
        days_180_ago = now - timedelta(days=180)
        
        # Calculate demand (new items created)
        new_items_30d = len([item for item in work_items if item.created_date >= days_30_ago])
        new_items_60d = len([item for item in work_items if item.created_date >= days_60_ago])
        new_items_90d = len([item for item in work_items if item.created_date >= days_90_ago])
        new_items_180d = len([item for item in work_items if item.created_date >= days_180_ago])
        
        # Calculate supply (completed items)
        completed_states = ['Closed', 'Done', 'Resolved', 'Completed']
        completed_items_30d = len([
            item for item in work_items 
            if item.state in completed_states and item.changed_date >= days_30_ago
        ])
        completed_items_60d = len([
            item for item in work_items 
            if item.state in completed_states and item.changed_date >= days_60_ago
        ])
        completed_items_90d = len([
            item for item in work_items 
            if item.state in completed_states and item.changed_date >= days_90_ago
        ])
        
        # Calculate ratios and rates
        demand_supply_ratio = (
            new_items_30d / completed_items_30d if completed_items_30d > 0 else float('inf')
        )
        demand_supply_gap = new_items_30d - completed_items_30d
        weekly_demand_rate = round(new_items_30d / 4.3, 1)
        weekly_completion_rate = round(completed_items_30d / 4.3, 1)
        
        # Calculate backlog (active items)
        active_items = [item for item in work_items if item.is_active()]
        backlog_size = len(active_items)
        
        # Calculate average age
        avg_age = round(statistics.mean([item.age_days for item in active_items]), 1) if active_items else 0
        
        # Calculate team metrics
        assigned_items = [item for item in work_items if not item.is_unassigned()]
        team_members = set(item.assigned_to for item in assigned_items)
        team_size = len(team_members)
        
        # Count special categories
        unassigned_items = len([item for item in active_items if item.is_unassigned()])
        stale_items = len([item for item in active_items if item.is_stale(self.config.stale_item_days)])
        high_priority_items = len([
            item for item in active_items 
            if item.priority is not None and item.priority <= 1
        ])
        
        # Create metrics object
        metrics = DemandSupplyMetrics(
            project_name=project_name,
            metric_date=now,
            total_work_items=len(work_items),
            new_items_30d=new_items_30d,
            new_items_60d=new_items_60d,
            new_items_90d=new_items_90d,
            new_items_180d=new_items_180d,
            completed_items_30d=completed_items_30d,
            completed_items_60d=completed_items_60d,
            completed_items_90d=completed_items_90d,
            demand_supply_ratio=demand_supply_ratio,
            demand_supply_gap=demand_supply_gap,
            weekly_demand_rate=weekly_demand_rate,
            weekly_completion_rate=weekly_completion_rate,
            backlog_size=backlog_size,
            average_age_days=avg_age,
            team_size=team_size,
            unassigned_items=unassigned_items,
            stale_items=stale_items,
            high_priority_items=high_priority_items
        )
        
        # Calculate projections
        metrics.calculate_projections()
        
        return metrics
    
    def analyze_team_workload(self, work_items: List[WorkItem]) -> List[TeamMemberLoad]:
        """
        Analyze team member workload
        
        Args:
            work_items: List of work items
            
        Returns:
            List of team member loads
        """
        # Get active items only
        active_items = [item for item in work_items if item.is_active()]
        
        # Group by assigned person
        workload_by_member: Dict[str, List[WorkItem]] = {}
        for item in active_items:
            if not item.is_unassigned():
                if item.assigned_to not in workload_by_member:
                    workload_by_member[item.assigned_to] = []
                workload_by_member[item.assigned_to].append(item)
        
        # Calculate metrics for each team member
        team_loads = []
        days_30_ago = datetime.now() - timedelta(days=30)
        completed_states = ['Closed', 'Done', 'Resolved', 'Completed']
        
        for member_name, member_items in workload_by_member.items():
            assigned_count = len(member_items)
            
            # Count completed items in last 30 days
            all_member_items = [
                item for item in work_items 
                if item.assigned_to == member_name
            ]
            completed_30d = len([
                item for item in all_member_items
                if item.state in completed_states and item.changed_date >= days_30_ago
            ])
            
            # Calculate average age of assigned items
            avg_age = round(statistics.mean([item.age_days for item in member_items]), 1)
            
            # Count high priority items
            high_priority = len([
                item for item in member_items
                if item.priority is not None and item.priority <= 1
            ])
            
            # Determine if overloaded
            overloaded = assigned_count > self.config.high_load_threshold
            
            team_load = TeamMemberLoad(
                name=member_name,
                assigned_items=assigned_count,
                completed_items_30d=completed_30d,
                average_age_days=avg_age,
                high_priority_items=high_priority,
                overloaded=overloaded
            )
            team_loads.append(team_load)
        
        # Sort by workload (descending)
        team_loads.sort(key=lambda x: x.assigned_items, reverse=True)
        
        return team_loads
    
    def identify_governance_issues(self, work_items: List[WorkItem]) -> List[GovernanceIssue]:
        """
        Identify governance issues
        Migrated from Get-GovernanceIssues PowerShell function
        
        Args:
            work_items: List of work items
            
        Returns:
            List of governance issues
        """
        issues = []
        now = datetime.now()
        
        # Only check active items for most issues
        active_items = [item for item in work_items if item.is_active()]
        
        for item in active_items:
            # Issue 1: Stale items (>180 days old)
            if item.is_stale(self.config.stale_item_days):
                issues.append(GovernanceIssue(
                    project_name=item.project_name,
                    work_item_id=item.id,
                    issue_type='Stale',
                    severity='High',
                    description=f"Work item has been open for {item.age_days} days",
                    detected_date=now
                ))
            
            # Issue 2: Unassigned items
            if item.is_unassigned():
                # Higher severity for older unassigned items
                severity = 'High' if item.age_days > 30 else 'Medium'
                issues.append(GovernanceIssue(
                    project_name=item.project_name,
                    work_item_id=item.id,
                    issue_type='Unassigned',
                    severity=severity,
                    description='Work item is not assigned to anyone',
                    detected_date=now
                ))
            
            # Issue 3: Priority missing on important item types
            if item.type in ['Bug', 'User Story', 'Feature'] and not item.has_priority():
                issues.append(GovernanceIssue(
                    project_name=item.project_name,
                    work_item_id=item.id,
                    issue_type='PriorityMissing',
                    severity='Low',
                    description=f"{item.type} has no priority set",
                    detected_date=now
                ))
            
            # Issue 4: Old high-priority items still open
            if item.priority is not None and item.priority == 1 and item.age_days > 90:
                issues.append(GovernanceIssue(
                    project_name=item.project_name,
                    work_item_id=item.id,
                    issue_type='StaleHighPriority',
                    severity='Critical',
                    description=f"High priority item open for {item.age_days} days",
                    detected_date=now
                ))
        
        logger.info(f"Identified {len(issues)} governance issues")
        return issues
    
    def _calculate_distribution_by_type(self, work_items: List[WorkItem]) -> Dict[str, int]:
        """Calculate distribution of work items by type"""
        type_counter = Counter(item.type for item in work_items)
        return dict(type_counter)
    
    def _calculate_distribution_by_state(self, work_items: List[WorkItem]) -> Dict[str, int]:
        """Calculate distribution of work items by state"""
        state_counter = Counter(item.state for item in work_items)
        return dict(state_counter)
    
    def get_top_overloaded_members(
        self, 
        team_loads: List[TeamMemberLoad], 
        top_n: int = 5
    ) -> List[TeamMemberLoad]:
        """
        Get top N overloaded team members
        
        Args:
            team_loads: List of team member loads
            top_n: Number of top members to return
            
        Returns:
            List of top overloaded members
        """
        overloaded = [load for load in team_loads if load.overloaded]
        return overloaded[:top_n]
    
    def get_critical_issues(self, issues: List[GovernanceIssue]) -> List[GovernanceIssue]:
        """
        Get critical and high severity issues
        
        Args:
            issues: List of governance issues
            
        Returns:
            List of critical/high severity issues
        """
        return [
            issue for issue in issues 
            if issue.severity in ['Critical', 'High'] and issue.status == 'Open'
        ]
    
    def calculate_health_score(self, metrics: DemandSupplyMetrics) -> Tuple[float, str]:
        """
        Calculate overall project health score (0-100)
        
        Args:
            metrics: Demand/supply metrics
            
        Returns:
            Tuple of (score, rating)
        """
        score = 100.0
        
        # Penalize high demand/supply ratio (max -30 points)
        if metrics.demand_supply_ratio > 2.0:
            score -= 30
        elif metrics.demand_supply_ratio > 1.5:
            score -= 20
        elif metrics.demand_supply_ratio > 1.2:
            score -= 10
        
        # Penalize high percentage of stale items (max -25 points)
        if metrics.backlog_size > 0:
            stale_percentage = (metrics.stale_items / metrics.backlog_size) * 100
            if stale_percentage > 30:
                score -= 25
            elif stale_percentage > 20:
                score -= 15
            elif stale_percentage > 10:
                score -= 10
        
        # Penalize high percentage of unassigned items (max -20 points)
        if metrics.backlog_size > 0:
            unassigned_percentage = (metrics.unassigned_items / metrics.backlog_size) * 100
            if unassigned_percentage > 20:
                score -= 20
            elif unassigned_percentage > 10:
                score -= 10
        
        # Penalize growing backlog (max -15 points)
        if metrics.demand_supply_gap > 100:
            score -= 15
        elif metrics.demand_supply_gap > 50:
            score -= 10
        elif metrics.demand_supply_gap > 0:
            score -= 5
        
        # Penalize high average age (max -10 points)
        if metrics.average_age_days > 120:
            score -= 10
        elif metrics.average_age_days > 90:
            score -= 5
        
        # Determine rating
        if score >= 90:
            rating = "Excellent"
        elif score >= 75:
            rating = "Good"
        elif score >= 60:
            rating = "Fair"
        elif score >= 40:
            rating = "Poor"
        else:
            rating = "Critical"
        
        return max(0, score), rating
