"""Test the hybrid collection method with the specific IP that was failing"""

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

# Test with the specific IP that was failing
test_ips = ["10.46.4.11", "192.168.1.1", "10.9.1.81"]

print("=" * 70)
print("Testing Hybrid PTR Collection")
print("=" * 70)

print(f"\nTest IPs: {test_ips}")
print("\nRunning hybrid collection...")

results = dns_engine.collect_ptr_records_hybrid(test_ips)

print(f"\n{'='*70}")
print("Results:")
print(f"{'='*70}")

for ip in test_ips:
    if ip in results:
        print(f"[OK] {ip} -> {results[ip]}")
    else:
        print(f"[FAIL] {ip} -> NOT FOUND")

print(f"\n{'='*70}")
print(f"Total resolved: {len(results)}/{len(test_ips)}")
print(f"{'='*70}")
