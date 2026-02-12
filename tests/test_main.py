"""
Unit tests for main application entry point
"""

import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from io import StringIO

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from main import parse_arguments, main
from config_manager import ConfigurationError
from sql_retriever import SQLConnectionError


class TestParseArguments:
    """Test command-line argument parsing"""
    
    def test_default_config_file(self):
        """Test that default config file is config.ini"""
        with patch('sys.argv', ['main.py']):
            args = parse_arguments()
            assert args.config_file == 'config.ini'
    
    def test_custom_config_file_short_option(self):
        """Test custom config file with -c option"""
        with patch('sys.argv', ['main.py', '-c', 'custom.ini']):
            args = parse_arguments()
            assert args.config_file == 'custom.ini'
    
    def test_custom_config_file_long_option(self):
        """Test custom config file with --config option"""
        with patch('sys.argv', ['main.py', '--config', '/path/to/config.ini']):
            args = parse_arguments()
            assert args.config_file == '/path/to/config.ini'


class TestMainFunction:
    """Test main application function"""
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_successful_initialization(self, mock_config_manager, mock_logger,
                                      mock_sql_retriever, mock_dns_engine,
                                      mock_comparison_engine, mock_report_generator):
        """Test successful application initialization"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration manager
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock(
            server='test-server',
            database='test-db'
        )
        mock_config_instance.get_dns_config.return_value = MagicMock(
            server='192.168.1.1'
        )
        mock_config_instance.get_output_config.return_value = MagicMock(
            output_directory='./reports'
        )
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = []
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main with default arguments
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify success
        assert exit_code == 0
        mock_logger_instance.setup_logging.assert_called_once()
        mock_config_instance.load_config.assert_called_once()
        mock_config_instance.get_sql_config.assert_called_once()
        mock_config_instance.get_dns_config.assert_called_once()
        mock_config_instance.get_output_config.assert_called_once()
    
    @patch('main.ApplicationLogger')
    def test_logger_initialization_failure(self, mock_logger):
        """Test handling of logger initialization failure"""
        # Mock logger to raise OSError
        mock_logger.return_value.setup_logging.side_effect = OSError("Cannot create log directory")
        
        # Capture stdout
        with patch('sys.stdout', new=StringIO()) as fake_out:
            with patch('sys.argv', ['main.py']):
                exit_code = main()
        
        # Verify error exit code
        assert exit_code == 1
        assert "Failed to initialize logging" in fake_out.getvalue()
    
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_configuration_error_handling(self, mock_config_manager, mock_logger):
        """Test handling of configuration errors"""
        # Import the actual exception to use it
        from src.config_manager import ConfigurationError as ActualConfigurationError
        
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()

        # Mock configuration manager to raise ConfigurationError
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.side_effect = ActualConfigurationError("Missing required parameter")

        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()

        # Verify error exit code (returns 2 for configuration errors)
        assert exit_code == 2
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_configuration_validation_error(self, mock_config_manager, mock_logger):
        """Test handling of configuration validation errors"""
        # Import the actual exception to use it
        from src.config_manager import ConfigurationError as ActualConfigurationError
        
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()

        # Mock configuration manager - load succeeds but validation fails
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.side_effect = ActualConfigurationError("Invalid SQL server")

        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()

        # Verify error exit code (returns 2 for configuration errors)
        assert exit_code == 2
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_unexpected_error_handling(self, mock_config_manager, mock_logger):
        """Test handling of unexpected errors"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration manager to raise unexpected exception
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.side_effect = RuntimeError("Unexpected error")
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 3
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_custom_config_file_path(self, mock_config_manager, mock_logger,
                                     mock_sql_retriever, mock_dns_engine,
                                     mock_comparison_engine, mock_report_generator):
        """Test using custom configuration file path"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration manager
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock(output_directory='./reports')
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = []
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main with custom config file
        with patch('sys.argv', ['main.py', '-c', 'custom.ini']):
            exit_code = main()
        
        # Verify custom config file was used
        assert exit_code == 0
        mock_config_manager.assert_called_with('custom.ini')
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_logging_sequence(self, mock_config_manager, mock_logger,
                              mock_sql_retriever, mock_dns_engine,
                              mock_comparison_engine, mock_report_generator):
        """Test that logging occurs in correct sequence"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration manager
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock(
            server='test-server',
            database='test-db'
        )
        mock_config_instance.get_dns_config.return_value = MagicMock(
            server='192.168.1.1'
        )
        mock_config_instance.get_output_config.return_value = MagicMock(
            output_directory='./reports'
        )
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = []
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify logging calls were made
        assert exit_code == 0
        assert mock_logger_instance.log_info.call_count >= 3  # At least start, loading, completed
        
        # Verify setup_logging was called before any log_info calls
        call_order = [call[0] for call in mock_logger_instance.method_calls]
        setup_index = call_order.index('setup_logging')
        first_log_index = call_order.index('log_info')
        assert setup_index < first_log_index


