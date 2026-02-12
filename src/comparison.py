"""
Comparison data models for DNS-Qualys comparison application.

This module defines the data structures used to represent comparison results
between SQL database records and DNS PTR records.

Author: Mark Oldham
"""

from dataclasses import dataclass
from typing import List, Optional


@dataclass
class DiscrepancyRecord:
    """
    Represents a discrepancy between SQL and DNS records.
    
    Attributes:
        ip_address: The IP address with the discrepancy
        sql_hostname: The hostname from SQL database (None if missing from SQL)
        dns_hostname: The hostname from DNS PTR record (None if missing from DNS)
        discrepancy_type: Type of discrepancy ("Missing from DNS", "Missing from SQL", "Name Mismatch")
    """
    ip_address: str
    sql_hostname: Optional[str]
    dns_hostname: Optional[str]
    discrepancy_type: str


@dataclass
class MatchRecord:
    """
    Represents a perfect match between SQL and DNS records.
    
    Attributes:
        ip_address: The IP address that matches
        hostname: The matching hostname (short name)
    """
    ip_address: str
    hostname: str


@dataclass
class ComparisonResults:
    """
    Contains all comparison results between SQL and DNS records.
    
    Attributes:
        missing_from_dns: List of records that exist in SQL but not in DNS
        missing_from_sql: List of records that exist in DNS but not in SQL
        name_mismatches: List of records where hostnames differ between SQL and DNS
        matches: List of records with perfect matches
    """
    missing_from_dns: List[DiscrepancyRecord]
    missing_from_sql: List[DiscrepancyRecord]
    name_mismatches: List[DiscrepancyRecord]
    matches: List[MatchRecord]


import logging
from typing import Dict
from src.sql_retriever import HostRecord
from src.dns_query import extract_short_name


class ComparisonEngine:
    """
    Performs comparison between SQL database records and DNS PTR records.
    
    Identifies discrepancies including:
    - Records missing from DNS
    - Records missing from SQL
    - Name mismatches between SQL and DNS
    """
    
    def __init__(self, logger: logging.Logger):
        """
        Initialize Comparison Engine.
        
        Args:
            logger: Logger instance for logging comparison operations
        """
        self.logger = logger.getChild("ComparisonEngine")
    
    def compare(
        self,
        sql_records: List[HostRecord],
        dns_records: Dict[str, str]
    ) -> ComparisonResults:
        """
        Compare SQL and DNS records to identify discrepancies.
        
        Uses IP addresses as unique keys for matching records between sources.
        Identifies records missing from either source and name mismatches.
        
        Args:
            sql_records: List of HostRecord objects from SQL database
            dns_records: Dictionary mapping IP addresses to DNS hostnames
            
        Returns:
            ComparisonResults object containing all comparison findings
        """
        self.logger.info(
            f"Starting comparison: {len(sql_records)} SQL records, "
            f"{len(dns_records)} DNS records"
        )
        
        # Create sets of IP addresses from both sources
        sql_ips = {record.ip_address for record in sql_records}
        dns_ips = set(dns_records.keys())
        
        # Create mapping of IP to HostRecord for easy lookup
        sql_map = {record.ip_address: record for record in sql_records}
        
        # Identify IPs only in SQL (missing from DNS)
        missing_from_dns_ips = sql_ips - dns_ips
        missing_from_dns = []
        
        for ip in missing_from_dns_ips:
            sql_record = sql_map[ip]
            discrepancy = DiscrepancyRecord(
                ip_address=ip,
                sql_hostname=sql_record.fqdn if sql_record.fqdn else sql_record.hostname,
                dns_hostname=None,
                discrepancy_type="Missing from DNS"
            )
            missing_from_dns.append(discrepancy)
        
        self.logger.info(f"Found {len(missing_from_dns)} records missing from DNS")
        
        # Identify IPs only in DNS (missing from SQL)
        missing_from_sql_ips = dns_ips - sql_ips
        missing_from_sql = []
        
        for ip in missing_from_sql_ips:
            dns_hostname = dns_records[ip]
            discrepancy = DiscrepancyRecord(
                ip_address=ip,
                sql_hostname=None,
                dns_hostname=dns_hostname,
                discrepancy_type="Missing from SQL"
            )
            missing_from_sql.append(discrepancy)
        
        self.logger.info(f"Found {len(missing_from_sql)} records missing from SQL")
        
        # For IPs in both sources, compare short names
        common_ips = sql_ips & dns_ips
        name_mismatches = []
        matches = []
        
        for ip in common_ips:
            sql_record = sql_map[ip]
            dns_hostname = dns_records[ip]
            
            # Extract short names from both sources
            # Use FQDN if available, otherwise hostname
            sql_full_name = sql_record.fqdn if sql_record.fqdn else sql_record.hostname
            sql_short_name = extract_short_name(sql_full_name)
            dns_short_name = extract_short_name(dns_hostname)
            
            # Compare short names (case-insensitive via extract_short_name)
            if sql_short_name != dns_short_name:
                # Flag as name mismatch
                discrepancy = DiscrepancyRecord(
                    ip_address=ip,
                    sql_hostname=sql_full_name,
                    dns_hostname=dns_hostname,
                    discrepancy_type="Name Mismatch"
                )
                name_mismatches.append(discrepancy)
            else:
                # Flag as perfect match
                match = MatchRecord(
                    ip_address=ip,
                    hostname=sql_short_name  # Use the matched short name
                )
                matches.append(match)
        
        self.logger.info(
            f"Found {len(name_mismatches)} name mismatches and "
            f"{len(matches)} perfect matches"
        )
        
        # Create comparison results
        results = ComparisonResults(
            missing_from_dns=missing_from_dns,
            missing_from_sql=missing_from_sql,
            name_mismatches=name_mismatches,
            matches=matches
        )
        
        self.logger.info("Comparison complete")
        
        return results
