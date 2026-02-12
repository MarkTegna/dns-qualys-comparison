"""Test if specific IP 10.160.240.50 is in DNS PTR records"""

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
print("Testing for IP: 10.160.240.50")
print("=" * 70)

# First, test direct PTR query
target_ip = "10.160.240.50"

print(f"\nStep 1: Direct PTR query for {target_ip}...")
result = dns_engine.query_ptr(target_ip)
if result:
    print(f"[OK] Direct query successful: {target_ip} -> {result}")
else:
    print(f"[FAIL] Direct query returned None")

# Check what zone this should be in
target_zone = "240.160.10.in-addr.arpa"

print(f"\nStep 2: Checking if zone {target_zone} exists...")
zones = dns_engine.discover_reverse_zones()
print(f"Total zones discovered: {len(zones)}")

if target_zone in zones:
    print(f"[OK] Zone {target_zone} exists")
else:
    print(f"[FAIL] Zone {target_zone} does NOT exist")
    print(f"\nZones in 10.160.x range:")
    for zone in sorted(zones):
        if ".160.10.in-addr.arpa" in zone:
            print(f"  {zone}")

# Try zone transfer if zone exists
if target_zone in zones:
    print(f"\nStep 3: Collecting PTR records from {target_zone}...")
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
            print(f"\nShowing all IPs in 10.160.240.x range from this zone:")
            
            # Re-scan to show what's there
            for name, node in zone.items():
                rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
                if rdataset:
                    ip_address = dns_engine._extract_ip_from_ptr(target_zone, str(name))
                    if ip_address and ip_address.startswith("10.160.240."):
                        hostname = str(rdataset[0]).rstrip('.')
                        print(f"  {ip_address} -> {hostname}")
        
    except Exception as e:
        print(f"[FAIL] Error transferring zone: {e}")

# Also check parent zone
parent_zone = "160.10.in-addr.arpa"
print(f"\nStep 4: Checking parent zone {parent_zone}...")
if parent_zone in zones:
    print(f"[OK] Parent zone {parent_zone} exists")
    print(f"Attempting to find {target_ip} in parent zone...")
    
    try:
        zone = dns.zone.from_xfr(
            dns.query.xfr(
                dns_config.server,
                parent_zone,
                timeout=dns_config.timeout
            )
        )
        
        found_in_parent = False
        for name, node in zone.items():
            rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
            if rdataset:
                ip_address = dns_engine._extract_ip_from_ptr(parent_zone, str(name))
                if ip_address == target_ip:
                    hostname = str(rdataset[0]).rstrip('.')
                    found_in_parent = True
                    print(f"[OK] Found {target_ip} in PARENT zone!")
                    print(f"  Record name: {name}")
                    print(f"  Hostname: {hostname}")
        
        if not found_in_parent:
            print(f"[INFO] {target_ip} not found in parent zone either")
            
    except Exception as e:
        print(f"[FAIL] Error transferring parent zone: {e}")

print("\n" + "=" * 70)
print("Summary:")
print(f"  Direct PTR query: {'SUCCESS' if result else 'FAILED'}")
print("=" * 70)