class TestSQLDNSIntegration:
    """Test SQL retrieval and DNS query integration"""
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_successful_sql_dns_integration(self, mock_config_manager, mock_logger,
                                           mock_sql_retriever, mock_dns_engine,
                                           mock_comparison_engine, mock_report_generator):
        """Test successful SQL retrieval and DNS query integration"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        
        sql_config = MagicMock(server='test-server', database='test-db')
        dns_config = MagicMock(server='192.168.1.1')
        output_config = MagicMock(output_directory='./reports')
        
        mock_config_instance.get_sql_config.return_value = sql_config
        mock_config_instance.get_dns_config.return_value = dns_config
        mock_config_instance.get_output_config.return_value = output_config
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        
        mock_host_record1 = MagicMock(ip_address='192.168.1.10')
        mock_host_record2 = MagicMock(ip_address='192.168.1.20')
        mock_sql_instance.retrieve_hosts.return_value = [mock_host_record1, mock_host_record2]
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.collect_ptr_records_hybrid.return_value = {
            '192.168.1.10': 'server01.example.com',
            '192.168.1.20': 'server02.example.com'
        }
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify success
        assert exit_code == 0
        
        # Verify SQL operations
        mock_sql_retriever.assert_called_once_with(sql_config, mock_logger_instance.setup_logging.return_value)
        mock_sql_instance.connect.assert_called_once()
        mock_sql_instance.retrieve_hosts.assert_called_once()
        mock_sql_instance.disconnect.assert_called_once()
        
        # Verify DNS operations
        mock_dns_engine.assert_called_once_with(dns_config, mock_logger_instance.setup_logging.return_value)
        mock_dns_instance.collect_ptr_records_hybrid.assert_called_once_with(['192.168.1.10', '192.168.1.20'])
        
        # Verify comparison operations
        mock_comparison_engine.assert_called_once()
        mock_comparison_instance.compare.assert_called_once()
        
        # Verify report generation
        mock_report_generator.assert_called_once()
        mock_report_instance.generate_report.assert_called_once()
    
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_sql_connection_error_handling(self, mock_config_manager, mock_logger, mock_sql_retriever):
        """Test handling of SQL connection errors"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock()
        
        # Import the actual exception to use it
        from src.sql_retriever import SQLConnectionError as ActualSQLConnectionError
        
        # Mock SQL retriever to raise connection error
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.connect.side_effect = ActualSQLConnectionError("Connection failed")
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 4
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_sql_query_error_handling(self, mock_config_manager, mock_logger, mock_sql_retriever):
        """Test handling of SQL query errors"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock()
        
        # Mock SQL retriever - connect succeeds but retrieve fails
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.connect.return_value = True
        mock_sql_instance.retrieve_hosts.side_effect = Exception("Query failed")
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 5
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_dns_query_error_handling(self, mock_config_manager, mock_logger,
                                     mock_sql_retriever, mock_dns_engine):
        """Test handling of DNS query errors"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock()
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_host_record = MagicMock(ip_address='192.168.1.10')
        mock_sql_instance.retrieve_hosts.return_value = [mock_host_record]
        
        # Mock DNS engine to raise error
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.collect_ptr_records_hybrid.side_effect = Exception("DNS query failed")
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 6
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_ip_extraction_from_sql_records(self, mock_config_manager, mock_logger,
                                           mock_sql_retriever, mock_dns_engine,
                                           mock_comparison_engine, mock_report_generator):
        """Test IP address extraction from SQL records"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock(output_directory='./reports')
        
        # Mock SQL retriever with multiple records
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        
        mock_records = [
            MagicMock(ip_address='10.0.0.1'),
            MagicMock(ip_address='10.0.0.2'),
            MagicMock(ip_address='10.0.0.3')
        ]
        mock_sql_instance.retrieve_hosts.return_value = mock_records
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.collect_ptr_records_hybrid.return_value = {}
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify IP extraction
        assert exit_code == 0
        mock_dns_instance.collect_ptr_records_hybrid.assert_called_once_with(['10.0.0.1', '10.0.0.2', '10.0.0.3'])
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_dns_query_logging(self, mock_config_manager, mock_logger,
                               mock_sql_retriever, mock_dns_engine,
                               mock_comparison_engine, mock_report_generator):
        """Test DNS query progress logging"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock(output_directory='./reports')
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = [MagicMock(ip_address='192.168.1.10')]
        
        # Mock DNS engine with mixed results
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.collect_ptr_records_hybrid.return_value = {
            '192.168.1.10': 'server01.example.com'
        }
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify logging occurred
        assert exit_code == 0
        log_calls = [str(call) for call in mock_logger_instance.log_info.call_args_list]
        
        # Check for key log messages
        assert any('Initializing DNS Query Engine' in str(call) for call in log_calls)
        assert any('Collecting PTR records using hybrid approach' in str(call) for call in log_calls)
        assert any('PTR collection complete' in str(call) for call in log_calls)


