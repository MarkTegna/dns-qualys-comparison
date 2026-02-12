"""Test script to discover what reverse zones exist on the DNS server"""

import dns.zone
import dns.query
import dns.resolver
import dns.rdatatype

dns_server = "192.168.168.55"
zone_discovery_server = "10.9.1.81"

print("=" * 70)
print("Zone Discovery Test")
print("=" * 70)
print(f"DNS Server: {dns_server}")
print(f"Zone Discovery Server: {zone_discovery_server}")
print("=" * 70)

# Try to query for SOA records of common reverse zones
test_zones = [
    # Class C networks
    "1.168.192.in-addr.arpa",
    "2.168.192.in-addr.arpa",
    "3.168.192.in-addr.arpa",
    # Class B networks
    "9.10.in-addr.arpa",
    "160.10.in-addr.arpa",
    "161.10.in-addr.arpa",
    "162.10.in-addr.arpa",
    "163.10.in-addr.arpa",
    "164.10.in-addr.arpa",
    "165.10.in-addr.arpa",
    "166.10.in-addr.arpa",
    "167.10.in-addr.arpa",
    "168.10.in-addr.arpa",
    "169.10.in-addr.arpa",
    "170.10.in-addr.arpa",
    # Try some other common private ranges
    "0.10.in-addr.arpa",
    "1.10.in-addr.arpa",
    "2.10.in-addr.arpa",
    "3.10.in-addr.arpa",
    "4.10.in-addr.arpa",
    "5.10.in-addr.arpa",
    "6.10.in-addr.arpa",
    "7.10.in-addr.arpa",
    "8.10.in-addr.arpa",
]

print("\nTesting for SOA records (indicates zone exists):")
print("-" * 70)

resolver = dns.resolver.Resolver()
resolver.nameservers = [dns_server]
resolver.timeout = 5

existing_zones = []

for zone in test_zones:
    try:
        answer = resolver.resolve(zone, 'SOA')
        print(f"✓ {zone} - EXISTS (SOA found)")
        existing_zones.append(zone)
    except dns.resolver.NXDOMAIN:
        print(f"✗ {zone} - Does not exist")
    except dns.resolver.NoAnswer:
        print(f"? {zone} - No SOA record")
    except Exception as e:
        print(f"? {zone} - Error: {e}")

print("\n" + "=" * 70)
print(f"Found {len(existing_zones)} existing zones")
print("=" * 70)

if existing_zones:
    print("\nAttempting zone transfers of existing zones:")
    print("-" * 70)
    
    total_ptr_records = 0
    
    for zone in existing_zones:
        try:
            print(f"\nTransferring {zone}...")
            zone_obj = dns.zone.from_xfr(
                dns.query.xfr(dns_server, zone, timeout=10)
            )
            
            ptr_count = 0
            for name, node in zone_obj.items():
                for rdataset in node.rdatasets:
                    if rdataset.rdtype == dns.rdatatype.PTR:
                        ptr_count += 1
            
            print(f"  → {ptr_count} PTR records")
            total_ptr_records += ptr_count
            
        except Exception as e:
            print(f"  → Transfer failed: {e}")
    
    print("\n" + "=" * 70)
    print(f"TOTAL PTR RECORDS: {total_ptr_records}")
    print("=" * 70)
