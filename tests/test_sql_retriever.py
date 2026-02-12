"""
Unit tests for SQL Data Retriever

Tests SQL Server connection handling, error cases, and logging behavior.

NOTE: These tests use mocks for SQL connections since a test database is not
available in the development environment. For production validation, integration
tests should be run against a real test database with known data.

Requirements tested:
- 1.2: SQL Database Connection
- 1.3: Connection failure handling
- 1.4: Record retrieval and validation
"""

import pytest
import logging
from unittest.mock import Mock, patch, MagicMock
from src.sql_retriever import SQLDataRetriever, SQLConnectionError
from src.config_manager import SQLConfig


@pytest.fixture
def sql_config():
    """Create a test SQL configuration"""
    return SQLConfig(
        server="test-server",
        database="test-db",
        table="test-table",
        username="test-user",
        password="test-pass",
        timeout=30,
        port=1433
    )


@pytest.fixture
def sql_config_windows_auth():
    """Create a test SQL configuration with Windows authentication"""
    return SQLConfig(
        server="test-server",
        database="test-db",
        table="test-table",
        username="",
        password="",
        timeout=30,
        port=1433
    )


@pytest.fixture
def mock_logger():
    """Create a mock logger"""
    logger = Mock(spec=logging.Logger)
    logger.getChild = Mock(return_value=logger)
    return logger


def test_sql_retriever_initialization(sql_config, mock_logger):
    """Test SQLDataRetriever initialization"""
    retriever = SQLDataRetriever(sql_config, mock_logger)
    
    assert retriever.config == sql_config
    assert retriever.connection is None
    assert retriever.cursor is None
    mock_logger.getChild.assert_called_once_with("SQLRetriever")


@patch('src.sql_retriever.pyodbc')
def test_connect_success_sql_auth(mock_pyodbc, sql_config, mock_logger):
    """Test successful connection with SQL Server authentication"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection
    
    # Create retriever and connect
    retriever = SQLDataRetriever(sql_config, mock_logger)
    result = retriever.connect()
    
    # Verify connection was successful
    assert result is True
    assert retriever.connection == mock_connection
    assert retriever.cursor == mock_cursor
    
    # Verify connection string was built correctly
    call_args = mock_pyodbc.connect.call_args[0][0]
    assert "DRIVER={SQL Server}" in call_args
    assert f"SERVER={sql_config.server},{sql_config.port}" in call_args
    assert f"DATABASE={sql_config.database}" in call_args
    assert f"UID={sql_config.username}" in call_args
    assert f"PWD={sql_config.password}" in call_args
    assert f"Connection Timeout={sql_config.timeout}" in call_args
    
    # Verify logging
    assert mock_logger.info.call_count >= 2  # Connection attempt and success


@patch('src.sql_retriever.pyodbc')
def test_connect_success_windows_auth(mock_pyodbc, sql_config_windows_auth, mock_logger):
    """Test successful connection with Windows authentication"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection
    
    # Create retriever and connect
    retriever = SQLDataRetriever(sql_config_windows_auth, mock_logger)
    result = retriever.connect()
    
    # Verify connection was successful
    assert result is True
    
    # Verify connection string uses Windows authentication
    call_args = mock_pyodbc.connect.call_args[0][0]
    assert "Trusted_Connection=yes" in call_args
    assert "UID=" not in call_args
    assert "PWD=" not in call_args


@patch('src.sql_retriever.pyodbc')
def test_connect_failure(mock_pyodbc, sql_config, mock_logger):
    """Test connection failure handling"""
    # Setup mock to raise error
    mock_pyodbc.Error = Exception  # Mock the pyodbc.Error class
    mock_pyodbc.connect.side_effect = Exception("Connection failed")
    
    # Create retriever and attempt connection
    retriever = SQLDataRetriever(sql_config, mock_logger)
    
    # Verify exception is raised
    with pytest.raises(SQLConnectionError) as exc_info:
        retriever.connect()
    
    # Verify error message contains connection details
    error_msg = str(exc_info.value)
    assert "test-server" in error_msg
    assert "test-db" in error_msg
    assert "Connection failed" in error_msg
    
    # Verify error was logged
    mock_logger.error.assert_called_once()


