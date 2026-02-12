"""Test PTR record collection for 10.46.4.11 - check all possible zones"""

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

print("=" * 70)
print(f"Searching for {target_ip} in ALL 10.46.x zones")
print("=" * 70)

# Get all zones
zones = dns_engine.discover_reverse_zones()

# Filter for 10.46.x zones
relevant_zones = [z for z in zones if ".46.10.in-addr.arpa" in z]
print(f"\nFound {len(relevant_zones)} zones in 10.46.x range")

# Check each zone for our IP
for zone_name in sorted(relevant_zones):
    try:
        zone = dns.zone.from_xfr(
            dns.query.xfr(
                dns_config.server,
                zone_name,
                timeout=dns_config.timeout
            )
        )
        
        for name, node in zone.items():
            rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.PTR)
            if rdataset:
                ip_address = dns_engine._extract_ip_from_ptr(zone_name, str(name))
                
                if ip_address == target_ip:
                    hostname = str(rdataset[0]).rstrip('.')
                    print(f"\n[FOUND] {target_ip} in zone {zone_name}")
                    print(f"  Record name: {name}")
                    print(f"  Hostname: {hostname}")
                    sys.exit(0)
    
    except Exception as e:
        print(f"Error checking zone {zone_name}: {e}")

print(f"\n[NOT FOUND] {target_ip} not found in any 10.46.x zone")
print("\n" + "=" * 70)
