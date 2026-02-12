# Design Document: DNS-Qualys Comparison Application

## Overview

The DNS-Qualys Comparison Application is a Python-based Windows tool that performs bidirectional comparison between Qualys SQL database host records and DNS PTR records. The application uses a modular architecture with separate components for configuration management, database access, DNS queries, comparison logic, and report generation.

The application follows a pipeline architecture:
1. Load and validate configuration
2. Retrieve records from SQL database
3. Query DNS PTR records for all IP addresses
4. Perform comparison and identify discrepancies
5. Generate XLSX report with findings

## Architecture

### High-Level Architecture

```mermaid
graph TD
    A[Main Application] --> B[Configuration Manager]
    A --> C[SQL Data Retriever]
    A --> D[DNS Query Engine]
    A --> E[Comparison Engine]
    A --> F[Report Generator]
    A --> G[Logger]
    
    B --> H[.ini Config File]
    C --> I[SQL Database]
    D --> J[DNS Server]
    E --> K[Comparison Results]
    F --> L[XLSX Report]
    G --> M[Log File]
```

### Component Responsibilities

1. **Configuration Manager**: Reads, validates, and provides access to configuration parameters
2. **SQL Data Retriever**: Connects to SQL database and retrieves host records
3. **DNS Query Engine**: Queries DNS server for PTR records
4. **Comparison Engine**: Performs IP-based comparison and identifies discrepancies
5. **Report Generator**: Creates XLSX output with comparison results
6. **Logger**: Provides centralized logging functionality

## Components and Interfaces

### Configuration Manager

**Purpose**: Manage application configuration from .ini files

**Interface**:
```python
class ConfigurationManager:
    def __init__(self, config_path: str)
    def load_config() -> bool
    def get_sql_config() -> SQLConfig
    def get_dns_config() -> DNSConfig
    def get_output_config() -> OutputConfig
    def create_default_config() -> None
```

**Configuration Structure**:
```ini
[SQL]
server = awe-sql02-pd
database = hqdsQualysApp
table = AssetHost_HOST
username = 
password = 
# timeout = 30
# port = 1433

[DNS]
server = 192.168.168.55
# timeout = 5
# retries = 3

[Output]
# output_directory = ./reports
# include_summary = true
# log_level = INFO
```

**Key Behaviors**:
- Creates default .ini file if missing
- Validates required parameters before returning config objects
- Raises ConfigurationError for missing or invalid parameters

### SQL Data Retriever

**Purpose**: Connect to SQL database and retrieve host records

**Interface**:
```python
class SQLDataRetriever:
    def __init__(self, config: SQLConfig, logger: Logger)
    def connect() -> bool
    def retrieve_hosts() -> List[HostRecord]
    def disconnect() -> None
```

**Data Model**:
```python
@dataclass
class HostRecord:
    ip_address: str
    hostname: str
    fqdn: str
    
    def get_short_name() -> str
```

**Key Behaviors**:
- Uses pyodbc for SQL Server connectivity
- Validates IP addresses before adding to results
- Logs connection attempts and query execution
- Handles connection failures gracefully

**SQL Query**:
```sql
SELECT DISTINCT 
    IP_ADDRESS,
    HOSTNAME,
    FQDN
FROM AssetHost_HOST
WHERE IP_ADDRESS IS NOT NULL
ORDER BY IP_ADDRESS
```

### DNS Query Engine

**Purpose**: Query DNS server for PTR records

**Interface**:
```python
class DNSQueryEngine:
    def __init__(self, config: DNSConfig, logger: Logger)
    def query_ptr(ip_address: str) -> Optional[str]
    def query_ptr_batch(ip_addresses: List[str]) -> Dict[str, Optional[str]]
```

**Key Behaviors**:
- Uses dnspython library for DNS queries
- Performs reverse DNS lookups (PTR records)
- Handles query failures for individual IPs without stopping batch processing
- Implements timeout and retry logic
- Extracts short name from FQDN responses

**DNS Query Logic**:
```python
def query_ptr(ip_address: str) -> Optional[str]:
    # Convert IP to reverse DNS format (e.g., 1.2.3.4 -> 4.3.2.1.in-addr.arpa)
    reverse_name = dns.reversename.from_address(ip_address)
    # Query PTR record
    answers = dns.resolver.resolve(reverse_name, 'PTR')
    # Extract hostname from first answer
    return str(answers[0])
```

### Comparison Engine

**Purpose**: Compare SQL and DNS records to identify discrepancies

