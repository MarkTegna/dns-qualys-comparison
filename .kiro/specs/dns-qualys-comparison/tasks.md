# Implementation Plan: DNS-Qualys Comparison Application

## Overview

This implementation plan breaks down the DNS-Qualys comparison application into discrete coding tasks. The approach follows a bottom-up strategy: build core utilities first, then data retrieval components, comparison logic, reporting, and finally wire everything together. Each task includes property-based tests to validate correctness properties from the design document.

## Tasks

- [ ] 1. Set up project structure and configuration management
  - [x] 1.1 Create project directory structure and version metadata
    - Create `src/` directory for source code
    - Create `tests/` directory for test files
    - Create `__version__.py` with version "0.0.1", author "Mark Oldham", and compile date
    - Create `__init__.py` files in all package directories
    - _Requirements: 7.2, 7.3_

  - [x] 1.2 Implement Configuration Manager with .ini file handling
    - Create `src/config_manager.py` with ConfigurationManager class
    - Implement methods: `__init__`, `load_config`, `get_sql_config`, `get_dns_config`, `get_output_config`, `create_default_config`
    - Define dataclasses: SQLConfig, DNSConfig, OutputConfig
    - Implement .ini file parsing using configparser
    - Implement default .ini file creation with all options (defaults and commented non-defaults)
    - _Requirements: 6.1, 6.2, 6.3, 6.4_

  - [ ]* 1.3 Write property test for configuration parsing
    - **Property 1: Configuration parameter parsing**
    - **Validates: Requirements 1.1, 2.1, 6.1**

  - [x] 1.4 Implement configuration validation
    - Add validation methods to ConfigurationManager
    - Validate SQL connection parameters (server, database, table not empty)
    - Validate DNS server IP address format
    - Raise ConfigurationError for missing or invalid parameters
    - _Requirements: 6.5, 6.6, 6.7_

  - [ ]* 1.5 Write property test for configuration validation
    - **Property 12: Configuration validation before connection**
    - **Validates: Requirements 6.5, 6.6, 6.7**

- [ ] 2. Implement logging infrastructure
  - [x] 2.1 Create application logger with file and console output
    - Create `src/logger.py` with ApplicationLogger class
    - Implement filename generation using YYYYMMDD-HH-MM format (24-hour)
    - Configure logging to both file and console
    - Use ASCII characters only (no Unicode box-drawing)
    - Include timestamp, level, and component name in log format
    - _Requirements: 8.1, 8.2_

  - [ ]* 2.2 Write property test for filename format
    - **Property 10: Filename format for outputs**
    - **Validates: Requirements 5.2, 8.1**

  - [x] 2.3 Implement error logging with context
    - Add helper methods for logging errors with component context
    - Ensure all error logs include timestamp, component name, and error message
    - _Requirements: 8.2, 8.5_

  - [ ]* 2.4 Write property test for error logging completeness
    - **Property 13: Error logging completeness**
    - **Validates: Requirements 1.3, 1.5, 8.2, 8.5**

- [ ] 3. Implement data validation utilities
  - [x] 3.1 Create IP address validation module
    - Create `src/validators.py` with IP validation functions
    - Implement `validate_ipv4(ip_string)` using regex or ipaddress module
    - Accept valid IPv4 addresses (four octets 0-255 separated by dots)
    - Reject invalid formats
    - _Requirements: 9.3_

  - [ ]* 3.2 Write property test for IP validation
    - **Property 14: IP address format validation**
    - **Validates: Requirements 9.3**

  - [x] 3.3 Implement hostname validation and special character handling
    - Add `validate_hostname(hostname)` function
    - Handle special characters (hyphens, underscores, numbers) without errors
    - Check for null or empty values
    - _Requirements: 9.1, 9.2, 9.5_

  - [ ]* 3.4 Write property test for null and empty value validation
    - **Property 16: Null and empty value validation**
    - **Validates: Requirements 9.1, 9.2**

  - [ ]* 3.5 Write property test for special character handling
    - **Property 17: Special character handling in hostnames**
    - **Validates: Requirements 9.5**

- [ ] 4. Implement SQL data retrieval
  - [x] 4.1 Create SQL Data Retriever with connection handling
    - Create `src/sql_retriever.py` with SQLDataRetriever class
    - Implement `__init__`, `connect`, `disconnect` methods
    - Use pyodbc for SQL Server connectivity
    - Log connection attempts and failures
    - Handle connection errors gracefully (log and raise)
    - _Requirements: 1.2, 1.3_

  - [x] 4.2 Implement host record retrieval with validation
    - Create HostRecord dataclass with fields: ip_address, hostname, fqdn
    - Implement `retrieve_hosts()` method with SQL query
    - Query: SELECT DISTINCT IP_ADDRESS, HOSTNAME, FQDN FROM AssetHost_HOST WHERE IP_ADDRESS IS NOT NULL
    - Validate IP addresses using validators module
    - Skip invalid records with warning logs
    - Add `get_short_name()` method to HostRecord
    - _Requirements: 1.4, 9.1, 9.4_

  - [ ]* 4.3 Write property test for invalid IP handling
    - **Property 15: Invalid IP handling**
    - **Validates: Requirements 9.4**

  - [x] 4.4 Write unit tests for SQL retriever
    - Test connection with valid credentials
    - Test connection failure handling
    - Test query execution with test database
    - Test record validation and skipping
    - _Requirements: 1.2, 1.3, 1.4_

