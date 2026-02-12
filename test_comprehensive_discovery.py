"""Test if 10.46.4.11 is in a parent zone (46.10.in-addr.arpa)"""

import sys
sys.path.insert(0, 'src')

from src.config_manager import ConfigurationManager
from src.logger import ApplicationLogger
from src.dns_query import DNSQueryEngine
import dns.zone
import dns.query
import dns.rdataclass
import dns.rdatatype

# Setup
app_logger = ApplicationLogger("INFO", "./logs")
logger = app_logger.setup_logging()
config_manager = ConfigurationManager("config.ini")
config_manager.load_config()
dns_config = config_manager.get_dns_config()

# Initialize DNS engine
dns_engine = DNSQueryEngine(dns_config, logger)

target_ip = "10.46.4.11"
parent_zone = "46.10.in-addr.arpa"

print("=" * 70)
print(f"Checking if {target_ip} is in parent zone {parent_zone}")
print("=" * 70)

# Check if parent zone exists
zones = dns_engine.discover_reverse_zones()
if parent_zone not in zones:
    print(f"\n[INFO] Parent zone {parent_zone} not in discovered zones")
    print(f"Attempting zone transfer anyway...")

# Try to transfer the parent zone
try:
    print(f"\nTransferring zone {parent_zone}...")
    zone = dns.zone.from_xfr(
        dns.query.xfr(
            dns_config.server,
            parent_zone,
            timeout=dns_config.timeout
        )
    )
    
    print(f"[OK] Zone transfer successful")
    
    # Look for our IP
    found = False
    ptr_count = 0
    
    for name, node in zone.items():
        rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
        if rdataset:
            ptr_count += 1
            
            # For parent zone, the record name should be "11.4" for 10.46.4.11
            # Zone: 46.10.in-addr.arpa (represents 10.46.0.0/16)
            # Record: 11.4 (represents .4.11)
            # Full: 11.4.46.10.in-addr.arpa -> 10.46.4.11
            
            ip_address = dns_engine._extract_ip_from_ptr(parent_zone, str(name))
            hostname = str(rdataset[0]).rstrip('.')
            
            if ip_address == target_ip:
                found = True
                print(f"\n[FOUND] {target_ip} in parent zone!")
                print(f"  Record name: {name}")
                print(f"  Extracted IP: {ip_address}")
                print(f"  Hostname: {hostname}")
    
    print(f"\nTotal PTR records in parent zone: {ptr_count}")
    
    if not found:
        print(f"\n[NOT FOUND] {target_ip} not in parent zone")
        print(f"\nShowing sample records from parent zone:")
        count = 0
        for name, node in zone.items():
            rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
            if rdataset:
                ip_address = dns_engine._extract_ip_from_ptr(parent_zone, str(name))
                hostname = str(rdataset[0]).rstrip('.')
                if ip_address and ip_address.startswith("10.46.4."):
                    print(f"  {ip_address} -> {hostname}")
                    count += 1
                    if count >= 10:
                        break

except Exception as e:
    print(f"\n[FAIL] Zone transfer failed: {e}")

print("\n" + "=" * 70)
