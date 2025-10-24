# src/clients/azdo_client.py
"""
Azure DevOps REST API client
Handles authentication, API calls, and data transformation
"""

import base64
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime
import time
import logging
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..models.models import WorkItem
from ..core.config import AzureDevOpsConfig

logger = logging.getLogger("governance.azdo_client")


class AzureDevOpsClient:
    """Client for Azure DevOps REST API"""
    
    def __init__(self, config: AzureDevOpsConfig, pat_token: str):
        """
        Initialize Azure DevOps client
        
        Args:
            config: Azure DevOps configuration
            pat_token: Personal Access Token for authentication
        """
        self.config = config
        self.pat_token = pat_token
        self.base_url = config.base_url
        self.api_version = config.api_version
        
        # Create authentication header
        self.auth_header = self._create_auth_header(pat_token)
        
        # Create session with retry strategy
        self.session = self._create_session()
        
        logger.info(f"Azure DevOps client initialized for organization: {config.organization}")
    
    def _create_auth_header(self, pat_token: str) -> Dict[str, str]:
        """Create Basic Authentication header from PAT token"""
        # PAT tokens use empty username with token as password
        credentials = f":{pat_token}"
        encoded = base64.b64encode(credentials.encode('utf-8')).decode('utf-8')
        
        return {
            'Authorization': f'Basic {encoded}',
            'Content-Type': 'application/json'
        }
    
    def _create_session(self) -> requests.Session:
        """Create requests session with retry strategy"""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        
        return session
    
    def test_connection(self) -> bool:
        """Test connection to Azure DevOps"""
        try:
            url = f"{self.base_url}/_apis/projects?api-version={self.api_version}"
            response = self.session.get(url, headers=self.auth_header, timeout=self.config.timeout)
            response.raise_for_status()
            logger.info("Azure DevOps connection test successful")
            return True
        except Exception as e:
            logger.error(f"Azure DevOps connection test failed: {e}")
            return False
    
    def get_projects(self) -> List[Dict[str, Any]]:
        """
        Get list of projects
        
        Returns:
            List of project dictionaries
        """
        try:
            url = f"{self.base_url}/_apis/projects?api-version={self.api_version}"
            response = self.session.get(url, headers=self.auth_header, timeout=self.config.timeout)
            response.raise_for_status()
            
            data = response.json()
            projects = data.get('value', [])
            
            logger.info(f"Retrieved {len(projects)} projects")
            return projects
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get projects: {e}")
            raise RuntimeError(f"Failed to get projects from Azure DevOps: {e}")
    
    def get_work_items_for_project(self, project_name: str) -> List[WorkItem]:
        """
        Get all work items for a project
        
        Args:
            project_name: Name of the project
            
        Returns:
            List of WorkItem objects
        """
        try:
            # Step 1: Query for work item IDs using WIQL
            wiql_query = self._build_wiql_query(project_name)
            work_item_ids = self._execute_wiql_query(project_name, wiql_query)
            
            if not work_item_ids:
                logger.warning(f"No work items found for project: {project_name}")
                return []
            
            logger.info(f"Found {len(work_item_ids)} work items for project: {project_name}")
            
            # Step 2: Get detailed work item information in batches
            work_items = self._get_work_items_details(work_item_ids)
            
            logger.info(f"Retrieved {len(work_items)} work items with details")
            return work_items
            
        except Exception as e:
            logger.error(f"Failed to get work items for project {project_name}: {e}")
            raise RuntimeError(f"Failed to get work items: {e}")
    
    def _build_wiql_query(self, project_name: str) -> str:
        """Build WIQL query for fetching work items"""
        query = f"""
        SELECT [System.Id], [System.Title], [System.WorkItemType], [System.State], 
               [System.AssignedTo], [System.CreatedDate], [System.ChangedDate], 
               [System.Tags], [Microsoft.VSTS.Common.Priority], [System.IterationPath], 
               [System.AreaPath], [System.Reason]
        FROM WorkItems
        WHERE [System.TeamProject] = '{project_name}'
        ORDER BY [System.CreatedDate] DESC
        """
        return query
    
    def _execute_wiql_query(self, project_name: str, wiql_query: str) -> List[int]:
        """
        Execute WIQL query to get work item IDs
        
        Args:
            project_name: Name of the project
            wiql_query: WIQL query string
            
        Returns:
            List of work item IDs
        """
        try:
            url = f"{self.base_url}/{project_name}/_apis/wit/wiql?api-version={self.api_version}"
            payload = {"query": wiql_query}
            
            response = self.session.post(
                url, 
                headers=self.auth_header, 
                json=payload,
                timeout=self.config.timeout
            )
            response.raise_for_status()
            
            data = response.json()
            work_items = data.get('workItems', [])
            
            return [item['id'] for item in work_items]
            
        except requests.exceptions.RequestException as e:
            logger.error(f"WIQL query failed: {e}")
            raise RuntimeError(f"Failed to execute WIQL query: {e}")
    
    def _get_work_items_details(self, work_item_ids: List[int]) -> List[WorkItem]:
        """
        Get detailed information for work items in batches
        
        Args:
            work_item_ids: List of work item IDs
            
        Returns:
            List of WorkItem objects
        """
        work_items = []
        batch_size = self.config.batch_size
        
        # Process in batches
        for i in range(0, len(work_item_ids), batch_size):
            batch_ids = work_item_ids[i:i + batch_size]
            batch_items = self._fetch_work_items_batch(batch_ids)
            work_items.extend(batch_items)
            
            # Rate limiting - small delay between batches
            if i + batch_size < len(work_item_ids):
                time.sleep(0.5)
        
        return work_items
    
    def _fetch_work_items_batch(self, work_item_ids: List[int]) -> List[WorkItem]:
        """
        Fetch a batch of work items
        
        Args:
            work_item_ids: List of work item IDs to fetch
            
        Returns:
            List of WorkItem objects
        """
        try:
            ids_param = ','.join(map(str, work_item_ids))
            url = f"{self.base_url}/_apis/wit/workitems?ids={ids_param}&$expand=All&api-version={self.api_version}"
            
            response = self.session.get(url, headers=self.auth_header, timeout=self.config.timeout)
            response.raise_for_status()
            
            data = response.json()
            items_data = data.get('value', [])
            
            work_items = []
            for item_data in items_data:
                work_item = self._parse_work_item(item_data)
                if work_item:
                    work_items.append(work_item)
            
            return work_items
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch work items batch: {e}")
            return []
    
    def _parse_work_item(self, item_data: Dict[str, Any]) -> Optional[WorkItem]:
        """
        Parse work item data from API response
        
        Args:
            item_data: Work item data from API
            
        Returns:
            WorkItem object or None if parsing fails
        """
        try:
            fields = item_data.get('fields', {})
            
            # Extract assigned to (handle different formats)
            assigned_to = None
            if 'System.AssignedTo' in fields:
                assigned_to_data = fields['System.AssignedTo']
                if isinstance(assigned_to_data, dict):
                    assigned_to = assigned_to_data.get('displayName', 'Unassigned')
                else:
                    assigned_to = str(assigned_to_data)
            
            # Parse dates
            created_date = self._parse_date(fields.get('System.CreatedDate'))
            changed_date = self._parse_date(fields.get('System.ChangedDate'))
            
            # Calculate age
            age_days = 0
            if created_date:
                age_days = (datetime.now() - created_date).days
            
            # Get project name from area path or other field
            area_path = fields.get('System.AreaPath', '')
            project_name = area_path.split('\\')[0] if area_path else fields.get('System.TeamProject', 'Unknown')
            
            work_item = WorkItem(
                id=item_data['id'],
                project_name=project_name,
                title=fields.get('System.Title', ''),
                type=fields.get('System.WorkItemType', 'Unknown'),
                state=fields.get('System.State', 'Unknown'),
                assigned_to=assigned_to,
                created_date=created_date,
                changed_date=changed_date,
                tags=fields.get('System.Tags'),
                priority=fields.get('Microsoft.VSTS.Common.Priority'),
                iteration_path=fields.get('System.IterationPath'),
                area_path=area_path,
                reason=fields.get('System.Reason'),
                age_days=age_days
            )
            
            return work_item
            
        except Exception as e:
            logger.warning(f"Failed to parse work item {item_data.get('id')}: {e}")
            return None
    
    def _parse_date(self, date_string: Optional[str]) -> Optional[datetime]:
        """Parse date string to datetime object"""
        if not date_string:
            return None
        
        try:
            # Azure DevOps returns ISO 8601 format
            # Handle both with and without timezone info
            if 'T' in date_string:
                # Remove timezone info if present
                date_string = date_string.split('.')[0]  # Remove milliseconds
                date_string = date_string.split('+')[0]  # Remove timezone
                date_string = date_string.split('Z')[0]  # Remove Z
                return datetime.fromisoformat(date_string)
            else:
                return datetime.strptime(date_string, '%Y-%m-%d')
        except Exception as e:
            logger.warning(f"Failed to parse date '{date_string}': {e}")
            return None
    
    def get_work_item_by_id(self, work_item_id: int) -> Optional[WorkItem]:
        """
        Get a single work item by ID
        
        Args:
            work_item_id: Work item ID
            
        Returns:
            WorkItem object or None
        """
        try:
            url = f"{self.base_url}/_apis/wit/workitems/{work_item_id}?$expand=All&api-version={self.api_version}"
            response = self.session.get(url, headers=self.auth_header, timeout=self.config.timeout)
            response.raise_for_status()
            
            item_data = response.json()
            return self._parse_work_item(item_data)
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get work item {work_item_id}: {e}")
            return None
    
    def close(self):
        """Close the session"""
        if self.session:
            self.session.close()
            logger.info("Azure DevOps client session closed")
