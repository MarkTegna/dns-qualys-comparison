#!/usr/bin/env python3
"""
Test script to diagnose DNS zone transfer issues
"""

import dns.zone
import dns.query
import dns.resolver
import dns.exception

# Configuration
DNS_SERVER = "192.168.168.55"
ZONE_NAME = "tgna.tegna.com"

print("=" * 70)
print("DNS Zone Transfer Diagnostic Tool")
print("=" * 70)
print(f"DNS Server: {DNS_SERVER}")
print(f"Zone Name: {ZONE_NAME}")
print("=" * 70)

# Test 1: Basic DNS connectivity
print("\n[Test 1] Testing basic DNS connectivity...")
try:
    resolver = dns.resolver.Resolver()
    resolver.nameservers = [DNS_SERVER]
    resolver.timeout = 5
    
    # Try to resolve a known hostname
    print(f"  Attempting to query DNS server {DNS_SERVER}...")
    answers = resolver.resolve("google.com", "A")
    print(f"  [OK] DNS server is responding")
except Exception as e:
    print(f"  [FAIL] DNS server not responding: {e}")

# Test 2: Check if zone exists
print("\n[Test 2] Checking if zone exists...")
try:
    resolver = dns.resolver.Resolver()
    resolver.nameservers = [DNS_SERVER]
    
    # Try to get SOA record for the zone
    answers = resolver.resolve(ZONE_NAME, "SOA")
    print(f"  [OK] Zone {ZONE_NAME} exists")
    print(f"  SOA: {answers[0]}")
except dns.resolver.NXDOMAIN:
    print(f"  [FAIL] Zone {ZONE_NAME} does not exist (NXDOMAIN)")
except dns.resolver.NoAnswer:
    print(f"  [FAIL] No SOA record found for {ZONE_NAME}")
except Exception as e:
    print(f"  [FAIL] Error querying zone: {e}")

# Test 3: Attempt zone transfer
print("\n[Test 3] Attempting zone transfer (AXFR) for A records...")
try:
    print(f"  Requesting zone transfer from {DNS_SERVER} for {ZONE_NAME}...")
    zone = dns.zone.from_xfr(
        dns.query.xfr(DNS_SERVER, ZONE_NAME, timeout=10)
    )
    
    print(f"  [OK] Zone transfer successful!")
    print(f"  Zone contains {len(zone.nodes)} nodes")
    
    # Count A records and build IP->hostname mapping
    a_records = {}
    total_a_records = 0
    for name, node in zone.items():
        rdataset = node.get_rdataset(dns.rdataclass.IN, dns.rdatatype.A)
        if rdataset:
            # Build full hostname
            if name == dns.name.empty:
                hostname = ZONE_NAME
            else:
                hostname = f"{name}.{ZONE_NAME}"
            
            # Get IP from A record
            for rdata in rdataset:
                total_a_records += 1
                ip_address = str(rdata.address)
                if ip_address not in a_records:
                    a_records[ip_address] = hostname
    
    print(f"  Found {total_a_records} total A records")
    print(f"  Found {len(a_records)} unique IP addresses")
    
    # Show first 10 A records as sample
    if len(a_records) > 0:
        print("\n  Sample A records:")
        for i, (ip, hostname) in enumerate(list(a_records.items())[:10]):
            print(f"    {ip} -> {hostname}")

except dns.exception.FormError as e:
    print(f"  [FAIL] Zone transfer failed - malformed data: {e}")
    print("  This usually means the server returned invalid data")
    
except dns.query.TransferError as e:
    print(f"  [FAIL] Zone transfer failed - transfer error: {e}")
    print("  This usually means:")
    print("    - Zone transfers are not allowed from this IP")
    print("    - The zone name is incorrect")
    print("    - The DNS server doesn't support AXFR")
    
except dns.exception.Timeout:
    print(f"  [FAIL] Zone transfer timed out")
    print("  This usually means:")
    print("    - The DNS server is not responding to AXFR requests")
    print("    - Firewall is blocking the connection")
    
except Exception as e:
    print(f"  [FAIL] Unexpected error: {type(e).__name__}: {e}")

# Test 4: Try alternative - query for NS records
print("\n[Test 4] Checking nameserver records...")
try:
    resolver = dns.resolver.Resolver()
    resolver.nameservers = [DNS_SERVER]
    
    answers = resolver.resolve(ZONE_NAME, "NS")
    print(f"  [OK] Found {len(answers)} nameserver(s):")
    for ns in answers:
        print(f"    {ns}")
except Exception as e:
    print(f"  [FAIL] Could not query NS records: {e}")

print("\n" + "=" * 70)
print("Diagnostic complete")
print("=" * 70)
