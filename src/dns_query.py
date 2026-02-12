"""
DNS Query Engine for DNS-Qualys Comparison Application.

This module handles DNS PTR record queries with timeout and retry logic.
Uses dnspython library for DNS resolution.

Author: Mark Oldham
"""

import logging
from typing import Dict, List, Optional

import dns.resolver
import dns.reversename
import dns.exception
import dns.zone
import dns.query
import dns.rdataclass
import dns.rdatatype
import dns.name
import dns.message

from .config_manager import DNSConfig


class DNSQueryEngine:
    """
    Handles DNS PTR record queries for IP addresses.
    
    Provides both single and batch query capabilities with automatic
    retry logic and error handling.
    """
    
    def __init__(self, config: DNSConfig, logger: logging.Logger):
        """
        Initialize DNS Query Engine.
        
        Args:
            config: DNS configuration with server address, timeout, and retries
            logger: Logger instance for logging query attempts and failures
        """
        self.config = config
        self.logger = logger.getChild("DNSQueryEngine")
        
        # Configure DNS resolver
        self.resolver = dns.resolver.Resolver()
        self.resolver.nameservers = [config.server]
        self.resolver.timeout = config.timeout
        self.resolver.lifetime = config.timeout * config.retries
        
        self.logger.info(f"Initialized DNS Query Engine with server {config.server}")
        self.logger.debug(f"DNS timeout: {config.timeout}s, retries: {config.retries}")
    
    def query_ptr(self, ip_address: str) -> Optional[str]:
        """
        Query PTR record for a single IP address.
        
        Converts IP to reverse DNS format (e.g., 1.2.3.4 -> 4.3.2.1.in-addr.arpa)
        and queries for PTR record. Extracts hostname from the response.
        
        Args:
            ip_address: IPv4 address to query
            
        Returns:
            Hostname from PTR record, or None if query fails
            
        Example:
            >>> engine.query_ptr("192.168.1.1")
            "server01.example.com"
        """
        try:
            # Convert IP to reverse DNS format
            reverse_name = dns.reversename.from_address(ip_address)
            self.logger.debug(f"Querying PTR for {ip_address} ({reverse_name})")
            
            # Query PTR record
            answers = self.resolver.resolve(reverse_name, 'PTR')
            
            # Extract hostname from first answer
            # PTR records return FQDN with trailing dot, remove it
            hostname = str(answers[0]).rstrip('.')
            
            self.logger.debug(f"PTR query successful: {ip_address} -> {hostname}")
            return hostname
            
        except dns.resolver.NXDOMAIN:
            # No PTR record exists for this IP
            self.logger.debug(f"No PTR record found for {ip_address}")
            return None
            
        except dns.resolver.NoAnswer:
            # DNS server responded but no PTR record in answer
            self.logger.debug(f"No PTR answer for {ip_address}")
            return None
            
        except dns.resolver.Timeout:
            # Query timed out
            self.logger.warning(f"PTR query timeout for {ip_address}")
            return None
            
        except dns.exception.DNSException as e:
            # Other DNS errors
            self.logger.warning(f"DNS error querying {ip_address}: {e}")
            return None
            
        except Exception as e:
            # Unexpected errors
            self.logger.error(f"Unexpected error querying {ip_address}: {e}")
            return None
    
    def query_ptr_batch(self, ip_addresses: List[str]) -> Dict[str, Optional[str]]:
        """
        Query PTR records for multiple IP addresses.
        
        Processes each IP individually. If a query fails for a specific IP,
        logs the failure and continues processing remaining IPs.
        
        Args:
            ip_addresses: List of IPv4 addresses to query
            
        Returns:
            Dictionary mapping IP address to hostname (or None for failures)
            
        Example:
            >>> engine.query_ptr_batch(["192.168.1.1", "192.168.1.2"])
            {"192.168.1.1": "server01.example.com", "192.168.1.2": None}
        """
        results: Dict[str, Optional[str]] = {}
        total = len(ip_addresses)
        
        self.logger.info(f"Starting batch PTR query for {total} IP addresses")
        
        for index, ip_address in enumerate(ip_addresses, 1):
            # Log progress every 10 IPs or at the end
            if index % 10 == 0 or index == total:
                self.logger.info(f"Processing PTR queries: {index}/{total}")
            
            # Query PTR record
            hostname = self.query_ptr(ip_address)
            results[ip_address] = hostname
        
        # Log summary
        successful = sum(1 for v in results.values() if v is not None)
        failed = total - successful
        self.logger.info(f"Batch PTR query complete: {successful} successful, {failed} failed")
        
        return results

    def zone_transfer(self) -> Dict[str, str]:
        """
        Perform DNS zone transfer (AXFR) to get all A records.
        
        Retrieves all A records from the configured DNS zone.
        Extracts hostnames and IP addresses from the A records.
        
        Returns:
            Dictionary mapping IP address to hostname for all A records in zone
            
        Example:
            >>> engine.zone_transfer()
            {"192.168.1.1": "server01.example.com", "192.168.1.2": "server02.example.com"}
        """
        results: Dict[str, str] = {}
        total_a_records = 0
        
        try:
            self.logger.info(f"Starting zone transfer for {self.config.zone}")
            
            # Perform zone transfer
            zone = dns.zone.from_xfr(
                dns.query.xfr(self.config.server, self.config.zone, timeout=self.config.timeout)
            )
            
            # Process all records in the zone
            for name, node in zone.items():
                # Get A records
                rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.A)
                if rdataset:
                    # Build full hostname
                    if name == dns.name.empty:
                        # Root of zone
                        hostname = self.config.zone
                    else:
                        hostname = f"{name}.{self.config.zone}"
                    
                    # Get IP address from A record
                    for rdata in rdataset:
                        total_a_records += 1
                        ip_address = str(rdata.address)
                        
                        # Store IP -> hostname mapping
                        # If IP already exists, keep the first one
                        if ip_address not in results:
                            results[ip_address] = hostname
                            self.logger.debug(f"Zone transfer: {ip_address} -> {hostname}")
                        else:
                            self.logger.debug(f"Zone transfer: {ip_address} already mapped to {results[ip_address]}, also found in {hostname}")
            
            self.logger.info(f"Zone transfer complete: retrieved {total_a_records} total A records, {len(results)} unique IPs")
            return results
            
        except dns.exception.FormError as e:
            self.logger.error(f"Zone transfer failed - malformed data: {e}")
            return {}
            
        except dns.query.TransferError as e:
            self.logger.error(f"Zone transfer failed - transfer error: {e}")
            return {}
            
        except dns.exception.Timeout:
            self.logger.error(f"Zone transfer failed - timeout after {self.config.timeout}s")
            return {}
            
        except Exception as e:
            self.logger.error(f"Zone transfer failed - unexpected error: {e}")
            return {}

    def discover_reverse_zones(self) -> List[str]:
            """
            Discover all reverse DNS zones using dnscmd (Windows DNS server tool).

            This method uses the dnscmd command to enumerate all zones on the DNS server,
            then filters for reverse DNS zones (*.in-addr.arpa and *.ip6.arpa).

            Returns:
                List of reverse zone names

            Example:
                >>> engine.discover_reverse_zones()
                ["1.168.192.in-addr.arpa", "9.10.in-addr.arpa", "28.10.in-addr.arpa"]
            """
            import subprocess
            
            reverse_zones = []

            try:
                self.logger.info(f"Discovering zones using dnscmd from {self.config.zone_discovery_server}")

                # Use dnscmd to enumerate all zones on Windows DNS server
                cmd = ['dnscmd', self.config.zone_discovery_server, '/EnumZones']
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False
                )

                if result.returncode != 0:
                    self.logger.warning(f"dnscmd failed (return code {result.returncode}), falling back to SOA-based discovery")
                    return self._discover_zones_fallback()

                # Parse dnscmd output
                # Format: " zone_name    zone_type    properties..."
                lines = result.stdout.split('\n')
                all_zones = 0

                for line in lines:
                    line = line.strip()
                    if not line:
                        continue

                    # Skip header lines and command output
                    if line.startswith('Enumerated') or line.startswith('Command completed'):
                        continue

                    # Parse zone line - format: " zone_name    Primary/Secondary/etc    ..."
                    parts = line.split()
                    if len(parts) >= 2:
                        zone_name = parts[0]
                        all_zones += 1

                        # Skip special zones
                        if zone_name in ['TrustAnchors', '..cache', '..roothints']:
                            continue

                        # Filter for reverse DNS zones only
                        if zone_name.endswith('.in-addr.arpa') or zone_name.endswith('.ip6.arpa'):
                            reverse_zones.append(zone_name)

                self.logger.info(f"Discovered {len(reverse_zones)} reverse zones out of {all_zones} total zones")
                return reverse_zones

            except subprocess.TimeoutExpired:
                self.logger.warning("dnscmd timeout, falling back to SOA-based discovery")
                return self._discover_zones_fallback()
            except FileNotFoundError:
                self.logger.warning("dnscmd not found, falling back to SOA-based discovery")
                return self._discover_zones_fallback()
            except Exception as e:
                self.logger.error(f"Zone discovery failed: {e}, falling back to SOA-based discovery")
                return self._discover_zones_fallback()

    def _discover_zones_fallback(self) -> List[str]:
            """
            Fallback zone discovery using SOA record queries.
            
            Used when dnscmd is not available or fails.
            
            Returns:
                List of reverse zone names
            """
            reverse_zones = []
            
            try:
                self.logger.info("Using SOA-based fallback discovery")
                
                # Create a resolver for zone discovery
                resolver = dns.resolver.Resolver()
                resolver.nameservers = [self.config.server]
                resolver.timeout = 2

                # Test 10.x.x.x range (/16 networks)
                for second_octet in range(256):
                    zone = f"{second_octet}.10.in-addr.arpa"
                    try:
                        resolver.resolve(zone, 'SOA')
                        reverse_zones.append(zone)
                    except:
                        pass

                # Test 192.168.x.x range (/24 networks)
                for third_octet in range(256):
                    zone = f"{third_octet}.168.192.in-addr.arpa"
                    try:
                        resolver.resolve(zone, 'SOA')
                        reverse_zones.append(zone)
                    except:
                        pass

                self.logger.info(f"Fallback discovery found {len(reverse_zones)} zones")
                return reverse_zones
                
            except Exception as e:
                self.logger.error(f"Fallback discovery failed: {e}")
                return []


    def collect_all_ptr_records(self) -> Dict[str, str]:
        """
        Collect all PTR records from all discovered reverse zones.
        
        Discovers reverse zones, transfers each one, and extracts PTR records.
        
        Returns:
            Dictionary mapping IP address to hostname for all PTR records
            
        Example:
            >>> engine.collect_all_ptr_records()
            {"192.168.1.10": "server01.example.com", "192.168.1.20": "server02.example.com"}
        """
        all_ptr_records: Dict[str, str] = {}
        
        # Discover reverse zones
        reverse_zones = self.discover_reverse_zones()
        
        if not reverse_zones:
            self.logger.warning("No reverse zones discovered, trying direct zone transfer")
            # Fallback: try transferring common zones directly
            reverse_zones = [
                "1.168.192.in-addr.arpa",
                "2.168.192.in-addr.arpa",
                "9.10.in-addr.arpa",
                "160.10.in-addr.arpa",
                "161.10.in-addr.arpa"
            ]
        
        self.logger.info(f"Collecting PTR records from {len(reverse_zones)} reverse zones")
        
        # Transfer each reverse zone and extract PTR records
        for zone_name in reverse_zones:
            try:
                self.logger.info(f"Transferring reverse zone: {zone_name}")
                
                zone = dns.zone.from_xfr(
                    dns.query.xfr(
                        self.config.server,
                        zone_name,
                        timeout=self.config.timeout
                    )
                )
                
                # Extract PTR records
                ptr_count = 0
                for name, node in zone.items():
                    rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
                    if rdataset:
                        # Extract IP from reverse zone name and record name
                        ip_address = self._extract_ip_from_ptr(zone_name, str(name))
                        
                        # Get hostname from PTR data (remove trailing dot)
                        hostname = str(rdataset[0]).rstrip('.')
                        
                        if ip_address and ip_address not in all_ptr_records:
                            all_ptr_records[ip_address] = hostname
                            ptr_count += 1
                            self.logger.debug(f"PTR: {ip_address} -> {hostname}")
                
                self.logger.info(f"Collected {ptr_count} PTR records from {zone_name}")
                
            except dns.exception.FormError as e:
                self.logger.warning(f"Zone transfer denied for {zone_name}: {e}")
            except dns.query.TransferError as e:
                self.logger.warning(f"Zone transfer error for {zone_name}: {e}")
            except dns.exception.Timeout:
                self.logger.warning(f"Zone transfer timeout for {zone_name}")
            except Exception as e:
                self.logger.warning(f"Failed to transfer {zone_name}: {e}")
        
        self.logger.info(f"Total PTR records collected: {len(all_ptr_records)}")
        return all_ptr_records

    def collect_ptr_records_hybrid(self, sql_ip_addresses: List[str]) -> Dict[str, str]:
        """
        Collect PTR records using hybrid approach: zone transfers + direct queries.
        
        First attempts to collect PTR records via zone transfers from all discovered
        reverse zones. Then performs direct PTR queries for any SQL IPs that were
        not found in the zone transfer results.
        
        Args:
            sql_ip_addresses: List of IP addresses from SQL database to resolve
            
        Returns:
            Dictionary mapping IP address to hostname for all resolved IPs
            
        Example:
            >>> sql_ips = ["192.168.1.10", "192.168.1.20", "10.9.1.5"]
            >>> results = engine.collect_ptr_records_hybrid(sql_ips)
            >>> results
            {"192.168.1.10": "server01.example.com", 
             "192.168.1.20": "server02.example.com",
             "10.9.1.5": "app01.example.com"}
        """
        try:
            # Log start of hybrid collection
            self.logger.info(f"Starting hybrid PTR collection for {len(sql_ip_addresses)} SQL IP addresses")
            
            # Step 1: Collect PTR records via zone transfers
            self.logger.info("Step 1: Collecting PTR records via zone transfers...")
            zone_transfer_results = self.collect_all_ptr_records()
            
            # Log zone transfer results
            zone_transfer_count = len(zone_transfer_results)
            self.logger.info(f"Zone transfers complete: found {zone_transfer_count} PTR records")
            
            # Step 2: Identify unfound IPs (SQL IPs not in zone transfer results)
            sql_ip_set = set(sql_ip_addresses)
            zone_transfer_ip_set = set(zone_transfer_results.keys())
            unfound_ips = sql_ip_set - zone_transfer_ip_set
            
            unfound_count = len(unfound_ips)
            self.logger.info(f"Step 2: Identified {unfound_count} IPs not found in zone transfers")
            
            # Step 3: Perform direct PTR queries for unfound IPs
            if unfound_count > 0:
                self.logger.info(f"Step 3: Performing direct PTR queries for {unfound_count} unfound IPs...")
                
                direct_query_results = {}
                unfound_list = list(unfound_ips)
                
                for index, ip_address in enumerate(unfound_list, 1):
                    # Log progress every 10 queries
                    if index % 10 == 0 or index == unfound_count:
                        self.logger.info(f"Direct PTR queries: {index}/{unfound_count}")
                    
                    # Query PTR record
                    hostname = self.query_ptr(ip_address)
                    if hostname:
                        direct_query_results[ip_address] = hostname
                
                # Log direct query results
                direct_query_count = len(direct_query_results)
                direct_query_failed = unfound_count - direct_query_count
                self.logger.info(
                    f"Direct PTR queries complete: {direct_query_count} successful, "
                    f"{direct_query_failed} failed"
                )
            else:
                self.logger.info("Step 3: No direct PTR queries needed (all IPs found in zone transfers)")
                direct_query_results = {}
            
            # Step 4: Merge results
            final_results = {**zone_transfer_results, **direct_query_results}
            
            # Log final summary
            total_resolved = len(final_results)
            total_unresolved = len(sql_ip_addresses) - total_resolved
            self.logger.info(
                f"Hybrid PTR collection complete: {total_resolved} IPs resolved, "
                f"{total_unresolved} IPs with no PTR record"
            )
            
            return final_results
            
        except Exception as e:
            # Log error and return partial results
            self.logger.error(f"Error during hybrid PTR collection: {e}")
            # Return whatever we collected before the error
            try:
                return final_results
            except:
                return {}

    def _extract_ip_from_ptr(self, zone_name: str, record_name: str) -> Optional[str]:
        """
        Extract IP address from PTR zone name and record name.
        
        Args:
            zone_name: Reverse zone name (e.g., "1.168.192.in-addr.arpa")
            record_name: PTR record name (e.g., "10" or "@")
        
        Returns:
            IP address string (e.g., "192.168.1.10") or None if parsing fails
        """
        try:
            if not zone_name.endswith('.in-addr.arpa'):
                return None
            
            # Remove .in-addr.arpa suffix
            zone_parts = zone_name.replace('.in-addr.arpa', '').split('.')
            
            # Reverse the octets (they're in reverse order in DNS)
            zone_parts.reverse()
            
            # Handle record name
            if record_name == '@' or record_name == '':
                # @ means the zone itself
                return '.'.join(zone_parts)
            
            # Record name contains the remaining octets
            record_parts = record_name.split('.')
            # Combine zone parts with record parts
            all_parts = zone_parts + record_parts
            return '.'.join(all_parts)
        
        except Exception as e:
            self.logger.debug(f"Failed to parse PTR: zone={zone_name}, record={record_name}: {e}")
            return None


def extract_short_name(fqdn: str) -> str:
    """
    Extract short name from a fully qualified domain name (FQDN).
    
    Takes the substring before the first dot and converts to lowercase.
    Handles empty/null FQDNs by returning empty string.
    
    Args:
        fqdn: Fully qualified domain name
        
    Returns:
        Short name (hostname portion before first dot), lowercase
        
    Examples:
        >>> extract_short_name("server01.example.com")
        "server01"
        >>> extract_short_name("WEB-SERVER")
        "web-server"
        >>> extract_short_name("")
        ""
        >>> extract_short_name(None)
        ""
    """
    if not fqdn:
        return ""
    
    # Take substring before first dot
    short_name = fqdn.split('.')[0]
    
    # Convert to lowercase for case-insensitive comparison
    return short_name.lower()
