# src/core/database.py
"""
Database layer for Azure DevOps Governance Platform
Supports SQLite, PostgreSQL, and SQL Server
"""

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Text, Boolean, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
import logging

from ..models.models import WorkItem, DemandSupplyMetrics, GovernanceIssue, TeamMemberLoad

logger = logging.getLogger("governance.database")

Base = declarative_base()


# Database models
class WorkItemDB(Base):
    """Work item database model"""
    __tablename__ = 'work_items'
    
    id = Column(Integer, primary_key=True)
    work_item_id = Column(Integer, nullable=False)
    project_name = Column(String(255), nullable=False, primary_key=True)
    snapshot_date = Column(DateTime, nullable=False, primary_key=True, default=datetime.now)
    title = Column(Text)
    type = Column(String(50))
    state = Column(String(50))
    assigned_to = Column(String(255))
    created_date = Column(DateTime)
    changed_date = Column(DateTime)
    tags = Column(Text)
    priority = Column(Integer)
    iteration_path = Column(String(500))
    area_path = Column(String(500))
    reason = Column(String(255))
    age_days = Column(Integer)
    
    __table_args__ = (
        Index('ix_workitems_project_date', 'project_name', 'snapshot_date'),
        Index('ix_workitems_state', 'state'),
        Index('ix_workitems_assigned', 'assigned_to'),
    )


class MetricsDB(Base):
    """Daily metrics database model"""
    __tablename__ = 'daily_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(255), nullable=False)
    metric_date = Column(DateTime, nullable=False)
    
    total_work_items = Column(Integer)
    new_items_30d = Column(Integer)
    new_items_60d = Column(Integer)
    new_items_90d = Column(Integer)
    new_items_180d = Column(Integer)
    completed_items_30d = Column(Integer)
    completed_items_60d = Column(Integer)
    completed_items_90d = Column(Integer)
    
    demand_supply_ratio = Column(Float)
    demand_supply_gap = Column(Integer)
    weekly_demand_rate = Column(Float)
    weekly_completion_rate = Column(Float)
    
    backlog_size = Column(Integer)
    average_age_days = Column(Float)
    
    team_size = Column(Integer)
    unassigned_items = Column(Integer)
    stale_items = Column(Integer)
    high_priority_items = Column(Integer)
    
    projected_backlog_3m = Column(Integer)
    projected_backlog_6m = Column(Integer)
    
    calculated_at = Column(DateTime, default=datetime.now)
    
    __table_args__ = (
        Index('ix_metrics_project_date', 'project_name', 'metric_date'),
    )


class GovernanceIssueDB(Base):
    """Governance issue database model"""
    __tablename__ = 'governance_issues'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    project_name = Column(String(255), nullable=False)
    work_item_id = Column(Integer, nullable=False)
    issue_type = Column(String(50), nullable=False)
    severity = Column(String(20), nullable=False)
    description = Column(Text)
    detected_date = Column(DateTime, default=datetime.now)
    resolved_date = Column(DateTime, nullable=True)
    status = Column(String(20), default='Open')
    
    __table_args__ = (
        Index('ix_issues_status', 'status', 'detected_date'),
        Index('ix_issues_workitem', 'work_item_id', 'project_name'),
    )


class AuditLogDB(Base):
    """Audit log database model"""
    __tablename__ = 'audit_log'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now)
    action = Column(String(100), nullable=False)
    user = Column(String(255))
    details = Column(Text)
    success = Column(Boolean, default=True)
    
    __table_args__ = (
        Index('ix_audit_timestamp', 'timestamp'),
    )