- [ ] 5. Implement DNS query engine
  - [x] 5.1 Create DNS Query Engine with PTR lookup
    - Create `src/dns_query.py` with DNSQueryEngine class
    - Implement `__init__`, `query_ptr`, `query_ptr_batch` methods
    - Use dnspython for DNS queries
    - Convert IP to reverse DNS format (e.g., 1.2.3.4 -> 4.3.2.1.in-addr.arpa)
    - Query PTR records and extract hostname
    - Implement timeout and retry logic
    - _Requirements: 2.2, 2.4_

  - [x] 5.2 Implement batch query with individual failure handling
    - Implement `query_ptr_batch` to process multiple IPs
    - Handle individual query failures without stopping batch
    - Log failures as warnings and continue
    - Return dict mapping IP to hostname (or None for failures)
    - _Requirements: 2.3_

  - [ ]* 5.3 Write property test for batch query resilience
    - **Property 3: Individual DNS query failures don't stop batch processing**
    - **Validates: Requirements 2.3**

  - [x] 5.4 Implement short name extraction
    - Add helper function `extract_short_name(fqdn)` to dns_query module
    - Extract substring before first dot
    - Convert to lowercase
    - Handle empty/null FQDNs
    - _Requirements: 2.4, 4.4_

  - [ ]* 5.5 Write property test for short name extraction
    - **Property 2: Short name extraction from FQDN**
    - **Validates: Requirements 2.4, 4.1, 4.4**

  - [x] 5.6 Write unit tests for DNS query engine
    - Test PTR query with known IP addresses
    - Test batch query with mixed success/failure
    - Test short name extraction with various FQDNs
    - Test error handling for unreachable DNS server
    - _Requirements: 2.2, 2.3, 2.4, 2.5_

- [x] 6. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Implement comparison engine
  - [x] 7.1 Create comparison data models
    - Create `src/comparison.py` with dataclasses
    - Define ComparisonResults with fields: missing_from_dns, missing_from_sql, name_mismatches, matches
    - Define DiscrepancyRecord with fields: ip_address, sql_hostname, dns_hostname, discrepancy_type
    - Define MatchRecord with fields: ip_address, hostname
    - _Requirements: 3.1, 3.2, 3.3, 4.2_

  - [x] 7.2 Implement comparison logic for missing records
    - Create ComparisonEngine class with `compare` method
    - Create sets of IP addresses from SQL and DNS records
    - Identify IPs only in SQL (missing from DNS)
    - Identify IPs only in DNS (missing from SQL)
    - Create DiscrepancyRecord objects for missing records
    - _Requirements: 3.2, 3.3_

  - [ ]* 7.3 Write property test for missing from DNS detection
    - **Property 5: Missing from DNS detection**
    - **Validates: Requirements 3.2**

  - [ ]* 7.4 Write property test for missing from SQL detection
    - **Property 6: Missing from SQL detection**
    - **Validates: Requirements 3.3**

  - [x] 7.5 Implement short name comparison for matching IPs
    - For IPs in both sources, extract short names
    - Compare short names case-insensitively
    - Flag mismatches as "Name Mismatch"
    - Flag matches as perfect matches
    - _Requirements: 3.4, 4.1, 4.2, 4.3_

  - [ ]* 7.6 Write property test for short name comparison
    - **Property 7: Short name comparison for matching IPs**
    - **Validates: Requirements 3.4, 4.1**

  - [ ]* 7.7 Write property test for name mismatch detection
    - **Property 8: Name mismatch detection**
    - **Validates: Requirements 4.2**

  - [ ]* 7.8 Write property test for case-insensitive comparison
    - **Property 9: Case-insensitive name comparison**
    - **Validates: Requirements 4.3**

  - [x] 7.9 Ensure IP uniqueness in results
    - Verify each IP appears in exactly one result category
    - Add validation to prevent duplicate IPs across categories
    - _Requirements: 3.1, 3.5_

  - [ ]* 7.10 Write property test for IP uniqueness
    - **Property 4: IP addresses are unique keys in comparison**
    - **Validates: Requirements 3.1, 3.5**

  - [x] 7.11 Write unit tests for comparison engine
    - Test with known SQL and DNS record sets
    - Test edge cases (empty sets, all missing, all matching)
    - Test name mismatch detection with specific examples
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 4.2_

