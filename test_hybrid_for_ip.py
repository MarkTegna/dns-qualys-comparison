"""Test hybrid collection for specific IP 10.160.240.50"""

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
print("Testing Hybrid Collection for IP: 10.160.240.50")
print("=" * 70)

# Test with just this one IP
target_ip = "10.160.240.50"
sql_ips = [target_ip]

print(f"\nCalling collect_ptr_records_hybrid with: {sql_ips}")
print()

results = dns_engine.collect_ptr_records_hybrid(sql_ips)

print("\n" + "=" * 70)
print("Results:")
print("=" * 70)

if target_ip in results:
    print(f"[OK] {target_ip} found in results!")
    print(f"  {target_ip} -> {results[target_ip]}")
else:
    print(f"[FAIL] {target_ip} NOT in results")
    print(f"\nAll results returned: {results}")

print("\n" + "=" * 70)