**Interface**:
```python
class ComparisonEngine:
    def __init__(self, logger: Logger)
    def compare(sql_records: List[HostRecord], 
                dns_records: Dict[str, str]) -> ComparisonResults
```

**Data Model**:
```python
@dataclass
class ComparisonResults:
    missing_from_dns: List[DiscrepancyRecord]
    missing_from_sql: List[DiscrepancyRecord]
    name_mismatches: List[DiscrepancyRecord]
    matches: List[MatchRecord]
    
@dataclass
class DiscrepancyRecord:
    ip_address: str
    sql_hostname: Optional[str]
    dns_hostname: Optional[str]
    discrepancy_type: str  # "Missing from DNS", "Missing from SQL", "Name Mismatch"
    
@dataclass
class MatchRecord:
    ip_address: str
    hostname: str
```

**Comparison Algorithm**:
1. Create sets of IP addresses from both sources
2. Identify IPs only in SQL (missing from DNS)
3. Identify IPs only in DNS (missing from SQL)
4. For IPs in both sources:
   - Extract short names from both hostnames
   - Compare short names (case-insensitive)
   - Flag mismatches

**Short Name Extraction**:
```python
def extract_short_name(fqdn: str) -> str:
    if not fqdn:
        return ""
    # Take substring before first dot
    return fqdn.split('.')[0].lower()
```

### Report Generator

**Purpose**: Create XLSX reports with comparison results

**Interface**:
```python
class ReportGenerator:
    def __init__(self, logger: Logger)
    def generate_report(results: ComparisonResults, 
                       output_path: str) -> bool
    def get_output_filename() -> str
```

**Report Structure**:

**Sheet 1: Missing from DNS**
| IP Address | SQL Hostname | SQL Short Name |
|------------|--------------|----------------|

**Sheet 2: Missing from SQL**
| IP Address | DNS Hostname | DNS Short Name |
|------------|--------------|----------------|

**Sheet 3: Name Mismatches**
| IP Address | SQL Hostname | DNS Hostname | SQL Short Name | DNS Short Name |
|------------|--------------|--------------|----------------|----------------|

**Sheet 4: Summary**
| Metric | Count |
|--------|-------|
| Total SQL Records | N |
| Total DNS Records | N |
| Missing from DNS | N |
| Missing from SQL | N |
| Name Mismatches | N |
| Perfect Matches | N |

**Key Behaviors**:
- Uses openpyxl for XLSX generation
- Applies formatting (headers bold, auto-column width)
- Generates filename using YYYYMMDD-HH-MM format
- Handles file write errors gracefully

### Logger

**Purpose**: Provide centralized logging functionality

**Interface**:
```python
class ApplicationLogger:
    def __init__(self, log_level: str)
    def setup_logging() -> logging.Logger
    def get_log_filename() -> str
```

**Key Behaviors**:
- Creates log files with YYYYMMDD-HH-MM format
- Logs to both file and console
- Uses ASCII characters only (no Unicode box-drawing)
- Includes timestamp, level, and component name in each log entry

## Data Models

### Core Data Structures

```python
@dataclass
class SQLConfig:
    server: str
    database: str
    table: str
    username: str
    password: str
    timeout: int = 30
    port: int = 1433

@dataclass
class DNSConfig:
    server: str
    timeout: int = 5
    retries: int = 3

@dataclass
class OutputConfig:
    output_directory: str = "./reports"
    include_summary: bool = True
    log_level: str = "INFO"
```

### Data Flow

