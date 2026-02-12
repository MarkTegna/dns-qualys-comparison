"""Test what IPs are retrieved from SQL"""

import sys
sys.path.insert(0, 'src')

from src.config_manager import ConfigurationManager
from src.logger import ApplicationLogger
from src.sql_retriever import SQLDataRetriever

# Setup
app_logger = ApplicationLogger("INFO", "./logs")
logger = app_logger.setup_logging()
config_manager = ConfigurationManager("config.ini")
config_manager.load_config()
sql_config = config_manager.get_sql_config()

# Initialize SQL retriever
sql_retriever = SQLDataRetriever(sql_config, logger)

print("=" * 70)
print("Testing SQL IP Retrieval")
print("=" * 70)

try:
    # Connect and retrieve
    sql_retriever.connect()
    host_records = sql_retriever.retrieve_hosts()
    sql_retriever.disconnect()
    
    print(f"\nTotal host records retrieved: {len(host_records)}")
    
    # Extract IPs
    ip_addresses = [record.ip_address for record in host_records]
    
    # Check for our target IP
    target_ip = "10.160.240.50"
    
    if target_ip in ip_addresses:
        print(f"\n[OK] {target_ip} IS in SQL results")
        # Find the record
        for record in host_records:
            if record.ip_address == target_ip:
                print(f"  IP: {record.ip_address}")
                print(f"  Hostname: {record.hostname}")
                print(f"  FQDN: {record.fqdn}")
                break
    else:
        print(f"\n[FAIL] {target_ip} is NOT in SQL results")
        
        # Show some IPs in the 10.160.240.x range
        print(f"\nIPs in 10.160.240.x range from SQL:")
        count = 0
        for ip in sorted(ip_addresses):
            if ip.startswith("10.160.240."):
                print(f"  {ip}")
                count += 1
        
        if count == 0:
            print("  (none found)")
        else:
            print(f"\nTotal IPs in 10.160.240.x range: {count}")

except Exception as e:
    print(f"\n[FAIL] Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