@patch('src.sql_retriever.pyodbc')
def test_disconnect_when_connected(mock_pyodbc, sql_config, mock_logger):
    """Test disconnection when connected"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection
    
    # Create retriever, connect, then disconnect
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()
    retriever.disconnect()
    
    # Verify cursor and connection were closed
    mock_cursor.close.assert_called_once()
    mock_connection.close.assert_called_once()
    
    # Verify internal state is cleared
    assert retriever.cursor is None
    assert retriever.connection is None
    
    # Verify logging
    assert any("Disconnected" in str(call) for call in mock_logger.info.call_args_list)


def test_disconnect_when_not_connected(sql_config, mock_logger):
    """Test disconnection when not connected (should not raise error)"""
    retriever = SQLDataRetriever(sql_config, mock_logger)
    
    # Should not raise any exception
    retriever.disconnect()
    
    # Verify state remains None
    assert retriever.cursor is None
    assert retriever.connection is None


@patch('src.sql_retriever.pyodbc')
def test_disconnect_with_error(mock_pyodbc, sql_config, mock_logger):
    """Test disconnection when close() raises an error"""
    # Setup mock connection that raises error on close
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection
    mock_pyodbc.Error = Exception
    
    # Make close() raise an error
    mock_cursor.close.side_effect = Exception("Close failed")
    
    # Create retriever and connect
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()
    
    # Disconnect should not raise, but should log warning
    retriever.disconnect()
    
    # Verify warning was logged
    mock_logger.warning.assert_called_once()


@patch('src.sql_retriever.pyodbc')
def test_connection_logging_no_password(mock_pyodbc, sql_config, mock_logger):
    """Test that password is not logged in connection attempts"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection
    
    # Create retriever and connect
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()
    
    # Verify that password is not in any log messages
    for call in mock_logger.info.call_args_list:
        log_message = str(call)
        assert sql_config.password not in log_message



def test_host_record_creation():
    """Test HostRecord dataclass creation"""
    from src.sql_retriever import HostRecord

    record = HostRecord(
        ip_address="192.168.1.1",
        hostname="server01",
        fqdn="server01.example.com"
    )

    assert record.ip_address == "192.168.1.1"
    assert record.hostname == "server01"
    assert record.fqdn == "server01.example.com"


def test_host_record_get_short_name():
    """Test HostRecord.get_short_name() method"""
    from src.sql_retriever import HostRecord

    # Test with FQDN
    record = HostRecord(
        ip_address="192.168.1.1",
        hostname="server01",
        fqdn="SERVER01.example.com"
    )
    assert record.get_short_name() == "server01"

    # Test with single name (no dots)
    record2 = HostRecord(
        ip_address="192.168.1.2",
        hostname="server02",
        fqdn="SERVER02"
    )
    assert record2.get_short_name() == "server02"

    # Test with empty FQDN
    record3 = HostRecord(
        ip_address="192.168.1.3",
        hostname="server03",
        fqdn=""
    )
    assert record3.get_short_name() == ""

    # Test with None FQDN (if allowed by dataclass)
    record4 = HostRecord(
        ip_address="192.168.1.4",
        hostname="server04",
        fqdn=None
    )
    assert record4.get_short_name() == ""


@patch('src.sql_retriever.pyodbc')
@patch('src.sql_retriever.validate_ipv4')
def test_retrieve_hosts_success(mock_validate, mock_pyodbc, sql_config, mock_logger):
    """Test successful host record retrieval"""
    from src.sql_retriever import HostRecord

    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection

    # Setup mock query results
    mock_row1 = MagicMock()
    mock_row1.IP = "192.168.1.1"
    mock_row1.HOSTNAME = "server01"
    mock_row1.FQDN = "server01.example.com"

    mock_row2 = MagicMock()
    mock_row2.IP = "192.168.1.2"
    mock_row2.HOSTNAME = "server02"
    mock_row2.FQDN = "server02.example.com"

    mock_cursor.fetchall.return_value = [mock_row1, mock_row2]

    # Mock validate_ipv4 to return True for all
    mock_validate.return_value = True

    # Create retriever, connect, and retrieve hosts
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()
    hosts = retriever.retrieve_hosts()

    # Verify results
    assert len(hosts) == 2
    assert isinstance(hosts[0], HostRecord)
    assert hosts[0].ip_address == "192.168.1.1"
    assert hosts[0].hostname == "server01"
    assert hosts[0].fqdn == "server01.example.com"
    assert hosts[1].ip_address == "192.168.1.2"

    # Verify query was executed
    mock_cursor.execute.assert_called_once()
    query = mock_cursor.execute.call_args[0][0]
    assert "SELECT DISTINCT" in query
    assert "IP" in query
    assert "HOSTNAME" in query
    assert "FQDN" in query
    assert sql_config.table in query
    assert "WHERE IP IS NOT NULL" in query