class DatabaseClient:
    """Database client for managing data persistence"""
    
    def __init__(self, connection_string: Optional[str] = None, db_type: str = 'sqlite'):
        """
        Initialize database client
        
        Args:
            connection_string: Database connection string
            db_type: Database type (sqlite, postgresql, sqlserver)
        """
        self.db_type = db_type
        
        if connection_string:
            self.connection_string = connection_string
        elif db_type == 'sqlite':
            self.connection_string = 'sqlite:///./data/governance.db'
        else:
            raise ValueError("Connection string required for non-SQLite databases")
        
        # Create engine
        if db_type == 'sqlite':
            self.engine = create_engine(
                self.connection_string,
                connect_args={'check_same_thread': False},
                poolclass=StaticPool
            )
        else:
            self.engine = create_engine(
                self.connection_string,
                pool_pre_ping=True,
                pool_size=10,
                max_overflow=20
            )
        
        # Create session factory
        self.SessionLocal = sessionmaker(bind=self.engine)
        
        # Create tables
        self.create_tables()
        
        logger.info(f"Database initialized: {db_type}")
    
    def create_tables(self):
        """Create database tables"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created/verified")
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    # Work Items operations
    def save_work_items(self, work_items: List[WorkItem], snapshot_date: Optional[datetime] = None):
        """Save work items to database"""
        if not snapshot_date:
            snapshot_date = datetime.now()
        
        with self.get_session() as session:
            for item in work_items:
                db_item = WorkItemDB(
                    work_item_id=item.id,
                    project_name=item.project_name,
                    snapshot_date=snapshot_date,
                    title=item.title,
                    type=item.type,
                    state=item.state,
                    assigned_to=item.assigned_to,
                    created_date=item.created_date,
                    changed_date=item.changed_date,
                    tags=item.tags,
                    priority=item.priority,
                    iteration_path=item.iteration_path,
                    area_path=item.area_path,
                    reason=item.reason,
                    age_days=item.age_days
                )
                session.merge(db_item)
            
            logger.info(f"Saved {len(work_items)} work items to database")
    
    def get_work_items(self, project_name: str, snapshot_date: Optional[datetime] = None) -> List[WorkItem]:
        """Get work items from database"""
        with self.get_session() as session:
            query = session.query(WorkItemDB).filter(WorkItemDB.project_name == project_name)
            
            if snapshot_date:
                query = query.filter(WorkItemDB.snapshot_date == snapshot_date)
            else:
                # Get latest snapshot
                latest = session.query(WorkItemDB.snapshot_date).filter(
                    WorkItemDB.project_name == project_name
                ).order_by(WorkItemDB.snapshot_date.desc()).first()
                
                if latest:
                    query = query.filter(WorkItemDB.snapshot_date == latest[0])
            
            db_items = query.all()
            
            work_items = []
            for db_item in db_items:
                work_items.append(WorkItem(
                    id=db_item.work_item_id,
                    project_name=db_item.project_name,
                    title=db_item.title,
                    type=db_item.type,
                    state=db_item.state,
                    assigned_to=db_item.assigned_to,
                    created_date=db_item.created_date,
                    changed_date=db_item.changed_date,
                    tags=db_item.tags,
                    priority=db_item.priority,
                    iteration_path=db_item.iteration_path,
                    area_path=db_item.area_path,
                    reason=db_item.reason,
                    age_days=db_item.age_days,
                    snapshot_date=db_item.snapshot_date
                ))
            
            return work_items
    
    # Metrics operations
    def save_metrics(self, metrics: DemandSupplyMetrics):
        """Save metrics to database"""
        with self.get_session() as session:
            db_metrics = MetricsDB(
                project_name=metrics.project_name,
                metric_date=metrics.metric_date,
                total_work_items=metrics.total_work_items,
                new_items_30d=metrics.new_items_30d,
                new_items_60d=metrics.new_items_60d,
                new_items_90d=metrics.new_items_90d,
                new_items_180d=metrics.new_items_180d,
                completed_items_30d=metrics.completed_items_30d,
                completed_items_60d=metrics.completed_items_60d,
                completed_items_90d=metrics.completed_items_90d,
                demand_supply_ratio=metrics.demand_supply_ratio,
                demand_supply_gap=metrics.demand_supply_gap,
                weekly_demand_rate=metrics.weekly_demand_rate,
                weekly_completion_rate=metrics.weekly_completion_rate,
                backlog_size=metrics.backlog_size,
                average_age_days=metrics.average_age_days,
                team_size=metrics.team_size,
                unassigned_items=metrics.unassigned_items,
                stale_items=metrics.stale_items,
                high_priority_items=metrics.high_priority_items,
                projected_backlog_3m=metrics.projected_backlog_3m,
                projected_backlog_6m=metrics.projected_backlog_6m,
                calculated_at=metrics.calculated_at
            )
            session.add(db_metrics)
            
            logger.info(f"Saved metrics for project: {metrics.project_name}")
    
    def get_latest_metrics(self, project_name: str) -> Optional[DemandSupplyMetrics]:
        """Get latest metrics for a project"""
        with self.get_session() as session:
            db_metrics = session.query(MetricsDB).filter(
                MetricsDB.project_name == project_name
            ).order_by(MetricsDB.metric_date.desc()).first()
            
            if not db_metrics:
                return None
            
            return DemandSupplyMetrics(
                project_name=db_metrics.project_name,
                metric_date=db_metrics.metric_date,
                total_work_items=db_metrics.total_work_items,
                new_items_30d=db_metrics.new_items_30d,
                new_items_60d=db_metrics.new_items_60d,
                new_items_90d=db_metrics.new_items_90d,
                new_items_180d=db_metrics.new_items_180d,
                completed_items_30d=db_metrics.completed_items_30d,
                completed_items_60d=db_metrics.completed_items_60d,
                completed_items_90d=db_metrics.completed_items_90d,
                demand_supply_ratio=db_metrics.demand_supply_ratio,
                demand_supply_gap=db_metrics.demand_supply_gap,
                weekly_demand_rate=db_metrics.weekly_demand_rate,
                weekly_completion_rate=db_metrics.weekly_completion_rate,
                backlog_size=db_metrics.backlog_size,
                average_age_days=db_metrics.average_age_days,
                team_size=db_metrics.team_size,
                unassigned_items=db_metrics.unassigned_items,
                stale_items=db_metrics.stale_items,
                high_priority_items=db_metrics.high_priority_items,
                projected_backlog_3m=db_metrics.projected_backlog_3m,
                projected_backlog_6m=db_metrics.projected_backlog_6m,
                calculated_at=db_metrics.calculated_at
            )
    
    # Governance issues operations
    def save_governance_issues(self, issues: List[GovernanceIssue]):
        """Save governance issues to database"""
        with self.get_session() as session:
            for issue in issues:
                db_issue = GovernanceIssueDB(
                    project_name=issue.project_name,
                    work_item_id=issue.work_item_id,
                    issue_type=issue.issue_type,
                    severity=issue.severity,
                    description=issue.description,
                    detected_date=issue.detected_date,
                    resolved_date=issue.resolved_date,
                    status=issue.status
                )
                session.add(db_issue)
            
            logger.info(f"Saved {len(issues)} governance issues to database")
    
    def get_open_issues(self, project_name: Optional[str] = None) -> List[GovernanceIssue]:
        """Get open governance issues"""
        with self.get_session() as session:
            query = session.query(GovernanceIssueDB).filter(GovernanceIssueDB.status == 'Open')
            
            if project_name:
                query = query.filter(GovernanceIssueDB.project_name == project_name)
            
            db_issues = query.all()
            
            issues = []
            for db_issue in db_issues:
                issues.append(GovernanceIssue(
                    project_name=db_issue.project_name,
                    work_item_id=db_issue.work_item_id,
                    issue_type=db_issue.issue_type,
                    severity=db_issue.severity,
                    description=db_issue.description,
                    detected_date=db_issue.detected_date,
                    resolved_date=db_issue.resolved_date,
                    status=db_issue.status
                ))
            
            return issues
    
    # Audit log operations
    def log_action(self, action: str, user: Optional[str] = None, 
                   details: Optional[str] = None, success: bool = True):
        """Log action to audit log"""
        with self.get_session() as session:
            log_entry = AuditLogDB(
                action=action,
                user=user,
                details=details,
                success=success
            )
            session.add(log_entry)
