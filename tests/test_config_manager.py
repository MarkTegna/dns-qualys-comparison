"""Unit tests for Configuration Manager"""

import os
import tempfile
import pytest
from src.config_manager import (
    ConfigurationManager,
    ConfigurationError,
    SQLConfig,
    DNSConfig,
    OutputConfig
)


class TestConfigurationManager:
    """Test suite for ConfigurationManager class"""
    
    def test_create_default_config(self):
        """Test that default config file is created with correct structure"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            manager = ConfigurationManager(config_path)
            
            # Create default config
            manager.create_default_config()
            
            # Verify file exists
            assert os.path.exists(config_path)
            
            # Verify content includes required sections
            with open(config_path, 'r') as f:
                content = f.read()
                assert '[SQL]' in content
                assert '[DNS]' in content
                assert '[Output]' in content
                assert 'server = awe-sql02-pd' in content
                assert 'database = hqdsQualysApp' in content
                assert 'server = 192.168.168.55' in content
    
    def test_load_config_missing_file(self):
        """Test that missing config file triggers creation and raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "missing_config.ini")
            manager = ConfigurationManager(config_path)
            
            # Should raise error and create default file
            with pytest.raises(ConfigurationError, match="Configuration file not found"):
                manager.load_config()
            
            # Verify default file was created
            assert os.path.exists(config_path)
    
    def test_load_config_success(self):
        """Test successful configuration loading"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            # Create a valid config file
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            result = manager.load_config()
            
            assert result is True
    
    def test_get_sql_config_valid(self):
        """Test retrieving valid SQL configuration"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass
timeout = 60
port = 1234

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            sql_config = manager.get_sql_config()
            
            assert isinstance(sql_config, SQLConfig)
            assert sql_config.server == "test-server"
            assert sql_config.database == "test-db"
            assert sql_config.table == "test-table"
            assert sql_config.username == "test-user"
            assert sql_config.password == "test-pass"
            assert sql_config.timeout == 60
            assert sql_config.port == 1234
    
    def test_get_sql_config_defaults(self):
        """Test SQL configuration with default values"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            sql_config = manager.get_sql_config()
            
            # Check defaults
            assert sql_config.timeout == 30
            assert sql_config.port == 1433
    
    def test_get_sql_config_missing_required(self):
        """Test that missing required SQL parameters raise error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
