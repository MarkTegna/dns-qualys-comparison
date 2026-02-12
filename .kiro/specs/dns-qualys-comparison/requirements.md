# Requirements Document

## Introduction

The DNS-Qualys Comparison Application is a Windows-based tool that compares host records between a Qualys SQL database and DNS PTR records to identify discrepancies. The application uses IP addresses as the primary key for comparison and reports hosts that are missing from either source or have mismatched short names.

## Glossary

- **SQL_Database**: The Qualys SQL database hosted on server awe-sql02-pd, database hqdsQualysApp, table AssetHost_HOST
- **DNS_Server**: The DNS server at 192.168.168.55 that provides PTR records
- **IP_Address**: The unique identifier used to match records between SQL_Database and DNS_Server
- **Short_Name**: The hostname portion of a fully qualified domain name (FQDN) before the first dot
- **PTR_Record**: DNS pointer record that maps an IP address to a hostname
- **Comparison_Engine**: The component that performs the comparison logic between SQL_Database and DNS_Server records
- **Report_Generator**: The component that creates XLSX output files with comparison results
- **Configuration_Manager**: The component that reads and validates settings from .ini files

## Requirements

### Requirement 1: SQL Database Connection

**User Story:** As a system administrator, I want to connect to the Qualys SQL database, so that I can retrieve host records for comparison.

#### Acceptance Criteria

1. THE Configuration_Manager SHALL read SQL connection parameters from the .ini configuration file
2. WHEN connecting to SQL_Database, THE Comparison_Engine SHALL use server "awe-sql02-pd", database "hqdsQualysApp", and table "AssetHost_HOST"
3. WHEN the SQL connection fails, THE Comparison_Engine SHALL log the error with connection details and terminate gracefully
4. THE Comparison_Engine SHALL retrieve IP_Address and hostname fields from the AssetHost_HOST table
5. WHEN SQL query execution fails, THE Comparison_Engine SHALL log the error and terminate gracefully

### Requirement 2: DNS PTR Record Retrieval

**User Story:** As a system administrator, I want to query DNS PTR records, so that I can retrieve hostname mappings for IP addresses.

#### Acceptance Criteria

1. THE Configuration_Manager SHALL read DNS_Server address from the .ini configuration file
2. WHEN querying DNS_Server, THE Comparison_Engine SHALL use server address 192.168.168.55
3. WHEN a PTR_Record query fails for a specific IP_Address, THE Comparison_Engine SHALL log the failure and continue processing remaining records
4. THE Comparison_Engine SHALL extract Short_Name from PTR_Record responses
5. WHEN DNS_Server is unreachable, THE Comparison_Engine SHALL log the error and terminate gracefully

### Requirement 3: IP Address-Based Comparison

**User Story:** As a system administrator, I want to compare records using IP addresses as keys, so that I can identify matching and non-matching hosts between both sources.

#### Acceptance Criteria

1. THE Comparison_Engine SHALL use IP_Address as the unique key for matching records between SQL_Database and DNS_Server
2. WHEN an IP_Address exists in SQL_Database but not in DNS_Server, THE Comparison_Engine SHALL flag it as "Missing from DNS"
3. WHEN an IP_Address exists in DNS_Server but not in SQL_Database, THE Comparison_Engine SHALL flag it as "Missing from SQL"
4. WHEN an IP_Address exists in both sources, THE Comparison_Engine SHALL compare the Short_Name values
5. THE Comparison_Engine SHALL process all IP_Address records from both sources without duplication

### Requirement 4: Short Name Discrepancy Detection

**User Story:** As a system administrator, I want to identify hosts where short names do not match, so that I can correct naming inconsistencies.

#### Acceptance Criteria

1. WHEN an IP_Address exists in both SQL_Database and DNS_Server, THE Comparison_Engine SHALL extract Short_Name from both sources
2. WHEN Short_Name values differ for the same IP_Address, THE Comparison_Engine SHALL flag it as "Name Mismatch"
3. THE Comparison_Engine SHALL perform case-insensitive comparison of Short_Name values
4. WHEN extracting Short_Name from FQDN, THE Comparison_Engine SHALL use the substring before the first dot character
5. THE Comparison_Engine SHALL handle empty or null Short_Name values by flagging them as "Invalid Name"

### Requirement 5: XLSX Report Generation

**User Story:** As a system administrator, I want comparison results in an XLSX file, so that I can review and share findings with my team.

#### Acceptance Criteria

1. THE Report_Generator SHALL create output files in XLSX format
2. THE Report_Generator SHALL use filename format YYYYMMDD-HH-MM where HH is in 24-hour format
3. THE Report_Generator SHALL include columns for IP_Address, SQL hostname, DNS hostname, Short_Name comparison status, and discrepancy type
4. WHEN writing the XLSX file fails, THE Report_Generator SHALL log the error with file path details
5. THE Report_Generator SHALL include summary statistics showing total records processed, missing from SQL count, missing from DNS count, and name mismatch count

### Requirement 6: Configuration Management

**User Story:** As a system administrator, I want all configurable options in .ini files, so that I can modify settings without changing code.

#### Acceptance Criteria

1. THE Configuration_Manager SHALL read all connection parameters from .ini configuration files
2. THE Configuration_Manager SHALL include default values for all required configuration options
3. THE Configuration_Manager SHALL include commented non-default options in auto-created .ini files
4. WHEN the .ini file is missing, THE Configuration_Manager SHALL create it with default and commented options
5. WHEN a required configuration parameter is missing, THE Configuration_Manager SHALL log the error and terminate gracefully
6. THE Configuration_Manager SHALL validate SQL_Database connection parameters before attempting connection
7. THE Configuration_Manager SHALL validate DNS_Server address format before attempting queries

### Requirement 7: Windows Executable Distribution

**User Story:** As a system administrator, I want a standalone Windows executable, so that I can run the application without installing Python.

#### Acceptance Criteria

1. THE application SHALL be packaged as a Windows executable including all supporting files
2. THE application SHALL include version number and compile date in the executable metadata
3. THE application SHALL include author information "Mark Oldham" in the executable metadata
4. WHEN distributed, THE application SHALL be packaged in a zip file with version number in the filename
5. THE executable SHALL run on Windows platform without requiring Python installation

### Requirement 8: Logging and Error Handling

**User Story:** As a system administrator, I want detailed logging, so that I can troubleshoot issues when they occur.

#### Acceptance Criteria

1. THE application SHALL create log files using filename format YYYYMMDD-HH-MM where HH is in 24-hour format
2. WHEN errors occur, THE application SHALL log error details including timestamp, component name, and error message
3. THE application SHALL log connection attempts to SQL_Database and DNS_Server
4. THE application SHALL log summary statistics upon completion
5. WHEN the application terminates due to error, THE application SHALL log the termination reason before exiting

### Requirement 9: Data Validation

**User Story:** As a system administrator, I want data validation, so that invalid records do not cause application failures.

#### Acceptance Criteria

1. WHEN retrieving records from SQL_Database, THE Comparison_Engine SHALL validate that IP_Address fields are not null or empty
2. WHEN retrieving PTR_Record responses, THE Comparison_Engine SHALL validate that hostnames are not null or empty
3. THE Comparison_Engine SHALL validate IP_Address format using standard IPv4 validation rules
4. WHEN an invalid IP_Address is encountered, THE Comparison_Engine SHALL log the invalid value and skip the record
5. THE Comparison_Engine SHALL handle special characters in hostnames without causing errors
