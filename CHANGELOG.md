# Changelog

All notable changes to the DNS-Qualys Comparison Application will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

**Author:** Mark Oldham

## Version Format

Versions follow the format: `MAJOR.MINOR.PATCH[LETTER]`

- **MAJOR**: Incremented for incompatible API changes or major feature releases
- **MINOR**: Incremented for new functionality in a backwards-compatible manner
- **PATCH**: Incremented for backwards-compatible bug fixes
- **LETTER**: Optional suffix (a, b, c, etc.) for automatic development builds

## [Unreleased]

### Planned Features
- Enhanced error reporting with suggested fixes
- Support for multiple DNS servers
- Export to additional formats (CSV, JSON)
- Scheduled execution support
- Email notification of discrepancies

## [0.0.9] - 2026-02-11

### Fixed
- **Critical Bug**: Fixed incorrect "Missing from DNS" results for IPs with valid PTR records
  - Root cause: PTR records in parent zones or zones not discoverable via `dnscmd /EnumZones` were not being collected
  - Example: IP 10.46.4.11 has valid PTR record (WPMT-BCCS01.tgna.tegna.com) but was reported as missing
  - Zone 4.46.10.in-addr.arpa doesn't exist; PTR is in parent zone 46.10.in-addr.arpa which returns NOTAUTH on transfer

### Added
- **Hybrid PTR Collection**: New `collect_ptr_records_hybrid()` method in DNSQueryEngine
  - Combines zone transfers (existing behavior) with direct PTR queries (fallback)
  - First attempts zone transfers from all discovered zones
  - Then performs direct PTR queries for SQL IPs not found in zone transfers
  - Only reports as "Missing from DNS" if both zone transfer AND direct query fail
- Comprehensive logging for hybrid collection process:
  - Logs total SQL IPs to process
  - Logs zone transfer results count
  - Logs unfound IPs requiring direct queries
  - Logs direct query progress (every 10 queries)
  - Logs final summary with resolved/unresolved counts

### Changed
- Main application now uses hybrid collection instead of zone-only collection
- Updated log messages to reflect hybrid approach
- Pass SQL IP addresses to hybrid collection method for targeted queries

### Technical Details
- Maintains backward compatibility: existing `collect_all_ptr_records()` method unchanged
- Reuses existing `query_ptr()` method for direct queries
- Graceful error handling: partial results returned on failures
- No unhandled exceptions that would terminate application
- Efficient: zone transfers performed first to minimize direct query count
- Sequential direct queries to avoid overwhelming DNS server

### Testing
- All existing tests pass (25 tests in test_dns_query.py)
- Backward compatibility verified
- Integration with ComparisonEngine requires no changes

## [0.0.1] - 2025-01-01

### Added
- Initial release of DNS-Qualys Comparison Application
- SQL database connection to Qualys (awe-sql02-pd, hqdsQualysApp database)
- DNS PTR record querying from DNS server (192.168.168.55)
- IP address-based comparison between SQL and DNS records
- Detection of hosts missing from DNS
- Detection of hosts missing from SQL
- Detection of short name mismatches between sources
- XLSX report generation with four sheets:
  - Missing from DNS
  - Missing from SQL
  - Name Mismatches
  - Summary statistics
- Configuration management via .ini files
- Automatic .ini file creation with defaults and commented options
- Comprehensive logging with timestamp-based filenames (YYYYMMDD-HH-MM format)
- Data validation for IP addresses and hostnames
- Graceful error handling with detailed logging
- Command-line argument support for custom configuration files
- Windows executable packaging with PyInstaller
- Version management scripts (automatic and user builds)
- Python cache clearing script for clean builds
- Configuration file template with documentation
- Comprehensive test suite:
  - Unit tests for all components
  - Property-based tests for correctness validation
  - Integration tests for end-to-end workflows

### Technical Details
- Python 3.8+ compatibility
- Uses pyodbc for SQL Server connectivity
- Uses dnspython for DNS queries
- Uses openpyxl for XLSX generation
- ASCII-only logging to avoid Windows cp1252 encoding issues
- Case-insensitive short name comparison
- Batch DNS query processing with individual failure handling
- IPv4 address validation
- Special character handling in hostnames

### Configuration
- SQL Server connection parameters (server, database, table, credentials)
- DNS server configuration (server, timeout, retries)
- Output settings (directory, summary inclusion, log level)
- All configurable options available in .ini file
- Default values for all required parameters
- Optional parameters available as commented options

### Documentation
- README.md with installation and usage instructions
- CHANGELOG.md for version history tracking
- config.ini.template with detailed parameter documentation
- Inline code documentation and comments
- Author and version information in all documentation

### Build System
- PyInstaller-based executable creation
- Automatic version incrementing (letter suffix)
- User build version incrementing (PATCH version)
- Distribution ZIP creation with version number in filename
- Python cache clearing before builds
- Build metadata inclusion (version, author, compile date)

---

## Version History Notes

### Version Numbering Rules

**Automatic Builds** (Development/Testing):
- Increment letter suffix only (e.g., 0.0.1 → 0.0.1a → 0.0.1b)
- Never create distribution artifacts
- Never push to GitHub
- Used for development and troubleshooting

**User Builds** (Releases):
- Remove letter suffix and increment PATCH (e.g., 0.0.1c → 0.0.2)
- Create distribution artifacts (exe + zip)
- Push to GitHub only when explicitly instructed
- Used for final testing and releases

**MINOR Version Increments**:
- Increment only when explicitly instructed
- Add new features in backwards-compatible manner
- Reset PATCH to 0

**MAJOR Version Increments**:
- Increment only when explicitly instructed
- Breaking changes or major feature releases
- Reset MINOR and PATCH to 0

### Changelog Maintenance

This changelog is updated:
- On user instruction
- During user builds (PATCH increments)
- For MINOR and MAJOR version releases
- When significant features or fixes are added

Automatic builds (letter suffix increments) do not update this changelog.

---

[Unreleased]: https://github.com/MarkTegna/dns-qualys-comparison/compare/v0.0.1...HEAD
[0.0.1]: https://github.com/MarkTegna/dns-qualys-comparison/releases/tag/v0.0.1
