"""
Unit tests for report generator module.

Tests XLSX report generation with comparison results.

Author: Mark Oldham
"""

import logging
from datetime import datetime

import pytest
from openpyxl import load_workbook

from src.comparison import ComparisonResults, DiscrepancyRecord, MatchRecord
from src.report_generator import ReportGenerator


@pytest.fixture
def logger():
    """Create logger for testing."""
    return logging.getLogger("test_report_generator")


@pytest.fixture
def sample_results():
    """Create sample comparison results for testing."""
    missing_from_dns = [
        DiscrepancyRecord(
            ip_address="192.168.1.1",
            sql_hostname="server1.example.com",
            dns_hostname=None,
            discrepancy_type="Missing from DNS"
        ),
        DiscrepancyRecord(
            ip_address="192.168.1.2",
            sql_hostname="server2.example.com",
            dns_hostname=None,
            discrepancy_type="Missing from DNS"
        )
    ]

    missing_from_sql = [
        DiscrepancyRecord(
            ip_address="10.0.0.1",
            sql_hostname=None,
            dns_hostname="host1.example.com",
            discrepancy_type="Missing from SQL"
        )
    ]

    name_mismatches = [
        DiscrepancyRecord(
            ip_address="172.16.0.1",
            sql_hostname="webserver.example.com",
            dns_hostname="web-server.example.com",
            discrepancy_type="Name Mismatch"
        ),
        DiscrepancyRecord(
            ip_address="172.16.0.2",
            sql_hostname="dbserver.example.com",
            dns_hostname="database.example.com",
            discrepancy_type="Name Mismatch"
        )
    ]

    matches = [
        MatchRecord(ip_address="192.168.100.1", hostname="app1"),
        MatchRecord(ip_address="192.168.100.2", hostname="app2"),
        MatchRecord(ip_address="192.168.100.3", hostname="app3")
    ]

    return ComparisonResults(
        missing_from_dns=missing_from_dns,
        missing_from_sql=missing_from_sql,
        name_mismatches=name_mismatches,
        matches=matches
    )


def test_report_generator_initialization(logger):
    """Test ReportGenerator initialization."""
    generator = ReportGenerator(logger)
    assert generator is not None
    assert generator.logger is not None


def test_generate_report_creates_file(logger, sample_results, tmp_path):
    """Test that generate_report creates an XLSX file."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    result = generator.generate_report(sample_results, str(output_file))

    assert result is True
    assert output_file.exists()


def test_generate_report_has_all_sheets(logger, sample_results, tmp_path):
    """Test that generated report contains all required sheets."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    generator.generate_report(sample_results, str(output_file))

    wb = load_workbook(str(output_file))
    sheet_names = wb.sheetnames

    assert "Missing from DNS" in sheet_names
    assert "Missing from SQL" in sheet_names
    assert "Name Mismatches" in sheet_names
    assert "Summary" in sheet_names


def test_missing_from_dns_sheet_structure(logger, sample_results, tmp_path):
    """Test Missing from DNS sheet has correct structure and data."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    generator.generate_report(sample_results, str(output_file))

    wb = load_workbook(str(output_file))
    ws = wb["Missing from DNS"]

    # Check headers
    assert ws.cell(1, 1).value == "IP Address"
    assert ws.cell(1, 2).value == "SQL Hostname"
    assert ws.cell(1, 3).value == "SQL Short Name"

    # Check headers are bold
    assert ws.cell(1, 1).font.bold is True

    # Check data rows (2 records in sample data)
    assert ws.cell(2, 1).value == "192.168.1.1"
    assert ws.cell(2, 2).value == "server1.example.com"
    assert ws.cell(2, 3).value == "server1"

    assert ws.cell(3, 1).value == "192.168.1.2"
    assert ws.cell(3, 2).value == "server2.example.com"
    assert ws.cell(3, 3).value == "server2"


def test_missing_from_sql_sheet_structure(logger, sample_results, tmp_path):
    """Test Missing from SQL sheet has correct structure and data."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    generator.generate_report(sample_results, str(output_file))

    wb = load_workbook(str(output_file))
    ws = wb["Missing from SQL"]

    # Check headers
    assert ws.cell(1, 1).value == "IP Address"
    assert ws.cell(1, 2).value == "DNS Hostname"
    assert ws.cell(1, 3).value == "DNS Short Name"

    # Check data rows (1 record in sample data)
    assert ws.cell(2, 1).value == "10.0.0.1"
    assert ws.cell(2, 2).value == "host1.example.com"
    assert ws.cell(2, 3).value == "host1"


