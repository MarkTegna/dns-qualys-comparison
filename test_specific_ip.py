"""Test if specific IP 10.46.4.11 is in DNS PTR records"""

import sys
sys.path.insert(0, 'src')

from src.config_manager import ConfigurationManager
from src.logger import ApplicationLogger
from src.dns_query import DNSQueryEngine

# Setup
app_logger = ApplicationLogger("INFO", "./logs")
logger = app_logger.setup_logging()
config_manager = ConfigurationManager("config.ini")
config_manager.load_config()
dns_config = config_manager.get_dns_config()

# Initialize DNS engine
dns_engine = DNSQueryEngine(dns_config, logger)

print("=" * 70)
print("Testing for IP: 10.46.4.11")
print("=" * 70)

# First, check if the zone exists
target_ip = "10.46.4.11"
target_zone = "4.46.10.in-addr.arpa"

print(f"\nStep 1: Checking if zone {target_zone} exists...")
zones = dns_engine.discover_reverse_zones()
print(f"Total zones discovered: {len(zones)}")

if target_zone in zones:
    print(f"[OK] Zone {target_zone} exists")
else:
    print(f"[FAIL] Zone {target_zone} does NOT exist")
    print(f"\nZones in 10.46.x range:")
    for zone in sorted(zones):
        if ".46.10.in-addr.arpa" in zone:
            print(f"  {zone}")
    sys.exit(1)

# Now collect PTR records from just this zone
print(f"\nStep 2: Collecting PTR records from {target_zone}...")
import dns.zone
import dns.query
import dns.rdataclass
import dns.rdatatype

try:
    zone = dns.zone.from_xfr(
        dns.query.xfr(
            dns_config.server,
            target_zone,
            timeout=dns_config.timeout
        )
    )
    
    ptr_count = 0
    found_target = False
    
    for name, node in zone.items():
        rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
        if rdataset:
            # Extract IP from reverse zone name and record name
            ip_address = dns_engine._extract_ip_from_ptr(target_zone, str(name))
            hostname = str(rdataset[0]).rstrip('.')
            
            ptr_count += 1
            
            if ip_address == target_ip:
                found_target = True
                print(f"[OK] Found {target_ip} in zone!")
                print(f"  Record name: {name}")
                print(f"  Extracted IP: {ip_address}")
                print(f"  Hostname: {hostname}")
    
    print(f"\nTotal PTR records in zone: {ptr_count}")
    
    if not found_target:
        print(f"[FAIL] {target_ip} NOT found in zone {target_zone}")
        print(f"\nShowing all IPs in 10.46.4.x range from this zone:")
        
        # Re-scan to show what's there
        for name, node in zone.items():
            rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
            if rdataset:
                ip_address = dns_engine._extract_ip_from_ptr(target_zone, str(name))
                if ip_address and ip_address.startswith("10.46.4."):
                    hostname = str(rdataset[0]).rstrip('.')
                    print(f"  {ip_address} -> {hostname}")
    
except Exception as e:
    print(f"[FAIL] Error transferring zone: {e}")
    sys.exit(1)

print("\n" + "=" * 70)
