"""Test direct DNS query for 10.46.4.11 to verify user's claim"""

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

target_ip = "10.46.4.11"

print("=" * 70)
print(f"Testing direct PTR query for {target_ip}")
print("=" * 70)

# Try direct PTR query (this is what the user claims works)
print(f"\nAttempting direct PTR query for {target_ip}...")
hostname = dns_engine.query_ptr(target_ip)

if hostname:
    print(f"[OK] PTR query successful!")
    print(f"  {target_ip} -> {hostname}")
    print(f"\nThis confirms the PTR record exists in DNS.")
    print(f"However, it's NOT being collected via zone transfer.")
    print(f"\nPossible reasons:")
    print(f"  1. The zone 4.46.10.in-addr.arpa doesn't exist")
    print(f"  2. The PTR might be in a parent zone (46.10.in-addr.arpa)")
    print(f"  3. The PTR might be delegated to another server")
else:
    print(f"[FAIL] PTR query failed - no record found")
    print(f"\nThis means the IP truly has no PTR record in DNS.")

print("\n" + "=" * 70)