- [ ] 8. Implement report generator
  - [x] 8.1 Create XLSX report generator with multiple sheets
    - Create `src/report_generator.py` with ReportGenerator class
    - Implement `generate_report(results, output_path)` method
    - Use openpyxl for XLSX generation
    - Create four sheets: "Missing from DNS", "Missing from SQL", "Name Mismatches", "Summary"
    - _Requirements: 5.1, 5.3_

  - [x] 8.2 Implement sheet formatting and data writing
    - Write "Missing from DNS" sheet with columns: IP Address, SQL Hostname, SQL Short Name
    - Write "Missing from SQL" sheet with columns: IP Address, DNS Hostname, DNS Short Name
    - Write "Name Mismatches" sheet with columns: IP Address, SQL Hostname, DNS Hostname, SQL Short Name, DNS Short Name
    - Apply formatting: bold headers, auto-column width
    - _Requirements: 5.3_

  - [x] 8.3 Implement summary statistics sheet
    - Calculate totals: SQL records, DNS records, missing from DNS, missing from SQL, name mismatches, perfect matches
    - Write summary sheet with two columns: Metric and Count
    - Verify sum of categories equals union of both record sets
    - _Requirements: 5.5_

  - [ ]* 8.4 Write property test for summary statistics accuracy
    - **Property 11: Summary statistics accuracy**
    - **Validates: Requirements 5.5**

  - [x] 8.5 Implement filename generation and error handling
    - Implement `get_output_filename()` using YYYYMMDD-HH-MM format
    - Handle file write errors with logging
    - _Requirements: 5.2, 5.4_

  - [x] 8.6 Write unit tests for report generator
    - Test XLSX file creation with sample comparison results
    - Test sheet structure and column headers
    - Test summary statistics calculation
    - Test filename format
    - Test error handling for write failures
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

- [x] 9. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Implement main application and integration
  - [x] 10.1 Create main application entry point
    - Create `src/main.py` with main() function
    - Implement command-line argument parsing (optional config file path)
    - Initialize logger as first step
    - Load and validate configuration
    - Handle configuration errors with logging and graceful exit
    - _Requirements: 6.4, 6.5, 8.1_

  - [x] 10.2 Wire together SQL retrieval and DNS queries
    - Initialize SQLDataRetriever with SQL config
    - Connect to SQL database and retrieve host records
    - Log connection attempts and record counts
    - Extract IP addresses from SQL records
    - Initialize DNSQueryEngine with DNS config
    - Query PTR records for all IPs in batch
    - Log DNS query progress and results
    - _Requirements: 1.2, 1.4, 2.2, 8.3_

  - [x] 10.3 Wire together comparison and reporting
    - Initialize ComparisonEngine
    - Perform comparison between SQL and DNS records
    - Log comparison results summary
    - Initialize ReportGenerator
    - Generate XLSX report with timestamp filename
    - Log report generation success or failure
    - _Requirements: 3.1, 5.1, 5.2, 8.4_

  - [x] 10.4 Implement comprehensive error handling
    - Wrap all operations in try-except blocks
    - Log all errors with context before termination
    - Ensure graceful shutdown on errors
    - Log termination reason before exit
    - _Requirements: 1.3, 1.5, 2.5, 8.5_

  - [ ]* 10.5 Write integration tests for end-to-end workflow
    - Test complete workflow with test database and DNS server
    - Test error handling at each stage
    - Test log file creation and content
    - Test report file creation and content
    - _Requirements: 1.2, 2.2, 3.1, 5.1, 8.1_

- [ ] 11. Create build and distribution infrastructure
  - [x] 11.1 Create build scripts and version management
    - Create `build_executable.py` for PyInstaller packaging
    - Create `increment_build.py` for version management (automatic and user builds)
    - Create `clear_python_cache.ps1` for cache clearing
    - Ensure build process: clear cache, build exe, create zip with version number
    - _Requirements: 7.1, 7.4_

  - [x] 11.2 Create default configuration file template
    - Create `config.ini.template` with all options
    - Include default values for required options
    - Include commented non-default options
    - Document each configuration parameter
    - _Requirements: 6.2, 6.3_

  - [x] 11.3 Create documentation files
    - Create `README.md` with usage instructions, author, version
    - Create `CHANGELOG.md` for version history
    - Include author "Mark Oldham" in all documentation
    - Include version number and compile date in help output
    - _Requirements: 7.2, 7.3_

  - [x] 11.4 Write unit tests for build metadata
    - Test version number format in __version__.py
    - Test author information presence
    - Test compile date format
    - _Requirements: 7.2, 7.3_

- [x] 12. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property tests validate universal correctness properties with minimum 100 iterations
- Unit tests validate specific examples and edge cases
- All tests must use real SQL and DNS queries (no mocks)
- Clear Python cache before building executables to avoid packaging old .pyc files
- Use ASCII characters only in logging to avoid Windows cp1252 encoding errors
