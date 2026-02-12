# DNS-Qualys Comparison Application

A Windows-based tool that compares host records between a Qualys SQL database and DNS PTR records to identify discrepancies.

**Author:** Mark Oldham  
**Version:** 0.0.1  
**Compile Date:** 2025-01-01

## Overview

The DNS-Qualys Comparison Application performs bidirectional comparison between Qualys SQL database host records and DNS PTR records using IP addresses as the primary key. The application identifies hosts that are missing from either source or have mismatched short names, and generates detailed XLSX reports with the findings.

## Features

- Connects to Qualys SQL database (awe-sql02-pd) to retrieve host records
- Queries DNS server (192.168.168.55) for PTR records
- Performs IP address-based comparison between both sources
- Detects missing hosts and short name mismatches
- Generates comprehensive XLSX reports with multiple sheets
- Provides detailed logging for troubleshooting
- Configurable via .ini files
- Standalone Windows executable (no Python installation required)

## Installation

### Using the Executable (Recommended)

1. Download the latest release ZIP file (e.g., `dns-qualys-comparison-0.0.1.zip`)
2. Extract the ZIP file to your desired location
3. The executable is ready to run - no installation required

### From Source

1. Clone the repository:
   ```
   git clone https://github.com/MarkTegna/dns-qualys-comparison.git
   cd dns-qualys-comparison
   ```

2. Install Python dependencies:
   ```
   pip install -r requirements.txt
   ```

## Configuration

### First-Time Setup

1. Copy the configuration template:
   ```
   copy config.ini.template config.ini
   ```

2. Edit `config.ini` and update the required parameters:
   - SQL Server credentials (username and password)
   - Verify SQL server, database, and table names
   - Verify DNS server IP address

### Configuration File Structure

The `config.ini` file contains three sections:

**[SQL]** - SQL Server connection parameters
- `server`: SQL Server hostname (default: awe-sql02-pd)
- `database`: Database name (default: hqdsQualysApp)
- `table`: Table name (default: AssetHost_HOST)
- `username`: SQL authentication username (leave empty for Windows auth)
- `password`: SQL authentication password (leave empty for Windows auth)
- `timeout`: Connection timeout in seconds (optional, default: 30)
- `port`: SQL Server port (optional, default: 1433)

**[DNS]** - DNS server configuration
- `server`: DNS server IP address (default: 192.168.168.55)
- `timeout`: Query timeout in seconds (optional, default: 5)
- `retries`: Number of retry attempts (optional, default: 3)

**[Output]** - Output and logging settings
- `output_directory`: Report output directory (optional, default: ./reports)
- `include_summary`: Include summary sheet (optional, default: true)
- `log_level`: Logging verbosity (optional, default: INFO)

See `config.ini.template` for detailed documentation of all parameters.

## Usage

### Running the Executable

Basic usage with default configuration:
```
dns-qualys-comparison.exe
```

Using a custom configuration file:
```
dns-qualys-comparison.exe -c custom.ini
dns-qualys-comparison.exe --config /path/to/config.ini
```

Display version information:
```
dns-qualys-comparison.exe --version
```

Display help:
```
dns-qualys-comparison.exe --help
```

### Running from Source

```
python src/main.py
python src/main.py -c custom.ini
```

## Output

### XLSX Reports

Reports are generated in the configured output directory with timestamp filenames in the format `YYYYMMDD-HH-MM.xlsx` (24-hour format).

Each report contains four sheets:

1. **Missing from DNS** - Hosts in SQL database but not in DNS
   - Columns: IP Address, SQL Hostname, SQL Short Name

2. **Missing from SQL** - Hosts in DNS but not in SQL database
   - Columns: IP Address, DNS Hostname, DNS Short Name

3. **Name Mismatches** - Hosts with different short names in SQL and DNS
   - Columns: IP Address, SQL Hostname, DNS Hostname, SQL Short Name, DNS Short Name

4. **Summary** - Statistics and record counts
   - Total SQL Records
   - Total DNS Records
   - Missing from DNS
   - Missing from SQL
   - Name Mismatches
   - Perfect Matches

### Log Files

Log files are created in the `./logs` directory with timestamp filenames in the format `YYYYMMDD-HH-MM.log`.

Logs include:
- Application startup and shutdown
- Configuration loading and validation
- SQL connection attempts and query results
- DNS query progress and results
- Comparison results summary
- Error details with timestamps and component names

## Building from Source

### Prerequisites

- Python 3.8 or higher
- PyInstaller
- All dependencies from `requirements.txt`

### Build Process

1. Clear Python cache (important to avoid packaging old code):
   ```
   powershell -ExecutionPolicy Bypass -File clear_python_cache.ps1
   ```

2. Build the executable:
   ```
   python build_executable.py
   ```

3. The executable and distribution ZIP will be created in the `dist/` directory

### Version Management

The project uses a three-part version number with optional letter suffix: `MAJOR.MINOR.PATCH[LETTER]`

**Automatic builds** (for development/testing):
```
python increment_build.py --auto
```
This increments the letter suffix (e.g., 0.0.1 → 0.0.1a → 0.0.1b)

**User builds** (for releases):
```
python increment_build.py
```
This removes the letter suffix and increments the PATCH version (e.g., 0.0.1c → 0.0.2)

## Troubleshooting

### Common Issues

**Configuration errors:**
- Verify all required parameters are set in `config.ini`
- Check SQL Server credentials and connectivity
- Verify DNS server IP address is correct

**SQL connection failures:**
- Ensure SQL Server is accessible from your machine
- Verify firewall rules allow SQL Server connections
- Check SQL Server authentication mode (Windows vs SQL auth)

**DNS query failures:**
- Verify DNS server is reachable
- Check network connectivity and firewall rules
- Ensure DNS server supports PTR record queries

**Unicode/encoding errors:**
- The application uses ASCII characters only to avoid Windows cp1252 encoding issues
- If you see encoding errors, check your console encoding settings

### Log Analysis

Check the log files in `./logs` for detailed error information. Each log entry includes:
- Timestamp
- Log level (INFO, WARNING, ERROR)
- Component name
- Error message and details

## Requirements

### Runtime Requirements (Executable)
- Windows 7 or higher
- No Python installation required

### Development Requirements
- Python 3.8+
- pyodbc (SQL Server connectivity)
- dnspython (DNS queries)
- openpyxl (XLSX generation)
- pytest (testing)
- hypothesis (property-based testing)

## License

Copyright (c) 2025 Mark Oldham. All rights reserved.

## Support

For issues, questions, or contributions, please visit:
https://github.com/MarkTegna/dns-qualys-comparison

## Version History

See [CHANGELOG.md](CHANGELOG.md) for detailed version history.
