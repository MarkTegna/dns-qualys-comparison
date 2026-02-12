"""
Unit tests for DNS Query Engine module.

Tests PTR record queries, batch processing, and short name extraction.
Uses real DNS queries against public DNS servers.

Author: Mark Oldham
"""

import logging
import pytest
from unittest.mock import Mock, patch

from src.dns_query import DNSQueryEngine, extract_short_name
from src.config_manager import DNSConfig


@pytest.fixture
def dns_config():
    """Create a test DNS configuration."""
    return DNSConfig(
        server="8.8.8.8",  # Google Public DNS for testing
        timeout=5,
        retries=2
    )


@pytest.fixture
def logger():
    """Create a test logger."""
    test_logger = logging.getLogger("test_dns_query")
    test_logger.setLevel(logging.DEBUG)
    return test_logger


@pytest.fixture
def dns_engine(dns_config, logger):
    """Create a DNS Query Engine instance for testing."""
    return DNSQueryEngine(dns_config, logger)


class TestDNSQueryEngineInit:
    """Test DNS Query Engine initialization."""
    
    def test_initialization(self, dns_config, logger):
        """Test that DNS engine initializes correctly."""
        engine = DNSQueryEngine(dns_config, logger)
        
        assert engine.config == dns_config
        assert engine.resolver.nameservers == [dns_config.server]
        assert engine.resolver.timeout == dns_config.timeout
    
    def test_logger_child_created(self, dns_config, logger):
        """Test that a child logger is created with component name."""
        engine = DNSQueryEngine(dns_config, logger)
        
        assert engine.logger.name.endswith("DNSQueryEngine")


class TestQueryPTR:
    """Test single PTR record queries."""
    
    def test_query_ptr_with_known_ip(self, dns_engine):
        """Test PTR query with a known IP that has PTR record."""
        # Google's public DNS has a PTR record
        result = dns_engine.query_ptr("8.8.8.8")
        
        # Should return a hostname (dns.google or similar)
        assert result is not None
        assert isinstance(result, str)
        assert len(result) > 0
    
    def test_query_ptr_with_no_ptr_record(self, dns_engine):
        """Test PTR query with IP that has no PTR record."""
        # Use a private IP that likely has no public PTR record
        result = dns_engine.query_ptr("192.168.1.1")
        
        # Should return None for no PTR record
        assert result is None
    
    def test_query_ptr_removes_trailing_dot(self, dns_engine):
        """Test that trailing dot is removed from PTR response."""
        result = dns_engine.query_ptr("8.8.8.8")
        
        if result:  # If we got a result
            assert not result.endswith('.'), "Trailing dot should be removed"
    
    def test_query_ptr_with_invalid_ip_format(self, dns_engine):
        """Test PTR query with invalid IP format."""
        # Invalid IP should be handled gracefully
        result = dns_engine.query_ptr("invalid.ip.address")
        
        # Should return None for invalid IP
        assert result is None
    
    def test_query_ptr_with_timeout(self, dns_config, logger):
        """Test PTR query behavior with very short timeout."""
        # Create engine with very short timeout
        short_timeout_config = DNSConfig(
            server="8.8.8.8",
            timeout=0.001,  # 1ms - likely to timeout
            retries=1
        )
        engine = DNSQueryEngine(short_timeout_config, logger)
        
        # Query should timeout and return None
        result = engine.query_ptr("8.8.8.8")
        
        # Timeout should result in None
        assert result is None


class TestQueryPTRBatch:
    """Test batch PTR record queries."""
    
    def test_query_ptr_batch_with_multiple_ips(self, dns_engine):
        """Test batch query with multiple IP addresses."""
        ip_addresses = [
            "8.8.8.8",      # Google DNS - has PTR
            "8.8.4.4",      # Google DNS - has PTR
            "192.168.1.1",  # Private IP - likely no PTR
        ]
        
        results = dns_engine.query_ptr_batch(ip_addresses)
        
        # Should return dict with all IPs
        assert isinstance(results, dict)
        assert len(results) == 3
        
        # All IPs should be in results
        for ip in ip_addresses:
            assert ip in results
    
    def test_query_ptr_batch_continues_on_failure(self, dns_engine):
        """Test that batch query continues when individual queries fail."""
        ip_addresses = [
            "8.8.8.8",          # Valid - has PTR
            "invalid.ip",       # Invalid format
            "192.168.1.1",      # Valid - no PTR
            "8.8.4.4",          # Valid - has PTR
        ]
        
        results = dns_engine.query_ptr_batch(ip_addresses)
        
        # Should process all IPs despite failures
        assert len(results) == 4
        
        # Valid IPs with PTR should have results
        assert results.get("8.8.8.8") is not None
        assert results.get("8.8.4.4") is not None
        
        # Invalid IP should have None
        assert results.get("invalid.ip") is None
    
    def test_query_ptr_batch_empty_list(self, dns_engine):
        """Test batch query with empty IP list."""
        results = dns_engine.query_ptr_batch([])
        
        assert isinstance(results, dict)
        assert len(results) == 0
    
    def test_query_ptr_batch_single_ip(self, dns_engine):
        """Test batch query with single IP."""
        results = dns_engine.query_ptr_batch(["8.8.8.8"])
        
        assert len(results) == 1
        assert "8.8.8.8" in results
    
    def test_query_ptr_batch_logs_progress(self, dns_config, logger):
        """Test that batch query logs progress."""
        # Create a mock logger to capture log calls
        mock_logger = Mock(spec=logging.Logger)
        mock_child_logger = Mock(spec=logging.Logger)
        mock_logger.getChild.return_value = mock_child_logger
        
        engine = DNSQueryEngine(dns_config, mock_logger)
        
        # Query multiple IPs
        ip_addresses = ["8.8.8.8", "8.8.4.4", "1.1.1.1"]
        engine.query_ptr_batch(ip_addresses)
        
        # Should log start and completion
        assert mock_child_logger.info.called
        
        # Check for summary log
        log_calls = [str(call) for call in mock_child_logger.info.call_args_list]
        summary_logged = any("complete" in str(call).lower() for call in log_calls)
        assert summary_logged, "Should log completion summary"


