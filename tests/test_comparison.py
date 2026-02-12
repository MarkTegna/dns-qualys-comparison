"""
Unit tests for comparison engine module.

Tests the ComparisonEngine class and comparison logic for identifying
discrepancies between SQL and DNS records.

Author: Mark Oldham
"""

import logging
import pytest

from src.comparison import (
    ComparisonEngine,
    ComparisonResults,
    DiscrepancyRecord,
    MatchRecord
)
from src.sql_retriever import HostRecord


@pytest.fixture
def logger():
    """Create a logger for testing."""
    return logging.getLogger("test_comparison")


@pytest.fixture
def comparison_engine(logger):
    """Create a ComparisonEngine instance for testing."""
    return ComparisonEngine(logger)


class TestComparisonEngine:
    """Test suite for ComparisonEngine class."""
    
    def test_initialization(self, logger):
        """Test ComparisonEngine initialization."""
        engine = ComparisonEngine(logger)
        assert engine.logger is not None
        assert engine.logger.name.endswith("ComparisonEngine")
    
    def test_compare_with_empty_sets(self, comparison_engine):
        """Test comparison with empty SQL and DNS record sets."""
        sql_records = []
        dns_records = {}
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        assert isinstance(results, ComparisonResults)
        assert len(results.missing_from_dns) == 0
        assert len(results.missing_from_sql) == 0
        assert len(results.name_mismatches) == 0
        assert len(results.matches) == 0
    
    def test_compare_missing_from_dns(self, comparison_engine):
        """Test detection of records missing from DNS."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
            HostRecord(ip_address="192.168.1.2", hostname="server02", fqdn="server02.example.com"),
            HostRecord(ip_address="192.168.1.3", hostname="server03", fqdn="server03.example.com"),
        ]
        
        # DNS records missing some IPs
        dns_records = {
            "192.168.1.1": "server01.example.com"
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 2 records missing from DNS
        assert len(results.missing_from_dns) == 2
        
        # Check the missing records
        missing_ips = {record.ip_address for record in results.missing_from_dns}
        assert "192.168.1.2" in missing_ips
        assert "192.168.1.3" in missing_ips
        
        # Verify discrepancy records have correct structure
        for record in results.missing_from_dns:
            assert record.sql_hostname is not None
            assert record.dns_hostname is None
            assert record.discrepancy_type == "Missing from DNS"
    
    def test_compare_missing_from_sql(self, comparison_engine):
        """Test detection of records missing from SQL."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
        ]
        
        # DNS records with additional IPs
        dns_records = {
            "192.168.1.1": "server01.example.com",
            "192.168.1.2": "server02.example.com",
            "192.168.1.3": "server03.example.com",
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 2 records missing from SQL
        assert len(results.missing_from_sql) == 2
        
        # Check the missing records
        missing_ips = {record.ip_address for record in results.missing_from_sql}
        assert "192.168.1.2" in missing_ips
        assert "192.168.1.3" in missing_ips
        
        # Verify discrepancy records have correct structure
        for record in results.missing_from_sql:
            assert record.sql_hostname is None
            assert record.dns_hostname is not None
            assert record.discrepancy_type == "Missing from SQL"
    
    def test_compare_with_both_missing(self, comparison_engine):
        """Test comparison with records missing from both sources."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
            HostRecord(ip_address="192.168.1.2", hostname="server02", fqdn="server02.example.com"),
        ]
        
        # DNS records with different IPs
        dns_records = {
            "192.168.1.3": "server03.example.com",
            "192.168.1.4": "server04.example.com",
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 2 missing from DNS and 2 missing from SQL
        assert len(results.missing_from_dns) == 2
        assert len(results.missing_from_sql) == 2
        
        # Verify no overlap
        missing_dns_ips = {record.ip_address for record in results.missing_from_dns}
        missing_sql_ips = {record.ip_address for record in results.missing_from_sql}
        assert missing_dns_ips.isdisjoint(missing_sql_ips)
    
    def test_compare_uses_fqdn_when_available(self, comparison_engine):
        """Test that comparison uses FQDN from SQL when available."""
        # Create SQL record with FQDN
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
        ]
        
        # Empty DNS records
        dns_records = {}
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should use FQDN in discrepancy record
        assert len(results.missing_from_dns) == 1
        assert results.missing_from_dns[0].sql_hostname == "server01.example.com"
    
    def test_compare_uses_hostname_when_fqdn_empty(self, comparison_engine):
        """Test that comparison uses hostname when FQDN is empty."""
        # Create SQL record without FQDN
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn=""),
        ]
        
        # Empty DNS records
        dns_records = {}
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should use hostname in discrepancy record
        assert len(results.missing_from_dns) == 1
        assert results.missing_from_dns[0].sql_hostname == "server01"
    
    def test_compare_with_large_datasets(self, comparison_engine):
        """Test comparison with larger datasets."""
        # Create 100 SQL records
        sql_records = [
            HostRecord(
                ip_address=f"192.168.1.{i}",
                hostname=f"server{i:02d}",
                fqdn=f"server{i:02d}.example.com"
            )
            for i in range(1, 101)
        ]
        
        # Create DNS records for half of them
        dns_records = {
            f"192.168.1.{i}": f"server{i:02d}.example.com"
            for i in range(1, 51)
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 50 missing from DNS
        assert len(results.missing_from_dns) == 50
        assert len(results.missing_from_sql) == 0
    
    def test_compare_ip_uniqueness(self, comparison_engine):
        """Test that each IP appears in only one result category."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
            HostRecord(ip_address="192.168.1.2", hostname="server02", fqdn="server02.example.com"),
        ]
        
        # DNS records
        dns_records = {
            "192.168.1.2": "server02.example.com",
            "192.168.1.3": "server03.example.com",
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Collect all IPs from all categories
        all_ips = []
        all_ips.extend([r.ip_address for r in results.missing_from_dns])
        all_ips.extend([r.ip_address for r in results.missing_from_sql])
        all_ips.extend([r.ip_address for r in results.name_mismatches])
        all_ips.extend([r.ip_address for r in results.matches])
        
        # Each IP should appear only once
        assert len(all_ips) == len(set(all_ips))
    
    def test_compare_returns_comparison_results(self, comparison_engine):
        """Test that compare returns ComparisonResults object."""
        sql_records = []
        dns_records = {}
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        assert isinstance(results, ComparisonResults)
        assert hasattr(results, 'missing_from_dns')
        assert hasattr(results, 'missing_from_sql')
        assert hasattr(results, 'name_mismatches')
        assert hasattr(results, 'matches')
    
    def test_compare_perfect_matches(self, comparison_engine):
        """Test detection of perfect matches between SQL and DNS."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
            HostRecord(ip_address="192.168.1.2", hostname="server02", fqdn="server02.example.com"),
        ]
        
        # DNS records with matching hostnames
        dns_records = {
            "192.168.1.1": "server01.example.com",
            "192.168.1.2": "server02.example.com",
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 2 perfect matches
        assert len(results.matches) == 2
        assert len(results.name_mismatches) == 0
        
        # Check the match records
        match_ips = {record.ip_address for record in results.matches}
        assert "192.168.1.1" in match_ips
        assert "192.168.1.2" in match_ips
        
        # Verify match records have correct structure
        for record in results.matches:
            assert record.hostname is not None
            assert isinstance(record, MatchRecord)
    
    def test_compare_name_mismatches(self, comparison_engine):
        """Test detection of name mismatches between SQL and DNS."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
            HostRecord(ip_address="192.168.1.2", hostname="webserver", fqdn="webserver.example.com"),
        ]
        
        # DNS records with different hostnames
        dns_records = {
            "192.168.1.1": "host01.example.com",  # Different short name
            "192.168.1.2": "web-server.example.com",  # Different short name
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 2 name mismatches
        assert len(results.name_mismatches) == 2
        assert len(results.matches) == 0
        
        # Check the mismatch records
        mismatch_ips = {record.ip_address for record in results.name_mismatches}
        assert "192.168.1.1" in mismatch_ips
        assert "192.168.1.2" in mismatch_ips
        
        # Verify discrepancy records have correct structure
        for record in results.name_mismatches:
            assert record.sql_hostname is not None
            assert record.dns_hostname is not None
            assert record.discrepancy_type == "Name Mismatch"
    
    def test_compare_case_insensitive_matching(self, comparison_engine):
        """Test that short name comparison is case-insensitive."""
        # Create SQL records with uppercase
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="SERVER01", fqdn="SERVER01.EXAMPLE.COM"),
            HostRecord(ip_address="192.168.1.2", hostname="WebServer", fqdn="WebServer.Example.Com"),
        ]
        
        # DNS records with lowercase
        dns_records = {
            "192.168.1.1": "server01.example.com",
            "192.168.1.2": "webserver.example.com",
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should have 2 perfect matches (case-insensitive)
        assert len(results.matches) == 2
        assert len(results.name_mismatches) == 0
        
        # Verify hostnames are normalized to lowercase
        for record in results.matches:
            assert record.hostname.islower()
    
    def test_compare_mixed_results(self, comparison_engine):
        """Test comparison with mixed results (missing, mismatches, matches)."""
        # Create SQL records
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.example.com"),
            HostRecord(ip_address="192.168.1.2", hostname="server02", fqdn="server02.example.com"),
            HostRecord(ip_address="192.168.1.3", hostname="server03", fqdn="server03.example.com"),
            HostRecord(ip_address="192.168.1.4", hostname="server04", fqdn="server04.example.com"),
        ]
        
        # DNS records with various scenarios
        dns_records = {
            "192.168.1.1": "server01.example.com",  # Perfect match
            "192.168.1.2": "host02.example.com",    # Name mismatch
            # 192.168.1.3 missing from DNS
            "192.168.1.5": "server05.example.com",  # Missing from SQL
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Verify counts
        assert len(results.matches) == 1
        assert len(results.name_mismatches) == 1
        assert len(results.missing_from_dns) == 2  # 192.168.1.3 and 192.168.1.4
        assert len(results.missing_from_sql) == 1  # 192.168.1.5
        
        # Verify specific IPs
        assert results.matches[0].ip_address == "192.168.1.1"
        assert results.name_mismatches[0].ip_address == "192.168.1.2"
    
    def test_compare_short_name_extraction(self, comparison_engine):
        """Test that short names are correctly extracted from FQDNs."""
        # Create SQL records with FQDNs
        sql_records = [
            HostRecord(ip_address="192.168.1.1", hostname="server01", fqdn="server01.sub.domain.example.com"),
        ]
        
        # DNS records with different FQDN but same short name
        dns_records = {
            "192.168.1.1": "server01.different.domain.com",
        }
        
        results = comparison_engine.compare(sql_records, dns_records)
        
        # Should match because short names are the same
        assert len(results.matches) == 1
        assert len(results.name_mismatches) == 0
        assert results.matches[0].hostname == "server01"


class TestDiscrepancyRecord:
    """Test suite for DiscrepancyRecord dataclass."""
    
    def test_discrepancy_record_creation(self):
        """Test creating a DiscrepancyRecord."""
        record = DiscrepancyRecord(
            ip_address="192.168.1.1",
            sql_hostname="server01.example.com",
            dns_hostname=None,
            discrepancy_type="Missing from DNS"
        )
        
        assert record.ip_address == "192.168.1.1"
        assert record.sql_hostname == "server01.example.com"
        assert record.dns_hostname is None
        assert record.discrepancy_type == "Missing from DNS"
    
    def test_discrepancy_record_with_none_values(self):
        """Test DiscrepancyRecord with None values."""
        record = DiscrepancyRecord(
            ip_address="192.168.1.1",
            sql_hostname=None,
            dns_hostname="server01.example.com",
            discrepancy_type="Missing from SQL"
        )
        
        assert record.sql_hostname is None
        assert record.dns_hostname == "server01.example.com"


class TestMatchRecord:
    """Test suite for MatchRecord dataclass."""
    
    def test_match_record_creation(self):
        """Test creating a MatchRecord."""
        record = MatchRecord(
            ip_address="192.168.1.1",
            hostname="server01"
        )
        
        assert record.ip_address == "192.168.1.1"
        assert record.hostname == "server01"


class TestComparisonResults:
    """Test suite for ComparisonResults dataclass."""
    
    def test_comparison_results_creation(self):
        """Test creating a ComparisonResults object."""
        results = ComparisonResults(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        
        assert isinstance(results.missing_from_dns, list)
        assert isinstance(results.missing_from_sql, list)
        assert isinstance(results.name_mismatches, list)
        assert isinstance(results.matches, list)
    
    def test_comparison_results_with_data(self):
        """Test ComparisonResults with actual data."""
        missing_dns = [
            DiscrepancyRecord("192.168.1.1", "server01.example.com", None, "Missing from DNS")
        ]
        missing_sql = [
            DiscrepancyRecord("192.168.1.2", None, "server02.example.com", "Missing from SQL")
        ]
        
        results = ComparisonResults(
            missing_from_dns=missing_dns,
            missing_from_sql=missing_sql,
            name_mismatches=[],
            matches=[]
        )
        
        assert len(results.missing_from_dns) == 1
        assert len(results.missing_from_sql) == 1
        assert results.missing_from_dns[0].ip_address == "192.168.1.1"
        assert results.missing_from_sql[0].ip_address == "192.168.1.2"