@patch('src.sql_retriever.pyodbc')
@patch('src.sql_retriever.validate_ipv4')
def test_retrieve_hosts_with_invalid_ips(mock_validate, mock_pyodbc, sql_config, mock_logger):
    """Test host retrieval with invalid IP addresses"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection

    # Setup mock query results with one invalid IP
    mock_row1 = MagicMock()
    mock_row1.IP = "192.168.1.1"
    mock_row1.HOSTNAME = "server01"
    mock_row1.FQDN = "server01.example.com"

    mock_row2 = MagicMock()
    mock_row2.IP = "999.999.999.999"  # Invalid IP
    mock_row2.HOSTNAME = "invalid"
    mock_row2.FQDN = "invalid.example.com"

    mock_row3 = MagicMock()
    mock_row3.IP = "192.168.1.2"
    mock_row3.HOSTNAME = "server02"
    mock_row3.FQDN = "server02.example.com"

    mock_cursor.fetchall.return_value = [mock_row1, mock_row2, mock_row3]

    # Mock validate_ipv4 to return False for invalid IP
    def validate_side_effect(ip):
        return ip != "999.999.999.999"

    mock_validate.side_effect = validate_side_effect

    # Create retriever, connect, and retrieve hosts
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()
    hosts = retriever.retrieve_hosts()

    # Verify only valid records returned
    assert len(hosts) == 2
    assert hosts[0].ip_address == "192.168.1.1"
    assert hosts[1].ip_address == "192.168.1.2"

    # Verify warning was logged for invalid IP
    warning_calls = [str(call) for call in mock_logger.warning.call_args_list]
    assert any("999.999.999.999" in call for call in warning_calls)
    assert any("invalid" in call for call in warning_calls)


@patch('src.sql_retriever.pyodbc')
def test_retrieve_hosts_not_connected(mock_pyodbc, sql_config, mock_logger):
    """Test retrieve_hosts raises error when not connected"""
    from src.sql_retriever import SQLConnectionError

    # Create retriever without connecting
    retriever = SQLDataRetriever(sql_config, mock_logger)

    # Verify exception is raised
    with pytest.raises(SQLConnectionError) as exc_info:
        retriever.retrieve_hosts()

    assert "Not connected" in str(exc_info.value)


@patch('src.sql_retriever.pyodbc')
def test_retrieve_hosts_query_failure(mock_pyodbc, sql_config, mock_logger):
    """Test retrieve_hosts handles query execution failure"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection
    mock_pyodbc.Error = Exception

    # Make execute raise an error
    mock_cursor.execute.side_effect = Exception("Query failed")

    # Create retriever and connect
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()

    # Verify exception is raised
    with pytest.raises(Exception) as exc_info:
        retriever.retrieve_hosts()

    assert "Failed to execute query" in str(exc_info.value)
    assert "Query failed" in str(exc_info.value)

    # Verify error was logged
    mock_logger.error.assert_called()


@patch('src.sql_retriever.pyodbc')
@patch('src.sql_retriever.validate_ipv4')
def test_retrieve_hosts_with_null_hostname_fqdn(mock_validate, mock_pyodbc, sql_config, mock_logger):
    """Test host retrieval with NULL hostname and FQDN values"""
    # Setup mock connection
    mock_connection = MagicMock()
    mock_cursor = MagicMock()
    mock_connection.cursor.return_value = mock_cursor
    mock_pyodbc.connect.return_value = mock_connection

    # Setup mock query results with NULL values
    mock_row = MagicMock()
    mock_row.IP = "192.168.1.1"
    mock_row.HOSTNAME = None
    mock_row.FQDN = None

    mock_cursor.fetchall.return_value = [mock_row]
    mock_validate.return_value = True

    # Create retriever, connect, and retrieve hosts
    retriever = SQLDataRetriever(sql_config, mock_logger)
    retriever.connect()
    hosts = retriever.retrieve_hosts()

    # Verify NULL values converted to empty strings
    assert len(hosts) == 1
    assert hosts[0].ip_address == "192.168.1.1"
    assert hosts[0].hostname == ""
    assert hosts[0].fqdn == ""


# ============================================================================
# Integration Tests (Require Real Test Database)
# ============================================================================
# These tests are skipped by default and should be run manually when a test
# database is available. They validate real SQL connections and queries.
# ============================================================================

