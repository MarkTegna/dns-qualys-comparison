"""
DNS-Qualys Comparison Application - Main Entry Point

This application compares host records between a Qualys SQL database and DNS PTR
records to identify discrepancies.

Author: Mark Oldham
"""

import argparse
import sys
import os
import socket
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.__version__ import __version__, __author__, __compile_date__
from src.config_manager import ConfigurationManager, ConfigurationError
from src.logger import ApplicationLogger
from src.sql_retriever import SQLDataRetriever, SQLConnectionError
from src.dns_query import DNSQueryEngine
from src.comparison import ComparisonEngine
from src.report_generator import ReportGenerator


def parse_arguments() -> argparse.Namespace:
    """
    Parse command-line arguments.

    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description="DNS-Qualys Comparison Application",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
Examples:
  %(prog)s                    # Use default config.ini
  %(prog)s -c custom.ini      # Use custom configuration file
  %(prog)s --config /path/to/config.ini

Author: {__author__}
Version: {__version__}
Compile Date: {__compile_date__}
        """
    )

    parser.add_argument(
        '-c', '--config',
        dest='config_file',
        default='config.ini',
        help='Path to configuration file (default: config.ini)'
    )

    parser.add_argument(
        '--version',
        action='version',
        version=f'DNS-Qualys Comparison Application v{__version__} (compiled {__compile_date__}) by {__author__}'
    )

    return parser.parse_args()


