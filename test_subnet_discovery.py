"""Test for /24 subnets within the /16 networks we found"""

import dns.zone
import dns.query
import dns.resolver
import dns.rdatatype

dns_server = "192.168.168.55"

# The /16 networks we found with significant PTR records
major_networks = [
    "28.10",      # Had 2972 PTR records
    "45.10",      # Had 534 PTR records
    "120.10",     # Had 531 PTR records
    "38.10",      # Had 230 PTR records
    "128.168.192", # Had 141 PTR records
    "12.10",      # Had 131 PTR records
    "122.10",     # Had 132 PTR records
]

print("=" * 70)
print("Testing for /24 subnets within major /16 networks")
print("=" * 70)

resolver = dns.resolver.Resolver()
resolver.nameservers = [dns_server]
resolver.timeout = 2

all_zones = []

for network in major_networks:
    print(f"\nTesting {network}.x.x subnets...")
    found_in_network = []
    
    # Test all 256 possible /24 subnets
    for subnet in range(256):
        zone = f"{subnet}.{network}.in-addr.arpa"
        try:
            answer = resolver.resolve(zone, 'SOA')
            found_in_network.append(zone)
        except:
            pass
    
    print(f"  Found {len(found_in_network)} /24 zones")
    all_zones.extend(found_in_network)

print("\n" + "=" * 70)
print(f"Total /24 zones found: {len(all_zones)}")
print("=" * 70)

if all_zones:
    print("\nCounting PTR records...")
    print("-" * 70)
    
    total_ptr = 0
    zones_with_records = []
    
    for zone in all_zones:
        try:
            zone_obj = dns.zone.from_xfr(
                dns.query.xfr(dns_server, zone, timeout=10)
            )
            
            ptr_count = 0
            for name, node in zone_obj.items():
                for rdataset in node.rdatasets:
                    if rdataset.rdtype == dns.rdatatype.PTR:
                        ptr_count += 1
            
            if ptr_count > 0:
                zones_with_records.append((zone, ptr_count))
                total_ptr += ptr_count
        except Exception as e:
            pass
    
    print(f"\nZones with PTR records: {len(zones_with_records)}")
    print(f"Total PTR records: {total_ptr}")
    
    if zones_with_records:
        print("\nTop 10 zones by PTR count:")
        for zone, count in sorted(zones_with_records, key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {zone}: {count} records")
