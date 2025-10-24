# src/core/config.py
"""
Configuration management for Azure DevOps Governance Platform
Supports multiple environments (dev, test, prod) and secure credential management
"""

import os
import yaml
import json
from typing import Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass, field
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient


@dataclass
class AzureDevOpsConfig:
    """Azure DevOps connection configuration"""
    organization: str
    base_url: str
    api_version: str = "7.0"
    projects: list = field(default_factory=list)
    batch_size: int = 200
    timeout: int = 30


@dataclass
class DatabaseConfig:
    """Database connection configuration"""
    type: str = "sqlite"  # sqlite, postgresql, sqlserver
    host: Optional[str] = None
    port: Optional[int] = None
    database: str = "governance.db"
    username: Optional[str] = None
    password: Optional[str] = None
    connection_string: Optional[str] = None


@dataclass
class AnalysisConfig:
    """Analysis thresholds and parameters"""
    demand_supply_threshold: float = 2.0
    stale_item_days: int = 180
    high_load_threshold: int = 200
    critical_priority_items: int = 500


@dataclass
class AlertingConfig:
    """Alerting configuration"""
    enabled: bool = False
    email_recipients: list = field(default_factory=list)
    teams_webhook_url: Optional[str] = None
    slack_webhook_url: Optional[str] = None
    alert_on_high_demand_ratio: bool = True
    alert_on_stale_items: bool = True


@dataclass
class ReportingConfig:
    """Report generation configuration"""
    output_directory: str = "./reports"
    generate_html: bool = True
    generate_csv: bool = True
    generate_excel: bool = True
    include_charts: bool = True


@dataclass
class AppConfig:
    """Main application configuration"""
    environment: str = "development"
    azure_devops: AzureDevOpsConfig = None
    database: DatabaseConfig = None
    analysis: AnalysisConfig = None
    alerting: AlertingConfig = None
    reporting: ReportingConfig = None
    use_key_vault: bool = False
    key_vault_url: Optional[str] = None
    log_level: str = "INFO"