```mermaid
sequenceDiagram
    participant Main
    participant Config
    participant SQL
    participant DNS
    participant Compare
    participant Report
    
    Main->>Config: Load configuration
    Config-->>Main: Configuration objects
    Main->>SQL: Retrieve host records
    SQL-->>Main: List[HostRecord]
    Main->>DNS: Query PTR for all IPs
    DNS-->>Main: Dict[IP, Hostname]
    Main->>Compare: Compare records
    Compare-->>Main: ComparisonResults
    Main->>Report: Generate XLSX
    Report-->>Main: Success/Failure
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property Reflection

After analyzing all acceptance criteria, I've identified several areas where properties can be consolidated:

**Configuration Reading (1.1, 2.1, 6.1)**: These all test configuration reading and can be combined into one comprehensive property about configuration parsing.

**Error Handling and Logging (1.3, 1.5, 2.5, 6.5, 8.2, 8.5, 9.4)**: Multiple properties test error logging. These can be consolidated into properties about error handling patterns.

**IP-based Comparison (3.1, 3.5)**: Both test uniqueness and completeness of IP processing, can be combined.

**Short Name Extraction (2.4, 4.1, 4.4)**: All test the same extraction logic, can be combined into one property.

**Validation (9.1, 9.2, 9.3)**: All test validation of input data, can be combined into comprehensive validation properties.

### Correctness Properties

Property 1: Configuration parameter parsing
*For any* valid .ini configuration file containing SQL, DNS, and output parameters, the Configuration_Manager should successfully parse and return all specified parameters with correct types and values.
**Validates: Requirements 1.1, 2.1, 6.1**

Property 2: Short name extraction from FQDN
*For any* fully qualified domain name (FQDN), extracting the short name should return the substring before the first dot character, converted to lowercase.
**Validates: Requirements 2.4, 4.1, 4.4**

Property 3: Individual DNS query failures don't stop batch processing
*For any* batch of IP addresses where some queries fail, the DNS Query Engine should continue processing all remaining IPs and return results for successful queries.
**Validates: Requirements 2.3**

Property 4: IP addresses are unique keys in comparison
*For any* set of SQL and DNS records, each IP address should appear at most once in each result category (missing from DNS, missing from SQL, name mismatch, or match).
**Validates: Requirements 3.1, 3.5**

Property 5: Missing from DNS detection
*For any* IP address that exists in SQL records but not in DNS records, the Comparison Engine should flag it as "Missing from DNS".
**Validates: Requirements 3.2**

Property 6: Missing from SQL detection
*For any* IP address that exists in DNS records but not in SQL records, the Comparison Engine should flag it as "Missing from SQL".
**Validates: Requirements 3.3**

Property 7: Short name comparison for matching IPs
*For any* IP address that exists in both SQL and DNS records, the Comparison Engine should extract and compare short names from both sources.
**Validates: Requirements 3.4, 4.1**

Property 8: Name mismatch detection
*For any* IP address with different short names in SQL and DNS (after case-insensitive comparison), the Comparison Engine should flag it as "Name Mismatch".
**Validates: Requirements 4.2**

Property 9: Case-insensitive name comparison
*For any* two short names that differ only in case (e.g., "HOST" vs "host"), the comparison should treat them as equal.
**Validates: Requirements 4.3**

Property 10: Filename format for outputs
*For any* timestamp, generated filenames (logs and reports) should follow the format YYYYMMDD-HH-MM where HH is in 24-hour format (00-23).
**Validates: Requirements 5.2, 8.1**

Property 11: Summary statistics accuracy
*For any* comparison results, the summary statistics should accurately reflect the counts: total SQL records, total DNS records, missing from DNS, missing from SQL, name mismatches, and perfect matches, where the sum of all categories equals the union of both record sets.
**Validates: Requirements 5.5**

Property 12: Configuration validation before connection
*For any* configuration with missing required parameters or invalid formats, the Configuration_Manager should detect the issue and raise an error before attempting any connections.
**Validates: Requirements 6.5, 6.6, 6.7**

Property 13: Error logging completeness
*For any* error that occurs during execution, the application should log the error with timestamp, component name, and error message before taking recovery action or terminating.
**Validates: Requirements 1.3, 1.5, 8.2, 8.5**

Property 14: IP address format validation
*For any* string, the IP validation should accept valid IPv4 addresses (four octets 0-255 separated by dots) and reject all other formats.
**Validates: Requirements 9.3**

Property 15: Invalid IP handling
*For any* invalid IP address encountered during processing, the Comparison Engine should log the invalid value and skip the record without terminating the application.
**Validates: Requirements 9.4**

Property 16: Null and empty value validation
*For any* record with null or empty IP address or hostname fields, the validation should detect and handle the invalid data appropriately (skip or flag).
**Validates: Requirements 9.1, 9.2**

Property 17: Special character handling in hostnames
*For any* hostname containing special characters (hyphens, underscores, numbers), the Comparison Engine should process it without errors or data corruption.
**Validates: Requirements 9.5**

## Error Handling

### Error Categories

**Configuration Errors**:
- Missing .ini file → Create default configuration
- Missing required parameters → Log error and terminate
- Invalid parameter formats → Log error and terminate

**Connection Errors**:
- SQL connection failure → Log error with connection details and terminate
- DNS server unreachable → Log error and terminate

**Query Errors**:
- SQL query execution failure → Log error and terminate
- Individual DNS PTR query failure → Log warning and continue with remaining queries

**Data Validation Errors**:
- Invalid IP address format → Log warning, skip record, continue processing
- Null or empty required fields → Log warning, skip record, continue processing

**File I/O Errors**:
- Cannot create log file → Print to console and terminate
- Cannot write XLSX report → Log error and terminate

### Error Handling Strategy

1. **Fail Fast for Critical Errors**: Configuration and connection errors terminate immediately
2. **Graceful Degradation for Data Errors**: Invalid individual records are skipped with warnings
3. **Comprehensive Logging**: All errors logged with context before termination or recovery
4. **User-Friendly Messages**: Error messages include actionable information for troubleshooting

## Testing Strategy

### Dual Testing Approach

The application will use both unit tests and property-based tests for comprehensive coverage:

**Unit Tests**: Focus on specific examples, edge cases, and integration points
- Configuration file parsing with specific valid and invalid examples
- SQL query construction and execution
- DNS PTR query formatting
- XLSX report structure and formatting
- Specific error scenarios (connection failures, file write errors)

**Property-Based Tests**: Verify universal properties across randomized inputs
- Configuration parsing with randomly generated valid .ini files
- Short name extraction with random FQDNs
- Comparison logic with random sets of SQL and DNS records
- IP validation with random valid and invalid IP strings
- Filename generation with random timestamps
- Summary statistics with random comparison results

### Property-Based Testing Configuration

**Library**: Use Hypothesis for Python property-based testing

**Test Configuration**:
- Minimum 100 iterations per property test
- Each test tagged with: **Feature: dns-qualys-comparison, Property N: [property text]**
- Custom generators for IP addresses, hostnames, FQDNs, and configuration files

**Example Property Test Structure**:
```python
from hypothesis import given, strategies as st