class TestComparisonReportingIntegration:
    """Test comparison and reporting integration"""
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_comparison_error_handling(self, mock_config_manager, mock_logger,
                                      mock_sql_retriever, mock_dns_engine,
                                      mock_comparison_engine, mock_report_generator):
        """Test handling of comparison errors"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock()
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = [MagicMock(ip_address='192.168.1.10')]
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine to raise error
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_instance.compare.side_effect = Exception("Comparison failed")
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 7
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_report_generation_error_handling(self, mock_config_manager, mock_logger,
                                             mock_sql_retriever, mock_dns_engine,
                                             mock_comparison_engine, mock_report_generator):
        """Test handling of report generation errors"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock(output_directory='./reports')
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = [MagicMock(ip_address='192.168.1.10')]
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator to return failure
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = False
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 8
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_report_generation_exception_handling(self, mock_config_manager, mock_logger,
                                                  mock_sql_retriever, mock_dns_engine,
                                                  mock_comparison_engine, mock_report_generator):
        """Test handling of report generation exceptions"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock(output_directory='./reports')
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = [MagicMock(ip_address='192.168.1.10')]
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[],
            missing_from_sql=[],
            name_mismatches=[],
            matches=[]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator to raise exception
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.side_effect = Exception("Report generation failed")
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify error exit code
        assert exit_code == 9
        mock_logger_instance.log_error.assert_called()
    
    @patch('main.ReportGenerator')
    @patch('main.ComparisonEngine')
    @patch('main.DNSQueryEngine')
    @patch('main.SQLDataRetriever')
    @patch('main.ApplicationLogger')
    @patch('main.ConfigurationManager')
    def test_comparison_results_logging(self, mock_config_manager, mock_logger,
                                       mock_sql_retriever, mock_dns_engine,
                                       mock_comparison_engine, mock_report_generator):
        """Test logging of comparison results summary"""
        # Mock logger
        mock_logger_instance = MagicMock()
        mock_logger.return_value = mock_logger_instance
        mock_logger_instance.setup_logging.return_value = MagicMock()
        
        # Mock configuration
        mock_config_instance = MagicMock()
        mock_config_manager.return_value = mock_config_instance
        mock_config_instance.load_config.return_value = True
        mock_config_instance.get_sql_config.return_value = MagicMock()
        mock_config_instance.get_dns_config.return_value = MagicMock()
        mock_config_instance.get_output_config.return_value = MagicMock(output_directory='./reports')
        
        # Mock SQL retriever
        mock_sql_instance = MagicMock()
        mock_sql_retriever.return_value = mock_sql_instance
        mock_sql_instance.retrieve_hosts.return_value = [MagicMock(ip_address='192.168.1.10')]
        
        # Mock DNS engine
        mock_dns_instance = MagicMock()
        mock_dns_engine.return_value = mock_dns_instance
        mock_dns_instance.query_ptr_batch.return_value = {}
        
        # Mock comparison engine with specific results
        mock_comparison_instance = MagicMock()
        mock_comparison_engine.return_value = mock_comparison_instance
        mock_comparison_results = MagicMock(
            missing_from_dns=[MagicMock(), MagicMock()],
            missing_from_sql=[MagicMock()],
            name_mismatches=[MagicMock(), MagicMock(), MagicMock()],
            matches=[MagicMock(), MagicMock(), MagicMock(), MagicMock()]
        )
        mock_comparison_instance.compare.return_value = mock_comparison_results
        
        # Mock report generator
        mock_report_instance = MagicMock()
        mock_report_generator.return_value = mock_report_instance
        mock_report_instance.get_output_filename.return_value = '20240101-12-00.xlsx'
        mock_report_instance.generate_report.return_value = True
        
        # Run main
        with patch('sys.argv', ['main.py']):
            exit_code = main()
        
        # Verify success
        assert exit_code == 0
        
        # Verify comparison results were logged
        log_calls = [str(call) for call in mock_logger_instance.log_info.call_args_list]
        assert any('Missing from DNS: 2' in str(call) for call in log_calls)
        assert any('Missing from SQL: 1' in str(call) for call in log_calls)
        assert any('Name Mismatches: 3' in str(call) for call in log_calls)
        assert any('Perfect Matches: 4' in str(call) for call in log_calls)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