# Missing table, username, password

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            with pytest.raises(ConfigurationError, match="Missing required SQL parameters"):
                manager.get_sql_config()
    
    def test_get_dns_config_valid(self):
        """Test retrieving valid DNS configuration"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
timeout = 10
retries = 5
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            dns_config = manager.get_dns_config()
            
            assert isinstance(dns_config, DNSConfig)
            assert dns_config.server == "192.168.1.1"
            assert dns_config.timeout == 10
            assert dns_config.retries == 5
    
    def test_get_dns_config_defaults(self):
        """Test DNS configuration with default values"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            dns_config = manager.get_dns_config()
            
            # Check defaults
            assert dns_config.timeout == 5
            assert dns_config.retries == 3
    
    def test_get_output_config_valid(self):
        """Test retrieving valid output configuration"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1

[Output]
output_directory = /custom/path
include_summary = false
log_level = DEBUG
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            output_config = manager.get_output_config()
            
            assert isinstance(output_config, OutputConfig)
            assert output_config.output_directory == "/custom/path"
            assert output_config.include_summary is False
            assert output_config.log_level == "DEBUG"
    
    def test_get_output_config_defaults(self):
        """Test output configuration with all defaults (missing section)"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            output_config = manager.get_output_config()
            
            # Check defaults
            assert output_config.output_directory == "./reports"
            assert output_config.include_summary is True
            assert output_config.log_level == "INFO"
    
    def test_get_config_before_load(self):
        """Test that getting config before loading raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            manager = ConfigurationManager(config_path)
            
            with pytest.raises(ConfigurationError, match="Configuration not loaded"):
                manager.get_sql_config()
            
            with pytest.raises(ConfigurationError, match="Configuration not loaded"):
                manager.get_dns_config()
            
            with pytest.raises(ConfigurationError, match="Configuration not loaded"):
                manager.get_output_config()


class TestConfigurationValidation:
    """Test suite for configuration validation"""
    
    def test_validate_sql_empty_server(self):
        """Test that empty SQL server parameter raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = 
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            with pytest.raises(ConfigurationError, match="Missing required SQL parameters: server|Parameter 'SQL server' cannot be empty"):
                manager.get_sql_config()
    
    def test_validate_sql_empty_database(self):
        """Test that empty SQL database parameter raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = 
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            with pytest.raises(ConfigurationError, match="Missing required SQL parameters: database|Parameter 'SQL database' cannot be empty"):
                manager.get_sql_config()
    
    def test_validate_sql_empty_table(self):
        """Test that empty SQL table parameter raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = 
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            with pytest.raises(ConfigurationError, match="Missing required SQL parameters: table|Parameter 'SQL table' cannot be empty"):
                manager.get_sql_config()
    
    def test_validate_sql_whitespace_only(self):
        """Test that whitespace-only SQL parameters raise error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            # Use actual whitespace value that configparser will preserve
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.1.1
"""
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            # Manually set a whitespace-only value to test the validation
            manager.config['SQL']['server'] = '   '
            
            with pytest.raises(ConfigurationError, match="Parameter 'SQL server' cannot be empty"):
                manager.get_sql_config()
    
    def test_validate_dns_invalid_ip_format(self):
        """Test that invalid DNS IP address format raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = invalid-ip-address
"""
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            with pytest.raises(ConfigurationError, match="Invalid DNS server IP address format"):
                manager.get_dns_config()
    
    def test_validate_dns_ip_octet_too_large(self):
        """Test that DNS IP with octet > 255 raises error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "test_config.ini")
            
            config_content = """[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = 192.168.256.1
"""
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(config_content)
            
            manager = ConfigurationManager(config_path)
            manager.load_config()
            
            with pytest.raises(ConfigurationError, match="Invalid DNS server IP address format"):
                manager.get_dns_config()
    
    def test_validate_dns_valid_ip_addresses(self):
        """Test that valid DNS IP addresses are accepted"""
        valid_ips = [
            "192.168.1.1",
            "10.0.0.1",
            "172.16.0.1",
            "8.8.8.8",
            "255.255.255.255",
            "0.0.0.0"
        ]
        
        for valid_ip in valid_ips:
            with tempfile.TemporaryDirectory() as tmpdir:
                config_path = os.path.join(tmpdir, "test_config.ini")
                
                config_content = f"""[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = {valid_ip}
"""
                with open(config_path, 'w', encoding='utf-8') as f:
                    f.write(config_content)
                
                manager = ConfigurationManager(config_path)
                manager.load_config()
                dns_config = manager.get_dns_config()
                
                assert dns_config.server == valid_ip
    
    def test_validate_dns_invalid_ip_formats(self):
        """Test that various invalid DNS IP formats raise errors"""
        invalid_ips = [
            "192.168.1",           # Too few octets
            "192.168.1.1.1",       # Too many octets
            "192.168.-1.1",        # Negative octet
            "192.168.1.1a",        # Letter in octet
            "192.168..1",          # Empty octet
            "",                    # Empty string
            "hostname.domain.com", # Hostname instead of IP
        ]
        
        for invalid_ip in invalid_ips:
            with tempfile.TemporaryDirectory() as tmpdir:
                config_path = os.path.join(tmpdir, "test_config.ini")
                
                config_content = f"""[SQL]
server = test-server
database = test-db
table = test-table
username = test-user
password = test-pass

[DNS]
server = {invalid_ip}
"""
                with open(config_path, 'w', encoding='utf-8') as f:
                    f.write(config_content)
                
                manager = ConfigurationManager(config_path)
                manager.load_config()
                
                with pytest.raises(ConfigurationError, match="Invalid DNS server IP address format|Missing required DNS parameter"):
                    manager.get_dns_config()