@pytest.mark.skip(reason="Requires real test database - run manually")
def test_integration_real_connection():
    """
    Integration test: Connect to real test database
    
    This test requires:
    - SQL Server accessible at configured server
    - Test database with AssetHost_HOST table
    - Valid credentials in test configuration
    
    To run: pytest tests/test_sql_retriever.py::test_integration_real_connection -v
    """
    import logging
    from src.config_manager import SQLConfig
    
    # Configure with real test database credentials
    # TODO: Update these values for your test environment
    config = SQLConfig(
        server="test-sql-server",  # Replace with actual test server
        database="test-database",   # Replace with actual test database
        table="AssetHost_HOST",
        username="test-user",       # Replace with actual test user
        password="test-password",   # Replace with actual test password
        timeout=30,
        port=1433
    )
    
    logger = logging.getLogger("test")
    retriever = SQLDataRetriever(config, logger)
    
    try:
        # Test connection
        result = retriever.connect()
        assert result is True
        assert retriever.connection is not None
        assert retriever.cursor is not None
        
        # Test disconnection
        retriever.disconnect()
        assert retriever.connection is None
        assert retriever.cursor is None
        
    except SQLConnectionError as e:
        pytest.fail(f"Connection failed: {e}")


@pytest.mark.skip(reason="Requires real test database - run manually")
def test_integration_real_query_execution():
    """
    Integration test: Execute real query against test database
    
    This test requires:
    - SQL Server with test data
    - AssetHost_HOST table with known test records
    - At least one valid host record with IP, hostname, and FQDN
    
    To run: pytest tests/test_sql_retriever.py::test_integration_real_query_execution -v
    """
    import logging
    from src.config_manager import SQLConfig
    
    # Configure with real test database credentials
    config = SQLConfig(
        server="test-sql-server",
        database="test-database",
        table="AssetHost_HOST",
        username="test-user",
        password="test-password",
        timeout=30,
        port=1433
    )
    
    logger = logging.getLogger("test")
    retriever = SQLDataRetriever(config, logger)
    
    try:
        # Connect and retrieve hosts
        retriever.connect()
        hosts = retriever.retrieve_hosts()
        
        # Verify results
        assert isinstance(hosts, list)
        
        # If test data exists, verify structure
        if len(hosts) > 0:
            assert hasattr(hosts[0], 'ip_address')
            assert hasattr(hosts[0], 'hostname')
            assert hasattr(hosts[0], 'fqdn')
            
            # Verify IP validation worked
            from src.validators import validate_ipv4
            for host in hosts:
                assert validate_ipv4(host.ip_address), f"Invalid IP in results: {host.ip_address}"
        
        retriever.disconnect()
        
    except Exception as e:
        pytest.fail(f"Query execution failed: {e}")


@pytest.mark.skip(reason="Requires real test database - run manually")
def test_integration_invalid_credentials():
    """
    Integration test: Verify connection fails with invalid credentials
    
    This test validates that connection errors are properly handled
    when invalid credentials are provided.
    
    To run: pytest tests/test_sql_retriever.py::test_integration_invalid_credentials -v
    """
    import logging
    from src.config_manager import SQLConfig
    
    # Configure with intentionally invalid credentials
    config = SQLConfig(
        server="test-sql-server",
        database="test-database",
        table="AssetHost_HOST",
        username="invalid-user",
        password="invalid-password",
        timeout=5,  # Short timeout for faster failure
        port=1433
    )
    
    logger = logging.getLogger("test")
    retriever = SQLDataRetriever(config, logger)
    
    # Verify connection fails with appropriate error
    with pytest.raises(SQLConnectionError) as exc_info:
        retriever.connect()
    
    # Verify error message contains useful information
    error_msg = str(exc_info.value)
    assert "test-sql-server" in error_msg or "Failed to connect" in error_msg


@pytest.mark.skip(reason="Requires real test database - run manually")
def test_integration_record_validation():
    """
    Integration test: Verify invalid records are skipped
    
    This test requires:
    - Test database with some records containing invalid IP addresses
    - Ability to insert test data or known invalid records
    
    To run: pytest tests/test_sql_retriever.py::test_integration_record_validation -v
    """
    import logging
    from src.config_manager import SQLConfig
    
    config = SQLConfig(
        server="test-sql-server",
        database="test-database",
        table="AssetHost_HOST",
        username="test-user",
        password="test-password",
        timeout=30,
        port=1433
    )
    
    logger = logging.getLogger("test")
    retriever = SQLDataRetriever(config, logger)
    
    try:
        retriever.connect()
        hosts = retriever.retrieve_hosts()
        
        # Verify all returned records have valid IPs
        from src.validators import validate_ipv4
        for host in hosts:
            assert validate_ipv4(host.ip_address), \
                f"Invalid IP should have been skipped: {host.ip_address}"
        
        retriever.disconnect()
        
    except Exception as e:
        pytest.fail(f"Record validation test failed: {e}")
