# src/models/models.py
"""
Data models for Azure DevOps Governance Platform
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class WorkItemType(Enum):
    """Work item types"""
    EPIC = "Epic"
    FEATURE = "Feature"
    USER_STORY = "User Story"
    TASK = "Task"
    BUG = "Bug"
    ISSUE = "Issue"
    TEST_CASE = "Test Case"
    OTHER = "Other"


class WorkItemState(Enum):
    """Work item states"""
    NEW = "New"
    ACTIVE = "Active"
    RESOLVED = "Resolved"
    CLOSED = "Closed"
    DONE = "Done"
    COMPLETED = "Completed"
    REMOVED = "Removed"


class IssueSeverity(Enum):
    """Governance issue severity levels"""
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class IssueType(Enum):
    """Types of governance issues"""
    STALE = "Stale"
    UNASSIGNED = "Unassigned"
    PRIORITY_MISSING = "PriorityMissing"
    NO_DESCRIPTION = "NoDescription"
    OVERLOADED = "Overloaded"
    BLOCKED_LONG = "BlockedTooLong"


@dataclass
class WorkItem:
    """Work item model"""
    id: int
    project_name: str
    title: str
    type: str
    state: str
    created_date: datetime
    changed_date: datetime
    assigned_to: Optional[str] = None
    tags: Optional[str] = None
    priority: Optional[int] = None
    iteration_path: Optional[str] = None
    area_path: Optional[str] = None
    reason: Optional[str] = None
    description: Optional[str] = None
    age_days: int = 0
    snapshot_date: Optional[datetime] = None
    
    def __post_init__(self):
        """Calculate age if not provided"""
        if self.age_days == 0:
            self.age_days = (datetime.now() - self.created_date).days
        if self.snapshot_date is None:
            self.snapshot_date = datetime.now()
    
    def is_active(self) -> bool:
        """Check if work item is active (not closed)"""
        closed_states = ['Closed', 'Done', 'Resolved', 'Completed', 'Removed']
        return self.state not in closed_states
    
    def is_stale(self, threshold_days: int = 180) -> bool:
        """Check if work item is stale"""
        return self.age_days > threshold_days
    
    def is_unassigned(self) -> bool:
        """Check if work item is unassigned"""
        return self.assigned_to is None or self.assigned_to == "Unassigned" or self.assigned_to == ""
    
    def has_priority(self) -> bool:
        """Check if work item has priority set"""
        return self.priority is not None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'project_name': self.project_name,
            'title': self.title,
            'type': self.type,
            'state': self.state,
            'assigned_to': self.assigned_to,
            'created_date': self.created_date.isoformat() if self.created_date else None,
            'changed_date': self.changed_date.isoformat() if self.changed_date else None,
            'tags': self.tags,
            'priority': self.priority,
            'iteration_path': self.iteration_path,
            'area_path': self.area_path,
            'reason': self.reason,
            'age_days': self.age_days,
            'snapshot_date': self.snapshot_date.isoformat() if self.snapshot_date else None
        }


@dataclass
class DemandSupplyMetrics:
    """Demand/Supply analysis metrics"""
    project_name: str
    metric_date: datetime
    
    # Demand metrics
    total_work_items: int = 0
    new_items_30d: int = 0
    new_items_60d: int = 0
    new_items_90d: int = 0
    new_items_180d: int = 0
    
    # Supply metrics
    completed_items_30d: int = 0
    completed_items_60d: int = 0
    completed_items_90d: int = 0
    
    # Calculated metrics
    demand_supply_ratio: float = 0.0
    demand_supply_gap: int = 0
    weekly_demand_rate: float = 0.0
    weekly_completion_rate: float = 0.0
    
    # Backlog metrics
    backlog_size: int = 0
    average_age_days: float = 0.0
    
    # Team metrics
    team_size: int = 0
    unassigned_items: int = 0
    stale_items: int = 0
    high_priority_items: int = 0
    
    # Projections
    projected_backlog_3m: int = 0
    projected_backlog_6m: int = 0
    
    calculated_at: datetime = field(default_factory=datetime.now)
    
    def calculate_projections(self):
        """Calculate backlog projections"""
        monthly_growth = self.demand_supply_gap
        self.projected_backlog_3m = self.backlog_size + (monthly_growth * 3)
        self.projected_backlog_6m = self.backlog_size + (monthly_growth * 6)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'project_name': self.project_name,
            'metric_date': self.metric_date.isoformat(),
            'total_work_items': self.total_work_items,
            'new_items_30d': self.new_items_30d,
            'new_items_60d': self.new_items_60d,
            'new_items_90d': self.new_items_90d,
            'new_items_180d': self.new_items_180d,
            'completed_items_30d': self.completed_items_30d,
            'completed_items_60d': self.completed_items_60d,
            'completed_items_90d': self.completed_items_90d,
            'demand_supply_ratio': self.demand_supply_ratio,
            'demand_supply_gap': self.demand_supply_gap,
            'weekly_demand_rate': self.weekly_demand_rate,
            'weekly_completion_rate': self.weekly_completion_rate,
            'backlog_size': self.backlog_size,
            'average_age_days': self.average_age_days,
            'team_size': self.team_size,
            'unassigned_items': self.unassigned_items,
            'stale_items': self.stale_items,
            'high_priority_items': self.high_priority_items,
            'projected_backlog_3m': self.projected_backlog_3m,
            'projected_backlog_6m': self.projected_backlog_6m,
            'calculated_at': self.calculated_at.isoformat()
        }


@dataclass
class TeamMemberLoad:
    """Team member workload information"""
    name: str
    assigned_items: int
    completed_items_30d: int = 0
    average_age_days: float = 0.0
    high_priority_items: int = 0
    overloaded: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'assigned_items': self.assigned_items,
            'completed_items_30d': self.completed_items_30d,
            'average_age_days': self.average_age_days,
            'high_priority_items': self.high_priority_items,
            'overloaded': self.overloaded
        }


@dataclass
class GovernanceIssue:
    """Governance issue model"""
    project_name: str
    work_item_id: int
    issue_type: str
    severity: str
    description: str
    detected_date: datetime = field(default_factory=datetime.now)
    resolved_date: Optional[datetime] = None
    status: str = "Open"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'project_name': self.project_name,
            'work_item_id': self.work_item_id,
            'issue_type': self.issue_type,
            'severity': self.severity,
            'description': self.description,
            'detected_date': self.detected_date.isoformat(),
            'resolved_date': self.resolved_date.isoformat() if self.resolved_date else None,
            'status': self.status
        }


@dataclass
class ProjectSummary:
    """Project summary for reporting"""
    project_name: str
    metrics: DemandSupplyMetrics
    team_loads: List[TeamMemberLoad]
    governance_issues: List[GovernanceIssue]
    work_items_by_type: Dict[str, int] = field(default_factory=dict)
    work_items_by_state: Dict[str, int] = field(default_factory=dict)
    
    def get_critical_issues(self) -> List[GovernanceIssue]:
        """Get critical and high severity issues"""
        return [
            issue for issue in self.governance_issues
            if issue.severity in ['Critical', 'High'] and issue.status == 'Open'
        ]
    
    def get_overloaded_members(self) -> List[TeamMemberLoad]:
        """Get overloaded team members"""
        return [load for load in self.team_loads if load.overloaded]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'project_name': self.project_name,
            'metrics': self.metrics.to_dict(),
            'team_loads': [load.to_dict() for load in self.team_loads],
            'governance_issues': [issue.to_dict() for issue in self.governance_issues],
            'work_items_by_type': self.work_items_by_type,
            'work_items_by_state': self.work_items_by_state
        }