def test_name_mismatches_sheet_structure(logger, sample_results, tmp_path):
    """Test Name Mismatches sheet has correct structure and data."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    generator.generate_report(sample_results, str(output_file))

    wb = load_workbook(str(output_file))
    ws = wb["Name Mismatches"]

    # Check headers
    assert ws.cell(1, 1).value == "IP Address"
    assert ws.cell(1, 2).value == "SQL Hostname"
    assert ws.cell(1, 3).value == "DNS Hostname"
    assert ws.cell(1, 4).value == "SQL Short Name"
    assert ws.cell(1, 5).value == "DNS Short Name"

    # Check data rows (2 records in sample data)
    assert ws.cell(2, 1).value == "172.16.0.1"
    assert ws.cell(2, 2).value == "webserver.example.com"
    assert ws.cell(2, 3).value == "web-server.example.com"
    assert ws.cell(2, 4).value == "webserver"
    assert ws.cell(2, 5).value == "web-server"


def test_summary_sheet_statistics(logger, sample_results, tmp_path):
    """Test Summary sheet has correct statistics."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    generator.generate_report(sample_results, str(output_file))

    wb = load_workbook(str(output_file))
    ws = wb["Summary"]

    # Check headers
    assert ws.cell(1, 1).value == "Metric"
    assert ws.cell(1, 2).value == "Count"

    # Check statistics
    # Total SQL = missing_from_dns (2) + name_mismatches (2) + matches (3) = 7
    assert ws.cell(2, 1).value == "Total SQL Records"
    assert ws.cell(2, 2).value == 7

    # Total DNS = missing_from_sql (1) + name_mismatches (2) + matches (3) = 6
    assert ws.cell(3, 1).value == "Total DNS Records"
    assert ws.cell(3, 2).value == 6

    assert ws.cell(4, 1).value == "Missing from DNS"
    assert ws.cell(4, 2).value == 2

    assert ws.cell(5, 1).value == "Missing from SQL"
    assert ws.cell(5, 2).value == 1

    assert ws.cell(6, 1).value == "Name Mismatches"
    assert ws.cell(6, 2).value == 2

    assert ws.cell(7, 1).value == "Perfect Matches"
    assert ws.cell(7, 2).value == 3


def test_generate_report_with_empty_results(logger, tmp_path):
    """Test report generation with empty comparison results."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "empty_report.xlsx"

    empty_results = ComparisonResults(
        missing_from_dns=[],
        missing_from_sql=[],
        name_mismatches=[],
        matches=[]
    )

    result = generator.generate_report(empty_results, str(output_file))

    assert result is True
    assert output_file.exists()

    # Verify sheets exist with headers only
    wb = load_workbook(str(output_file))
    ws = wb["Summary"]

    # All counts should be 0
    assert ws.cell(2, 2).value == 0  # Total SQL Records
    assert ws.cell(3, 2).value == 0  # Total DNS Records


def test_generate_report_invalid_path(logger, sample_results):
    """Test report generation with invalid output path."""
    generator = ReportGenerator(logger)
    # Use a path with invalid characters that will fail on Windows
    invalid_path = "C:\\invalid<>path\\report.xlsx"

    result = generator.generate_report(sample_results, invalid_path)

    assert result is False


def test_get_output_filename_format():
    """Test that get_output_filename returns correct format."""
    filename = ReportGenerator.get_output_filename()

    # Should match YYYYMMDD-HH-MM.xlsx format
    assert filename.endswith(".xlsx")
    assert len(filename) == 19  # YYYYMMDD-HH-MM.xlsx = 19 characters

    # Parse the filename to verify format
    date_part = filename[:-5]  # Remove .xlsx
    parts = date_part.split("-")

    assert len(parts) == 3
    assert len(parts[0]) == 8  # YYYYMMDD
    assert len(parts[1]) == 2  # HH
    assert len(parts[2]) == 2  # MM

    # Verify it's a valid date/time
    year = int(parts[0][:4])
    month = int(parts[0][4:6])
    day = int(parts[0][6:8])
    hour = int(parts[1])
    minute = int(parts[2])

    assert 1 <= month <= 12
    assert 1 <= day <= 31
    assert 0 <= hour <= 23  # 24-hour format
    assert 0 <= minute <= 59


def test_get_output_filename_uses_24_hour_format():
    """Test that filename uses 24-hour format for hours."""
    # Generate filename at a known time (if possible) or just verify format
    filename = ReportGenerator.get_output_filename()

    # Extract hour from filename (positions 9-10 in YYYYMMDD-HH-MM)
    date_part = filename[:-5]  # Remove .xlsx
    hour_str = date_part.split("-")[1]
    hour = int(hour_str)

    # Hour should be 0-23 (24-hour format), not 1-12
    assert 0 <= hour <= 23

    # Verify current time matches (within reason)
    now = datetime.now()
    expected_hour = now.hour
    assert hour == expected_hour


def test_column_width_adjustment(logger, sample_results, tmp_path):
    """Test that column widths are adjusted based on content."""
    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_report.xlsx"

    generator.generate_report(sample_results, str(output_file))

    wb = load_workbook(str(output_file))
    ws = wb["Missing from DNS"]

    # Check that column widths are set (not default)
    for col in ["A", "B", "C"]:
        width = ws.column_dimensions[col].width
        assert width > 0
        assert width <= 50  # Max width is 50


def test_report_handles_none_hostnames(logger, tmp_path):
    """Test report generation handles None hostnames gracefully."""
    results = ComparisonResults(
        missing_from_dns=[
            DiscrepancyRecord(
                ip_address="192.168.1.1",
                sql_hostname=None,
                dns_hostname=None,
                discrepancy_type="Missing from DNS"
            )
        ],
        missing_from_sql=[],
        name_mismatches=[],
        matches=[]
    )

    generator = ReportGenerator(logger)
    output_file = tmp_path / "test_none.xlsx"

    result = generator.generate_report(results, str(output_file))

    assert result is True

    wb = load_workbook(str(output_file))
    ws = wb["Missing from DNS"]

    # openpyxl treats empty strings as None
    assert ws.cell(2, 2).value is None or ws.cell(2, 2).value == ""
    assert ws.cell(2, 3).value is None or ws.cell(2, 3).value == ""