class ConfigLoader:
    """Load and manage application configuration"""
    
    def __init__(self, config_path: Optional[str] = None, environment: Optional[str] = None):
        """
        Initialize configuration loader
        
        Args:
            config_path: Path to configuration file (default: config/config.yaml)
            environment: Environment name (default: from ENVIRONMENT env var or 'development')
        """
        self.environment = environment or os.getenv("ENVIRONMENT", "development")
        self.config_path = config_path or self._get_default_config_path()
        self.config: Optional[AppConfig] = None
        self._key_vault_client: Optional[SecretClient] = None
        
    def _get_default_config_path(self) -> str:
        """Get default configuration file path"""
        base_dir = Path(__file__).parent.parent.parent
        return str(base_dir / "config" / f"config.{self.environment}.yaml")
    
    def load(self) -> AppConfig:
        """Load configuration from file"""
        if not os.path.exists(self.config_path):
            # Try generic config file
            generic_path = str(Path(self.config_path).parent / "config.yaml")
            if os.path.exists(generic_path):
                self.config_path = generic_path
            else:
                raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            if self.config_path.endswith('.yaml') or self.config_path.endswith('.yml'):
                config_dict = yaml.safe_load(f)
            elif self.config_path.endswith('.json'):
                config_dict = json.load(f)
            else:
                raise ValueError("Configuration file must be YAML or JSON")
        
        # Parse configuration
        self.config = self._parse_config(config_dict)
        
        # Initialize Key Vault if enabled
        if self.config.use_key_vault and self.config.key_vault_url:
            self._init_key_vault()
        
        return self.config
    
    def _parse_config(self, config_dict: Dict[str, Any]) -> AppConfig:
        """Parse configuration dictionary into dataclass"""
        
        # Azure DevOps config
        azdo_config = AzureDevOpsConfig(
            organization=config_dict['azure_devops']['organization'],
            base_url=config_dict['azure_devops']['base_url'],
            api_version=config_dict['azure_devops'].get('api_version', '7.0'),
            projects=config_dict['azure_devops'].get('projects', []),
            batch_size=config_dict['azure_devops'].get('batch_size', 200),
            timeout=config_dict['azure_devops'].get('timeout', 30)
        )
        
        # Database config
        db_config = DatabaseConfig(
            type=config_dict.get('database', {}).get('type', 'sqlite'),
            host=config_dict.get('database', {}).get('host'),
            port=config_dict.get('database', {}).get('port'),
            database=config_dict.get('database', {}).get('database', 'governance.db'),
            username=config_dict.get('database', {}).get('username'),
            password=config_dict.get('database', {}).get('password'),
            connection_string=config_dict.get('database', {}).get('connection_string')
        )
        
        # Analysis config
        analysis_config = AnalysisConfig(
            demand_supply_threshold=config_dict.get('analysis', {}).get('demand_supply_threshold', 2.0),
            stale_item_days=config_dict.get('analysis', {}).get('stale_item_days', 180),
            high_load_threshold=config_dict.get('analysis', {}).get('high_load_threshold', 200),
            critical_priority_items=config_dict.get('analysis', {}).get('critical_priority_items', 500)
        )
        
        # Alerting config
        alerting_config = AlertingConfig(
            enabled=config_dict.get('alerting', {}).get('enabled', False),
            email_recipients=config_dict.get('alerting', {}).get('email_recipients', []),
            teams_webhook_url=config_dict.get('alerting', {}).get('teams_webhook_url'),
            slack_webhook_url=config_dict.get('alerting', {}).get('slack_webhook_url'),
            alert_on_high_demand_ratio=config_dict.get('alerting', {}).get('alert_on_high_demand_ratio', True),
            alert_on_stale_items=config_dict.get('alerting', {}).get('alert_on_stale_items', True)
        )
        
        # Reporting config
        reporting_config = ReportingConfig(
            output_directory=config_dict.get('reporting', {}).get('output_directory', './reports'),
            generate_html=config_dict.get('reporting', {}).get('generate_html', True),
            generate_csv=config_dict.get('reporting', {}).get('generate_csv', True),
            generate_excel=config_dict.get('reporting', {}).get('generate_excel', True),
            include_charts=config_dict.get('reporting', {}).get('include_charts', True)
        )
        
        return AppConfig(
            environment=self.environment,
            azure_devops=azdo_config,
            database=db_config,
            analysis=analysis_config,
            alerting=alerting_config,
            reporting=reporting_config,
            use_key_vault=config_dict.get('use_key_vault', False),
            key_vault_url=config_dict.get('key_vault_url'),
            log_level=config_dict.get('log_level', 'INFO')
        )
    
    def _init_key_vault(self):
        """Initialize Azure Key Vault client"""
        try:
            credential = DefaultAzureCredential()
            self._key_vault_client = SecretClient(
                vault_url=self.config.key_vault_url,
                credential=credential
            )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Key Vault: {e}")
    
    def get_secret(self, secret_name: str) -> str:
        """
        Retrieve secret from Key Vault
        
        Args:
            secret_name: Name of the secret
            
        Returns:
            Secret value
        """
        if not self._key_vault_client:
            raise RuntimeError("Key Vault is not initialized")
        
        try:
            secret = self._key_vault_client.get_secret(secret_name)
            return secret.value
        except Exception as e:
            raise RuntimeError(f"Failed to retrieve secret '{secret_name}': {e}")
    
    def get_azdo_pat(self) -> str:
        """
        Get Azure DevOps PAT token from Key Vault or environment variable
        
        Returns:
            PAT token
        """
        if self.config.use_key_vault:
            return self.get_secret("AzureDevOpsPAT")
        else:
            pat = os.getenv("AZDO_PAT")
            if not pat:
                raise ValueError(
                    "Azure DevOps PAT token not found. "
                    "Set AZDO_PAT environment variable or enable Key Vault."
                )
            return pat
    
    def get_database_password(self) -> Optional[str]:
        """Get database password from Key Vault or config"""
        if self.config.database.type == 'sqlite':
            return None
        
        if self.config.use_key_vault:
            return self.get_secret("DatabasePassword")
        else:
            return self.config.database.password or os.getenv("DB_PASSWORD")


# Singleton instance
_config_loader: Optional[ConfigLoader] = None


def get_config(config_path: Optional[str] = None, 
               environment: Optional[str] = None,
               force_reload: bool = False) -> AppConfig:
    """
    Get application configuration (singleton pattern)
    
    Args:
        config_path: Path to configuration file
        environment: Environment name
        force_reload: Force reload configuration
        
    Returns:
        Application configuration
    """
    global _config_loader
    
    if _config_loader is None or force_reload:
        _config_loader = ConfigLoader(config_path, environment)
        _config_loader.load()
    
    return _config_loader.config


def get_config_loader() -> ConfigLoader:
    """Get configuration loader instance"""
    global _config_loader
    if _config_loader is None:
        raise RuntimeError("Configuration not loaded. Call get_config() first.")
    return _config_loader
