"""Configuration Manager for DNS-Qualys Comparison Application

This module handles reading, validating, and providing access to configuration
parameters from .ini files.
"""

import configparser
import os
import re
from dataclasses import dataclass


class ConfigurationError(Exception):
    """Raised when configuration is missing or invalid"""


@dataclass
class SQLConfig:
    """SQL database connection configuration"""
    server: str
    database: str
    table: str
    username: str = ""
    password: str = ""
    timeout: int = 30
    port: int = 1433


@dataclass
class DNSConfig:
    """DNS server configuration"""
    server: str
    zone_discovery_server: str = "10.9.1.81"
    zone: str = "tgna.tegna.com"
    timeout: int = 5
    retries: int = 3


@dataclass
class OutputConfig:
    """Output and logging configuration"""
    output_directory: str = "./reports"
    include_summary: bool = True
    log_level: str = "INFO"


class ConfigurationManager:
    """Manages application configuration from .ini files"""
    
    def __init__(self, config_path: str = "config.ini"):
        """Initialize configuration manager
        
        Args:
            config_path: Path to the .ini configuration file
        """
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        self._loaded = False
    @staticmethod
    def _validate_ip_address(ip_string: str) -> bool:
        """Validate IPv4 address format

        Args:
            ip_string: IP address string to validate

        Returns:
            True if valid IPv4 address, False otherwise
        """
        if not ip_string:
            return False

        # IPv4 pattern: four octets (0-255) separated by dots
        ipv4_pattern = r'^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$'
        match = re.match(ipv4_pattern, ip_string)

        if not match:
            return False

        # Validate each octet is 0-255
        for octet in match.groups():
            if int(octet) > 255:
                return False

        return True

    @staticmethod
    def _validate_not_empty(value: str, param_name: str) -> None:
        """Validate that a parameter is not empty

        Args:
            value: Parameter value to validate
            param_name: Name of the parameter for error messages

        Raises:
            ConfigurationError: If value is None or empty string
        """
        if not value or not value.strip():
            raise ConfigurationError(f"Parameter '{param_name}' cannot be empty")
    
    def load_config(self) -> bool:
        """Load configuration from .ini file
        
        Returns:
            True if configuration loaded successfully
            
        Raises:
            ConfigurationError: If configuration file cannot be loaded
        """
        if not os.path.exists(self.config_path):
            self.create_default_config()
            raise ConfigurationError(
                f"Configuration file not found. Created default config at {self.config_path}. "
                "Please update with your settings and run again."
            )
        
        try:
            self.config.read(self.config_path)
            self._loaded = True
            return True
        except Exception as e:
            raise ConfigurationError(f"Failed to read configuration file: {e}") from e
    
    def get_sql_config(self) -> SQLConfig:
        """Get SQL database configuration
        
        Returns:
            SQLConfig object with database connection parameters
            
        Raises:
            ConfigurationError: If required parameters are missing or invalid
        """
        if not self._loaded:
            raise ConfigurationError("Configuration not loaded. Call load_config() first.")
        
        if 'SQL' not in self.config:
            raise ConfigurationError("Missing [SQL] section in configuration file")
        
        sql_section = self.config['SQL']
        
        # Validate required parameters exist (username and password are optional)
        required = ['server', 'database', 'table']
        missing = [param for param in required if not sql_section.get(param)]
        if missing:
            raise ConfigurationError(f"Missing required SQL parameters: {', '.join(missing)}")
        
        # Validate that server, database, and table are not empty
        self._validate_not_empty(sql_section['server'], 'SQL server')
        self._validate_not_empty(sql_section['database'], 'SQL database')
        self._validate_not_empty(sql_section['table'], 'SQL table')
        
        # Get username and password (default to empty strings for Windows auth)
        username = sql_section.get('username', '').strip()
        password = sql_section.get('password', '').strip()
        
        return SQLConfig(
            server=sql_section['server'],
            database=sql_section['database'],
            table=sql_section['table'],
            username=username,
            password=password,
            timeout=sql_section.getint('timeout', 30),
            port=sql_section.getint('port', 1433)
        )
    
    def get_dns_config(self) -> DNSConfig:
        """Get DNS server configuration
        
        Returns:
            DNSConfig object with DNS server parameters
            
        Raises:
            ConfigurationError: If required parameters are missing or invalid
        """
        if not self._loaded:
            raise ConfigurationError("Configuration not loaded. Call load_config() first.")
        
        if 'DNS' not in self.config:
            raise ConfigurationError("Missing [DNS] section in configuration file")
        
        dns_section = self.config['DNS']
        
        # Validate required parameters
        if not dns_section.get('server'):
            raise ConfigurationError("Missing required DNS parameter: server")
        
        # Validate DNS server IP address format
        dns_server = dns_section['server']
        if not self._validate_ip_address(dns_server):
            raise ConfigurationError(f"Invalid DNS server IP address format: {dns_server}")
        
        # Get zone discovery server (optional, defaults to 10.9.1.81)
        zone_discovery_server = dns_section.get('zone_discovery_server', '10.9.1.81')
        
        # Get zone (optional, defaults to tgna.tegna.com)
        zone = dns_section.get('zone', 'tgna.tegna.com')
        
        return DNSConfig(
            server=dns_server,
            zone_discovery_server=zone_discovery_server,
            zone=zone,
            timeout=dns_section.getint('timeout', 5),
            retries=dns_section.getint('retries', 3)
        )
    
    def get_output_config(self) -> OutputConfig:
        """Get output and logging configuration
        
        Returns:
            OutputConfig object with output parameters
        """
        if not self._loaded:
            raise ConfigurationError("Configuration not loaded. Call load_config() first.")
        
        # Output section is optional, use defaults if not present
        if 'Output' not in self.config:
            return OutputConfig()
        
        output_section = self.config['Output']
        
        return OutputConfig(
            output_directory=output_section.get('output_directory', './reports'),
            include_summary=output_section.getboolean('include_summary', True),
            log_level=output_section.get('log_level', 'INFO')
        )
    
    def create_default_config(self) -> None:
        """Create a default .ini configuration file with all options
        
        Creates a configuration file with default values for required options
        and commented non-default options for reference.
        """
        config_content = """[SQL]
# SQL Server connection parameters
server = awe-sql02-pd
database = hqdsQualysApp
table = AssetHost_HOST
# Leave username and password empty to use Windows authentication
username = 
password = 
# Optional parameters (uncomment to use)
# timeout = 30
# port = 1433

[DNS]
# DNS server configuration
server = 192.168.168.55
# Zone discovery server (for finding reverse DNS zones)
zone_discovery_server = 10.9.1.81
# DNS zone for zone transfer (default: tgna.tegna.com)
zone = tgna.tegna.com
# Optional parameters (uncomment to use)
# timeout = 5
# retries = 3

[Output]
# Output and logging configuration (all optional)
# output_directory = ./reports
# include_summary = true
# log_level = INFO
"""
        
        with open(self.config_path, 'w', encoding='utf-8') as f:
            f.write(config_content)
