"""
Report generator for DNS-Qualys comparison application.

This module creates XLSX reports with comparison results between SQL database
records and DNS PTR records.

Author: Mark Oldham
"""

import logging
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from src.comparison import ComparisonResults
from src.dns_query import extract_short_name


class ReportGenerator:
    """
    Generates XLSX reports with comparison results.

    Creates a multi-sheet XLSX file containing:
    - Missing from DNS records
    - Missing from SQL records
    - Name mismatch records
    - Matching records
    - Summary statistics
    """

    def __init__(self, logger: logging.Logger):
        """
        Initialize Report Generator.

        Args:
            logger: Logger instance for logging report generation operations
        """
        self.logger = logger.getChild("ReportGenerator")

    def generate_report(
        self,
        results: ComparisonResults,
        output_path: str
    ) -> bool:
        """
        Generate XLSX report with comparison results.

        Creates a multi-sheet workbook with formatted data and summary statistics.

        Args:
            results: ComparisonResults object containing all comparison findings
            output_path: Path where the XLSX file should be saved

        Returns:
            True if report generation succeeded, False otherwise
        """
        try:
            self.logger.info(f"Generating report: {output_path}")

            # Create output directory if it doesn't exist
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)
            self.logger.debug(f"Ensured output directory exists: {output_dir}")

            # Create workbook
            wb = Workbook()

            # Remove default sheet
            if "Sheet" in wb.sheetnames:
                wb.remove(wb["Sheet"])

            # Create sheets
            self._create_missing_from_dns_sheet(wb, results)
            self._create_missing_from_sql_sheet(wb, results)
            self._create_name_mismatches_sheet(wb, results)
            self._create_matches_sheet(wb, results)
            self._create_summary_sheet(wb, results)

            # Save workbook
            wb.save(output_path)

            self.logger.info(f"Report generated successfully: {output_path}")
            return True

        except OSError as e:
            self.logger.error(
                f"Failed to generate report at {output_path}: {str(e)}"
            )
            return False
        except Exception as e:
            self.logger.error(
                f"Unexpected error generating report at {output_path}: {str(e)}"
            )
            return False

    def _create_missing_from_dns_sheet(
        self,
        wb: Workbook,
        results: ComparisonResults
    ) -> None:
        """Create sheet for records missing from DNS."""
        ws = wb.create_sheet("Missing from DNS")

        # Write headers
        headers = ["IP Address", "SQL Hostname", "SQL Short Name"]
        ws.append(headers)

        # Apply bold formatting to headers
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Write data
        for record in results.missing_from_dns:
            sql_short_name = extract_short_name(record.sql_hostname or "")
            ws.append([
                record.ip_address,
                record.sql_hostname or "",
                sql_short_name
            ])

        # Auto-adjust column widths
        self._auto_adjust_columns(ws)

    def _create_missing_from_sql_sheet(
        self,
        wb: Workbook,
        results: ComparisonResults
    ) -> None:
        """Create sheet for records missing from SQL."""
        ws = wb.create_sheet("Missing from SQL")

        # Write headers
        headers = ["IP Address", "DNS Hostname", "DNS Short Name"]
        ws.append(headers)

        # Apply bold formatting to headers
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Write data
        for record in results.missing_from_sql:
            dns_short_name = extract_short_name(record.dns_hostname or "")
            ws.append([
                record.ip_address,
                record.dns_hostname or "",
                dns_short_name
            ])

        # Auto-adjust column widths
        self._auto_adjust_columns(ws)

    def _create_name_mismatches_sheet(
        self,
        wb: Workbook,
        results: ComparisonResults
    ) -> None:
        """Create sheet for name mismatch records."""
        ws = wb.create_sheet("Name Mismatches")

        # Write headers
        headers = [
            "IP Address",
            "SQL Hostname",
            "DNS Hostname",
            "SQL Short Name",
            "DNS Short Name"
        ]
        ws.append(headers)

        # Apply bold formatting to headers
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Write data
        for record in results.name_mismatches:
            sql_short_name = extract_short_name(record.sql_hostname or "")
            dns_short_name = extract_short_name(record.dns_hostname or "")
            ws.append([
                record.ip_address,
                record.sql_hostname or "",
                record.dns_hostname or "",
                sql_short_name,
                dns_short_name
            ])

        # Auto-adjust column widths
        self._auto_adjust_columns(ws)

    def _create_matches_sheet(
        self,
        wb: Workbook,
        results: ComparisonResults
    ) -> None:
        """Create sheet for matching records."""
        ws = wb.create_sheet("Matches")

        # Write headers
        headers = ["IP Address", "Hostname"]
        ws.append(headers)

        # Apply bold formatting to headers
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Write data
        for record in results.matches:
            ws.append([
                record.ip_address,
                record.hostname
            ])

        # Auto-adjust column widths
        self._auto_adjust_columns(ws)

    def _create_summary_sheet(
        self,
        wb: Workbook,
        results: ComparisonResults
    ) -> None:
        """Create summary statistics sheet."""
        ws = wb.create_sheet("Summary")

        # Write headers
        headers = ["Metric", "Count"]
        ws.append(headers)

        # Apply bold formatting to headers
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = Font(bold=True)

        # Calculate statistics
        total_sql = (
            len(results.missing_from_dns) +
            len(results.name_mismatches) +
            len(results.matches)
        )
        total_dns = (
            len(results.missing_from_sql) +
            len(results.name_mismatches) +
            len(results.matches)
        )

        # Write statistics
        ws.append(["Total SQL Records", total_sql])
        ws.append(["Total DNS Records", total_dns])
        ws.append(["Missing from DNS", len(results.missing_from_dns)])
        ws.append(["Missing from SQL", len(results.missing_from_sql)])
        ws.append(["Name Mismatches", len(results.name_mismatches)])
        ws.append(["Perfect Matches", len(results.matches)])

        # Auto-adjust column widths
        self._auto_adjust_columns(ws)

    def _auto_adjust_columns(self, ws) -> None:
        """
        Auto-adjust column widths based on content.

        Args:
            ws: Worksheet to adjust
        """
        for column in ws.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)

            for cell in column:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))

            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    @staticmethod
    def get_output_filename() -> str:
        """
        Generate output filename using YYYYMMDD-HH-MM format.

        Returns:
            Filename string with timestamp (24-hour format)
        """
        now = datetime.now()
        return now.strftime("%Y%m%d-%H-%M.xlsx")