class TestExtractShortName:
    """Test short name extraction from FQDNs."""
    
    def test_extract_short_name_from_fqdn(self):
        """Test extracting short name from FQDN."""
        assert extract_short_name("server01.example.com") == "server01"
        assert extract_short_name("web-server.internal.company.com") == "web-server"
        assert extract_short_name("db.example.org") == "db"
    
    def test_extract_short_name_from_hostname_only(self):
        """Test extracting short name from hostname without domain."""
        assert extract_short_name("server01") == "server01"
        assert extract_short_name("WEB-SERVER") == "web-server"
        assert extract_short_name("DB_HOST") == "db_host"
    
    def test_extract_short_name_converts_to_lowercase(self):
        """Test that short name is converted to lowercase."""
        assert extract_short_name("SERVER01.EXAMPLE.COM") == "server01"
        assert extract_short_name("WebServer") == "webserver"
        assert extract_short_name("DB-HOST") == "db-host"
    
    def test_extract_short_name_with_empty_string(self):
        """Test extracting short name from empty string."""
        assert extract_short_name("") == ""
    
    def test_extract_short_name_with_none(self):
        """Test extracting short name from None."""
        assert extract_short_name(None) == ""
    
    def test_extract_short_name_with_special_characters(self):
        """Test extracting short name with special characters."""
        assert extract_short_name("web-server-01.example.com") == "web-server-01"
        assert extract_short_name("db_host_prod.example.com") == "db_host_prod"
        assert extract_short_name("server-123.example.com") == "server-123"
    
    def test_extract_short_name_with_multiple_dots(self):
        """Test that only first part before first dot is extracted."""
        assert extract_short_name("host.sub.domain.example.com") == "host"
        assert extract_short_name("a.b.c.d.e.f") == "a"
    
    def test_extract_short_name_with_trailing_dot(self):
        """Test extracting short name from FQDN with trailing dot."""
        # DNS responses sometimes include trailing dot
        assert extract_short_name("server01.example.com.") == "server01"


class TestDNSQueryEngineErrorHandling:
    """Test error handling in DNS Query Engine."""
    
    def test_query_ptr_handles_dns_exceptions(self, dns_engine):
        """Test that DNS exceptions are handled gracefully."""
        # Query with invalid IP should not raise exception
        try:
            result = dns_engine.query_ptr("999.999.999.999")
            # Should return None, not raise exception
            assert result is None
        except Exception as e:
            pytest.fail(f"Should not raise exception, got: {e}")
    
    def test_query_ptr_batch_handles_mixed_failures(self, dns_engine):
        """Test that batch query handles mix of successes and failures."""
        ip_addresses = [
            "8.8.8.8",          # Valid
            "999.999.999.999",  # Invalid
            "not.an.ip",        # Invalid format
            "8.8.4.4",          # Valid
        ]
        
        try:
            results = dns_engine.query_ptr_batch(ip_addresses)
            # Should complete without exception
            assert len(results) == 4
        except Exception as e:
            pytest.fail(f"Should not raise exception, got: {e}")
    
    def test_unreachable_dns_server(self, logger):
        """Test behavior when DNS server is unreachable."""
        # Use an unreachable IP address
        unreachable_config = DNSConfig(
            server="192.0.2.1",  # TEST-NET-1, should be unreachable
            timeout=1,
            retries=1
        )
        engine = DNSQueryEngine(unreachable_config, logger)
        
        # Query should timeout and return None
        result = engine.query_ptr("8.8.8.8")
        assert result is None


class TestDNSQueryEngineIntegration:
    """Integration tests for DNS Query Engine."""
    
    def test_full_workflow_with_real_dns(self, dns_engine):
        """Test complete workflow with real DNS queries."""
        # Query multiple IPs
        ip_addresses = ["8.8.8.8", "8.8.4.4"]
        results = dns_engine.query_ptr_batch(ip_addresses)
        
        # Extract short names from results
        short_names = {}
        for ip, hostname in results.items():
            if hostname:
                short_names[ip] = extract_short_name(hostname)
        
        # Should have short names for successful queries
        assert len(short_names) > 0
        
        # Short names should be lowercase
        for short_name in short_names.values():
            assert short_name == short_name.lower()
    
    def test_batch_query_performance(self, dns_engine):
        """Test that batch query completes in reasonable time."""
        import time
        
        # Query 5 IPs
        ip_addresses = [
            "8.8.8.8",
            "8.8.4.4",
            "1.1.1.1",
            "192.168.1.1",
            "10.0.0.1",
        ]
        
        start_time = time.time()
        results = dns_engine.query_ptr_batch(ip_addresses)
        elapsed_time = time.time() - start_time
        
        # Should complete in reasonable time (< 30 seconds for 5 IPs)
        assert elapsed_time < 30, f"Batch query took too long: {elapsed_time}s"
        
        # Should have results for all IPs
        assert len(results) == 5
