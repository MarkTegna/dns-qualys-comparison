# PTR Records Implementation Guide

## Overview

This document explains how DNS-Gather collects, processes, and displays PTR (Pointer) records in a consolidated worksheet. This implementation can be replicated in other projects that need to work with reverse DNS zones.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [DNS Server Configuration](#dns-server-configuration)
3. [Libraries and Dependencies](#libraries-and-dependencies)
4. [Zone Transfer Process](#zone-transfer-process)
5. [PTR Record Extraction](#ptr-record-extraction)
6. [IP Address Parsing](#ip-address-parsing)
7. [Data Consolidation](#data-consolidation)
8. [Excel Export](#excel-export)
9. [Code Examples](#code-examples)

---

## Architecture Overview

The PTR Records feature follows this workflow:

```
DNS Server → Zone Discovery → Zone Transfer → Record Parsing → IP Extraction → Consolidation → Excel Export
```

### Key Components

1. **DNS Manager**: Handles connections and zone transfers
2. **Zone Discovery**: Identifies reverse DNS zones
3. **Zone Transfer**: Performs AXFR to retrieve all records
4. **Excel Exporter**: Creates consolidated PTR Records worksheet

---

## DNS Server Configuration

### Server Details

- **Zone Transfer Server**: `192.168.168.55`
- **Zone Discovery Server**: `10.9.1.81` (optional, can be same as transfer server)
- **Protocol**: TCP (required for zone transfers)
- **Port**: 53 (standard DNS)
- **Authentication**: TSIG (optional, not used in current implementation)

### Configuration File (DNS-Gather.ini)

```ini
[DNS]
server_address = 192.168.168.55
zone_discovery_server = 10.9.1.81
port = 53
timeout = 10
use_tcp = true
```

---

## Libraries and Dependencies

### Primary DNS Library: dnspython

```python
# Installation
pip install dnspython

# Key modules used
import dns.zone          # Zone transfer and parsing
import dns.query         # DNS queries and AXFR
import dns.rdatatype     # Record type constants
import dns.resolver      # DNS resolution
import dns.message       # DNS message construction
```

**Version**: dnspython 2.x or higher

**Documentation**: https://dnspython.readthedocs.io/

### Excel Library: openpyxl

```python
# Installation
pip install openpyxl

# Key modules used
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
```

**Version**: openpyxl 3.x or higher

---

## Zone Transfer Process

### Step 1: Establish DNS Connection

```python
from typing import Optional
import dns.query
import dns.message

class DNSManager:
    def __init__(self, server: str, port: int = 53, timeout: int = 10, use_tcp: bool = True):
        self.server = server
        self.port = port
        self.timeout = timeout
        self.use_tcp = use_tcp
        self.tsig_keyring = None
        self.tsig_keyname = None
```

### Step 2: Perform AXFR Zone Transfer

```python
import dns.zone

def perform_axfr(self, zone_name: str):
    """
    Perform AXFR zone transfer
    
    Args:
        zone_name: Name of the zone to transfer (e.g., "1.168.192.in-addr.arpa")
    
    Returns:
        Tuple of (list of DNSRecord objects, error message)
    """
    records = []
    error_message = ''
    
    try:
        # Perform zone transfer
        zone = dns.zone.from_xfr(
            dns.query.xfr(
                self.server,           # DNS server IP: 192.168.168.55
                zone_name,             # Zone to transfer
                timeout=self.timeout,  # 10 seconds
                port=self.port,        # 53
                keyring=self.tsig_keyring,  # None (no TSIG)
                keyname=self.tsig_keyname   # None (no TSIG)
            )
        )
        
        # Parse zone data
        records = self.parse_zone_data(zone, zone_name)
        
    except dns.exception.FormError as exc:
        error_message = f"Zone transfer denied or malformed: {str(exc)}"
    except dns.query.TransferError as exc:
        error_message = f"Zone transfer error: {str(exc)}"
    except dns.exception.Timeout:
        error_message = f"Zone transfer timeout for {zone_name}"
    except Exception as exc:
        error_message = f"Zone transfer failed: {str(exc)}"
    
    return records, error_message
```

### Step 3: Parse Zone Data

```python
def parse_zone_data(self, zone: dns.zone.Zone, zone_name: str):
    """
    Parse zone data into DNSRecord objects
    
    Args:
        zone: DNS zone object from dnspython
        zone_name: Name of the zone being parsed
    
    Returns:
        List of DNSRecord objects
    """
    records = []
    
    for name, node in zone.nodes.items():
        name_str = str(name)
        
        for rdataset in node.rdatasets:
            rtype = dns.rdatatype.to_text(rdataset.rdtype)
            ttl = rdataset.ttl
            
            for rdata in rdataset:
                data_str = str(rdata)
                
                record = DNSRecord(
                    name=name_str,
                    record_type=rtype,
                    ttl=ttl,
                    data=data_str
                )
                records.append(record)
    
    return records
```

---

## PTR Record Extraction

### Identifying Reverse DNS Zones

Reverse DNS zones are identified by their suffix:

- **IPv4 Reverse Zones**: End with `.in-addr.arpa`
  - Example: `1.168.192.in-addr.arpa` (reverse zone for 192.168.1.0/24)
  
- **IPv6 Reverse Zones**: End with `.ip6.arpa`
  - Example: `0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.0.8.b.d.0.1.0.0.2.ip6.arpa`

### Filtering PTR Records

```python
def create_ptr_records_sheet(self, wb, zones, records_by_zone):
    """
    Create consolidated PTR records sheet
    
    Args:
        wb: Workbook object
        zones: List of ZoneInfo objects
        records_by_zone: Dictionary mapping zone names to lists of DNSRecord objects
    """
    # Collect all PTR records
    ptr_records = []
    
    for zone in zones:
        records = records_by_zone.get(zone.name, [])
        
        for record in records:
            # Filter for PTR record type only
            if record.record_type == 'PTR':
                # Extract IP address from zone name and record name
                ip_address = self.extract_ip_from_ptr(zone.name, record.name)
                
                # FQDN is the PTR data (remove trailing dot)
                fqdn = record.data.rstrip('.')
                
                ptr_records.append({
                    'ip': ip_address,
                    'fqdn': fqdn,
                    'zone': zone.name,
                    'ttl': record.ttl
                })
    
    return ptr_records
```

---

## IP Address Parsing

### Understanding Reverse DNS Zone Structure

#### IPv4 Reverse Zones

In DNS, IPv4 addresses are reversed for PTR lookups:

- **Forward**: `192.168.1.10`
- **Reverse**: `10.1.168.192.in-addr.arpa`

The zone name contains the network portion (reversed), and the record name contains the host portion.

**Example 1: /24 Network**
- Zone: `1.168.192.in-addr.arpa` (represents 192.168.1.0/24)
- Record: `10` (represents host .10)
- Full IP: `192.168.1.10`

**Example 2: /16 Network**
- Zone: `168.192.in-addr.arpa` (represents 192.168.0.0/16)
- Record: `10.1` (represents .1.10)
- Full IP: `192.168.1.10`

### IP Extraction Algorithm

```python
def extract_ip_from_ptr(self, zone_name: str, record_name: str) -> str:
    """
    Extract IP address from PTR zone name and record name
    
    Args:
        zone_name: Reverse zone name (e.g., "1.168.192.in-addr.arpa")
        record_name: PTR record name (e.g., "10" or "@")
    
    Returns:
        IP address string (e.g., "192.168.1.10")
    """
    try:
        if zone_name.endswith('.in-addr.arpa'):
            # IPv4 reverse zone
            # Remove .in-addr.arpa suffix
            zone_parts = zone_name.replace('.in-addr.arpa', '').split('.')
            
            # Reverse the octets (they're in reverse order in DNS)
            zone_parts.reverse()
            
            # Handle record name
            if record_name == '@':
                # @ means the zone itself
                return '.'.join(zone_parts)
            
            # Record name contains the remaining octets
            record_parts = record_name.split('.')
            # Combine zone parts with record parts
            all_parts = zone_parts + record_parts
            return '.'.join(all_parts)
        
        if zone_name.endswith('.ip6.arpa'):
            # IPv6 reverse zone
            zone_parts = zone_name.replace('.ip6.arpa', '').split('.')
            zone_parts.reverse()
            
            if record_name == '@':
                ipv6_hex = ''.join(zone_parts)
            else:
                record_parts = record_name.split('.')
                record_parts.reverse()
                ipv6_hex = ''.join(record_parts + zone_parts)
            
            # Format as IPv6 (insert colons every 4 characters)
            ipv6_formatted = ':'.join(
                [ipv6_hex[i:i+4] for i in range(0, len(ipv6_hex), 4)]
            )
            return ipv6_formatted
        
        # Not a reverse zone - return as-is
        return f"{record_name}.{zone_name}"
    
    except Exception:
        # If parsing fails, return a combined string
        return f"{record_name}.{zone_name}"
```

### IP Extraction Examples

**Example 1: Standard /24 Zone**
```python
zone_name = "1.168.192.in-addr.arpa"
record_name = "10"

# Step 1: Remove suffix
# "1.168.192"

# Step 2: Split and reverse
# ["1", "168", "192"] → ["192", "168", "1"]

# Step 3: Add record name
# ["192", "168", "1"] + ["10"] = ["192", "168", "1", "10"]

# Step 4: Join
# Result: "192.168.1.10"
```

**Example 2: /16 Zone with Multi-Octet Record**
```python
zone_name = "168.192.in-addr.arpa"
record_name = "10.1"

# Step 1: Remove suffix
# "168.192"

# Step 2: Split and reverse
# ["168", "192"] → ["192", "168"]

# Step 3: Split record name and add
# ["192", "168"] + ["10", "1"] = ["192", "168", "10", "1"]

# Step 4: Join
# Result: "192.168.10.1"
```

---

## Data Consolidation

### Sorting PTR Records

PTR records are sorted by IP address for easy lookup:

```python
def ip_sort_key(self, ip_str: str) -> tuple:
    """
    Generate sort key for IP address (handles both IPv4 and IPv6)
    
    Args:
        ip_str: IP address string
    
    Returns:
        Tuple for sorting
    """
    try:
        # Try to parse as IPv4
        if '.' in ip_str and ':' not in ip_str:
            parts = ip_str.split('.')
            return tuple(int(p) if p.isdigit() else 0 for p in parts[:4])
        
        # IPv6 or other - sort alphabetically
        return (ip_str,)
    except Exception:
        return (ip_str,)

# Sort PTR records by IP address
ptr_records.sort(key=lambda x: self.ip_sort_key(x['ip']))
```

### Data Structure

Each PTR record is stored as a dictionary:

```python
{
    'ip': '192.168.1.10',           # Extracted IP address
    'fqdn': 'server1.example.com',  # Target hostname (from PTR data)
    'zone': '1.168.192.in-addr.arpa',  # Source zone
    'ttl': 300                       # Time to live
}
```

---

## Excel Export

### Creating the PTR Records Worksheet

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

def create_ptr_records_sheet(self, wb: Workbook, zones, records_by_zone):
    """Create PTR Records worksheet"""
    
    # Create worksheet at index 1 (after Zone List)
    ws = wb.create_sheet('PTR Records', 1)
    
    # Headers
    headers = ['IP Address', 'FQDN', 'Zone', 'TTL']
    ws.append(headers)
    
    # Apply header formatting
    header_fill = PatternFill(
        start_color='4472C4',
        end_color='4472C4',
        fill_type='solid'
    )
    header_font = Font(color='FFFFFF', bold=True)
    header_alignment = Alignment(horizontal='left', vertical='center')
    
    for col in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment
    
    # Collect and sort PTR records
    ptr_records = []
    for zone in zones:
        records = records_by_zone.get(zone.name, [])
        for record in records:
            if record.record_type == 'PTR':
                ip_address = self.extract_ip_from_ptr(zone.name, record.name)
                fqdn = record.data.rstrip('.')
                ptr_records.append({
                    'ip': ip_address,
                    'fqdn': fqdn,
                    'zone': zone.name,
                    'ttl': record.ttl
                })
    
    ptr_records.sort(key=lambda x: self.ip_sort_key(x['ip']))
    
    # Add PTR record data
    for ptr in ptr_records:
        ws.append([
            ptr['ip'],
            ptr['fqdn'],
            ptr['zone'],
            ptr['ttl']
        ])
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = get_column_letter(column[0].column)
        for cell in column:
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except Exception:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width
```

---

## Code Examples

### Complete Workflow Example

```python
from typing import List, Tuple
import dns.zone
import dns.query
import dns.rdatatype

# Step 1: Initialize DNS Manager
dns_manager = DNSManager(
    server='192.168.168.55',
    port=53,
    timeout=10,
    use_tcp=True
)

# Step 2: Discover zones (including reverse zones)
zone_discovery = ZoneDiscovery(dns_manager)
zones = zone_discovery.enumerate_zones()

# Step 3: Perform zone transfers
zone_transfer = ZoneTransfer(dns_manager)
records_by_zone = {}

for zone in zones:
    records, error = zone_transfer.perform_axfr(zone.name)
    if not error:
        records_by_zone[zone.name] = records

# Step 4: Create Excel workbook with PTR Records sheet
exporter = ExcelExporter(output_directory='./Reports')
output_file = exporter.create_workbook(zones, records_by_zone)

print(f"PTR Records exported to: {output_file}")
```

### Testing with Sample Data

```python
# Sample reverse zone data
sample_zone = "1.168.192.in-addr.arpa"
sample_records = [
    DNSRecord(name='10', record_type='PTR', ttl=300, data='server1.example.com.'),
    DNSRecord(name='20', record_type='PTR', ttl=300, data='server2.example.com.'),
    DNSRecord(name='30', record_type='PTR', ttl=300, data='server3.example.com.')
]

# Extract IP addresses
for record in sample_records:
    ip = extract_ip_from_ptr(sample_zone, record.name)
    fqdn = record.data.rstrip('.')
    print(f"{ip} → {fqdn}")

# Output:
# 192.168.1.10 → server1.example.com
# 192.168.1.20 → server2.example.com
# 192.168.1.30 → server3.example.com
```

---

## Key Implementation Notes

### 1. Zone Transfer Requirements

- **TCP Required**: Zone transfers (AXFR) require TCP, not UDP
- **Server Permissions**: DNS server must allow zone transfers from your IP
- **Timeout**: Set appropriate timeout (10 seconds recommended)
- **Error Handling**: Always handle transfer failures gracefully

### 2. Reverse Zone Identification

- Check zone name suffix: `.in-addr.arpa` or `.ip6.arpa`
- Don't assume all zones are reverse zones
- Handle both /8, /16, /24, and /32 networks

### 3. IP Address Parsing

- **Always reverse** the zone name octets
- **Concatenate** zone octets with record name octets
- **Handle @ records** (represents the zone itself)
- **Support multi-octet** record names (e.g., "10.1")

### 4. Data Quality

- **Remove trailing dots** from FQDNs (PTR data)
- **Sort by IP address** for usability
- **Include zone name** for traceability
- **Preserve TTL values** for reference

### 5. Performance Considerations

- Zone transfers can be slow for large zones
- Consider implementing progress indicators
- Cache zone data if performing multiple operations
- Handle timeouts gracefully

---

## Troubleshooting

### Common Issues

**Issue**: Zone transfer denied
- **Solution**: Check DNS server ACLs, ensure your IP is allowed

**Issue**: Incorrect IP addresses extracted
- **Solution**: Verify zone name parsing, check for non-standard zone structures

**Issue**: Missing PTR records
- **Solution**: Ensure filtering for record_type == 'PTR', check zone transfer success

**Issue**: Timeout errors
- **Solution**: Increase timeout value, check network connectivity

---

## References

- **dnspython Documentation**: https://dnspython.readthedocs.io/
- **RFC 1035**: Domain Names - Implementation and Specification
- **RFC 2317**: Classless IN-ADDR.ARPA Delegation
- **openpyxl Documentation**: https://openpyxl.readthedocs.io/

---

## Summary

The PTR Records implementation:

1. **Connects** to DNS server (192.168.168.55) via TCP
2. **Discovers** reverse DNS zones (*.in-addr.arpa, *.ip6.arpa)
3. **Transfers** zones using AXFR (dnspython library)
4. **Filters** for PTR record types
5. **Extracts** IP addresses by reversing zone name octets
6. **Consolidates** all PTR records across zones
7. **Sorts** by IP address for easy lookup
8. **Exports** to Excel worksheet with formatting

This approach provides a complete view of all reverse DNS mappings in a single, sortable worksheet.