@given(st.lists(st.ip_addresses(v=4).map(str)))
def test_property_4_unique_ips(ip_list):
    """
    Feature: dns-qualys-comparison, Property 4: IP addresses are unique keys
    
    For any set of SQL and DNS records, each IP address should appear 
    at most once in each result category.
    """
    # Test implementation
    pass
```

### Testing Constraints

**Real Queries Only**: All tests must use real SQL and DNS queries, no mocks
- Use test database with known data for SQL tests
- Use test DNS server or public DNS for PTR query tests
- Property tests should use real connections with generated test data

**Test Data Management**:
- Create test SQL database with controlled data sets
- Use IP ranges that have known PTR records for DNS tests
- Clean up test data after test execution

### Test Coverage Goals

- 100% coverage of comparison logic
- All error handling paths tested
- All configuration validation rules tested
- All data validation rules tested
- Integration tests for end-to-end workflows

## Implementation Notes

### Library Dependencies

**Required Libraries**:
- `pyodbc`: SQL Server database connectivity
- `dnspython`: DNS query functionality
- `openpyxl`: XLSX file generation
- `hypothesis`: Property-based testing
- `pytest`: Unit testing framework

### Windows-Specific Considerations

**Console Encoding**: Use ASCII characters only in logging to avoid cp1252 encoding errors
- Replace Unicode box-drawing characters with ASCII equivalents
- Use [OK] and [FAIL] instead of ✓ and ✗

**File Paths**: Use `os.path.join()` or `pathlib.Path` for cross-platform compatibility

**Executable Packaging**: Use PyInstaller for Windows executable creation
- Clear Python cache before building to avoid packaging old .pyc files
- Include all .ini files and supporting files in distribution

### Performance Considerations

**DNS Query Optimization**:
- Implement batch querying with concurrent requests
- Use connection pooling for DNS queries
- Implement timeout and retry logic to prevent hanging

**SQL Query Optimization**:
- Use indexed queries on IP_Address field
- Retrieve only necessary columns
- Use connection pooling for multiple queries

**Memory Management**:
- Process records in batches if dataset is very large
- Stream XLSX writing for large result sets

### Security Considerations

**Credential Management**:
- Store SQL credentials in .ini file (not in code)
- Recommend using Windows authentication where possible
- Log connection attempts but never log passwords

**Input Validation**:
- Validate all IP addresses before use
- Sanitize hostnames before logging
- Validate file paths before writing

## Version Management

**Initial Version**: 0.0.1

**Version Format**: MAJOR.MINOR.PATCH[LETTER]

**Build Types**:
- Automatic builds: Increment letter suffix (0.0.1a, 0.0.1b)
- User builds: Remove letter, increment PATCH (0.0.2)

**Metadata**:
- Author: Mark Oldham
- Compile date: Included in executable metadata
- Version number: Displayed in help and about information