def main() -> int:
    """
    Main application entry point.

    Returns:
        Exit code (0 for success, non-zero for errors)
    """
    # Parse command-line arguments
    args = parse_arguments()
    config_file = args.config_file
    
    # Initialize logger as first step
    app_logger = None
    logger = None
    
    try:
        # Set up logging
        app_logger = ApplicationLogger(log_level="INFO", log_directory="./logs")
        logger = app_logger.setup_logging()
        
        # Log system information
        hostname = socket.gethostname()
        execution_path = Path.cwd()
        program_name = "DNS-Qualys Comparison Application"
        
        app_logger.log_info("Main", "=" * 70)
        app_logger.log_info("Main", f"{program_name} v{__version__}")
        app_logger.log_info("Main", f"Author: {__author__}")
        app_logger.log_info("Main", f"Compile Date: {__compile_date__}")
        app_logger.log_info("Main", f"Hostname: {hostname}")
        app_logger.log_info("Main", f"Execution Path: {execution_path}")
        app_logger.log_info("Main", "=" * 70)
        
        app_logger.log_info("Main", f"Starting application")
        app_logger.log_info("Main", f"Configuration file: {config_file}")
        
    except OSError as e:
        # Cannot create logger, print to console and exit
        print(f"[FAIL] Failed to initialize logging: {e}")
        return 1
    
    # Load and validate configuration
    try:
        app_logger.log_info("Main", "Loading configuration...")
        config_manager = ConfigurationManager(config_file)
        config_manager.load_config()

        # Validate configuration by attempting to retrieve all configs
        sql_config = config_manager.get_sql_config()
        dns_config = config_manager.get_dns_config()
        output_config = config_manager.get_output_config()

        app_logger.log_info("Main", "Configuration loaded and validated successfully")
        app_logger.log_debug("Main", f"SQL Server: {sql_config.server}")
        app_logger.log_debug("Main", f"SQL Database: {sql_config.database}")
        app_logger.log_debug("Main", f"DNS Server: {dns_config.server}")
        app_logger.log_debug("Main", f"Output Directory: {output_config.output_directory}")

    except ConfigurationError as e:
        # Configuration error - log and exit gracefully
        app_logger.log_error("Main", f"Configuration error: {e}")
        app_logger.log_info("Main", "Application terminated due to configuration error")
        return 2

    except Exception as e:
        # Unexpected error during configuration
        app_logger.log_error("Main", "Unexpected error during configuration", e)
        app_logger.log_info("Main", "Application terminated due to unexpected error")
        return 3
    
    # Application logic will be added in subsequent tasks
    app_logger.log_info("Main", "Configuration phase completed successfully")
    
    # Initialize SQL Data Retriever
    try:
        app_logger.log_info("Main", "Initializing SQL Data Retriever...")
        sql_retriever = SQLDataRetriever(sql_config, logger)
        
        # Connect to SQL database
        app_logger.log_info("Main", "Connecting to SQL database...")
        sql_retriever.connect()
        
        # Retrieve host records
        app_logger.log_info("Main", "Retrieving host records from SQL database...")
        host_records = sql_retriever.retrieve_hosts()
        app_logger.log_info("Main", f"Retrieved {len(host_records)} host records from SQL database")
        
        # Disconnect from SQL database
        sql_retriever.disconnect()
        
    except SQLConnectionError as e:
        # SQL connection or query error
        app_logger.log_error("Main", f"SQL database error: {e}")
        app_logger.log_info("Main", "Application terminated due to SQL database error")
        return 4
        
    except Exception as e:
        # Unexpected error during SQL operations
        app_logger.log_error("Main", "Unexpected error during SQL operations", e)
        app_logger.log_info("Main", "Application terminated due to unexpected error")
        return 5
    
    # Extract IP addresses from SQL records
    ip_addresses = [record.ip_address for record in host_records]
    app_logger.log_info("Main", f"Extracted {len(ip_addresses)} IP addresses from SQL")
    
    # Initialize DNS Query Engine
    try:
        app_logger.log_info("Main", "Initializing DNS Query Engine...")
        dns_engine = DNSQueryEngine(dns_config, logger)
        
        # Collect PTR records using hybrid approach (zone transfers + direct queries)
        app_logger.log_info("Main", f"Collecting PTR records using hybrid approach...")
        dns_results = dns_engine.collect_ptr_records_hybrid(ip_addresses)
        
        # Log DNS collection summary
        app_logger.log_info("Main", f"PTR collection complete: retrieved {len(dns_results)} PTR records from DNS")
        
    except Exception as e:
        # Unexpected error during DNS operations
        app_logger.log_error("Main", "Unexpected error during DNS operations", e)
        app_logger.log_info("Main", "Application terminated due to unexpected error")
        return 6
    
    # Initialize Comparison Engine and perform comparison
    try:
        app_logger.log_info("Main", "Initializing Comparison Engine...")
        comparison_engine = ComparisonEngine(logger)
        
        # Perform comparison between SQL and DNS records
        app_logger.log_info("Main", "Performing comparison between SQL and DNS records...")
        comparison_results = comparison_engine.compare(host_records, dns_results)
        
        # Log comparison results summary
        app_logger.log_info("Main", f"Comparison complete:")
        app_logger.log_info("Main", f"  - Missing from DNS: {len(comparison_results.missing_from_dns)}")
        app_logger.log_info("Main", f"  - Missing from SQL: {len(comparison_results.missing_from_sql)}")
        app_logger.log_info("Main", f"  - Name Mismatches: {len(comparison_results.name_mismatches)}")
        app_logger.log_info("Main", f"  - Perfect Matches: {len(comparison_results.matches)}")
        
    except Exception as e:
        # Unexpected error during comparison
        app_logger.log_error("Main", "Unexpected error during comparison", e)
        app_logger.log_info("Main", "Application terminated due to unexpected error")
        return 7
    
    # Initialize Report Generator and generate XLSX report
    try:
        app_logger.log_info("Main", "Initializing Report Generator...")
        report_generator = ReportGenerator(logger)
        
        # Generate output filename with timestamp
        output_filename = report_generator.get_output_filename()
        output_path = f"{output_config.output_directory}/{output_filename}"
        
        # Generate XLSX report
        app_logger.log_info("Main", f"Generating XLSX report: {output_path}")
        report_success = report_generator.generate_report(comparison_results, output_path)
        
        if report_success:
            app_logger.log_info("Main", f"Report generated successfully: {output_path}")
        else:
            app_logger.log_error("Main", f"Failed to generate report: {output_path}")
            app_logger.log_info("Main", "Application terminated due to report generation failure")
            return 8
        
    except Exception as e:
        # Unexpected error during report generation
        app_logger.log_error("Main", "Unexpected error during report generation", e)
        app_logger.log_info("Main", "Application terminated due to unexpected error")
        return 9
    
    app_logger.log_info("Main", "Application completed successfully")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
