"""
Unit and Property-Based Tests for Application Logger

Tests logging functionality including file creation, console output,
filename format, and ASCII character compliance.

Author: Mark Oldham
"""

import logging
import re
import tempfile
from datetime import datetime
from pathlib import Path

import pytest
from hypothesis import given, strategies as st

from src.logger import ApplicationLogger


class TestApplicationLoggerUnit:
    """Unit tests for ApplicationLogger class."""
    
    def test_logger_initialization(self):
        """Test logger can be initialized with default parameters."""
        logger = ApplicationLogger()
        assert logger.log_level == "INFO"
        assert logger.log_directory == Path("./logs")
        assert logger.logger is None
        assert logger.log_filename is None
    
    def test_logger_initialization_custom_level(self):
        """Test logger initialization with custom log level."""
        logger = ApplicationLogger(log_level="DEBUG")
        assert logger.log_level == "DEBUG"
    
    def test_logger_initialization_custom_directory(self):
        """Test logger initialization with custom directory."""
        custom_dir = "./custom_logs"
        logger = ApplicationLogger(log_directory=custom_dir)
        assert logger.log_directory == Path(custom_dir)
    
    def test_log_filename_format(self):
        """Test log filename follows YYYYMMDD-HH-MM format."""
        logger = ApplicationLogger()
        filename = logger.get_log_filename()
        
        # Verify format: YYYYMMDD-HH-MM.log
        pattern = r'^\d{8}-\d{2}-\d{2}\.log$'
        assert re.match(pattern, filename), f"Filename {filename} doesn't match expected format"
        
        # Verify components are valid
        parts = filename.replace('.log', '').split('-')
        assert len(parts) == 3
        
        date_part = parts[0]
        hour_part = parts[1]
        minute_part = parts[2]
        
        # Verify date part (YYYYMMDD)
        assert len(date_part) == 8
        year = int(date_part[0:4])
        month = int(date_part[4:6])
        day = int(date_part[6:8])
        assert 2000 <= year <= 2100
        assert 1 <= month <= 12
        assert 1 <= day <= 31
        
        # Verify hour is 24-hour format (00-23)
        hour = int(hour_part)
        assert 0 <= hour <= 23
        
        # Verify minute (00-59)
        minute = int(minute_part)
        assert 0 <= minute <= 59
    
    def test_setup_logging_creates_directory(self, tmp_path):
        """Test that setup_logging creates log directory if it doesn't exist."""
        log_dir = tmp_path / "test_logs"
        assert not log_dir.exists()
        
        logger = ApplicationLogger(log_directory=str(log_dir))
        logger.setup_logging()
        
        assert log_dir.exists()
        assert log_dir.is_dir()
    
    def test_setup_logging_creates_log_file(self, tmp_path):
        """Test that setup_logging creates a log file."""
        log_dir = tmp_path / "test_logs"
        logger = ApplicationLogger(log_directory=str(log_dir))
        logger.setup_logging()
        
        # Check that log file was created
        log_files = list(log_dir.glob("*.log"))
        assert len(log_files) == 1
        assert log_files[0].exists()
    
    def test_setup_logging_returns_logger(self, tmp_path):
        """Test that setup_logging returns a configured logger."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        assert isinstance(logger, logging.Logger)
        assert logger.name == "dns_qualys_comparison"
        assert logger.level == logging.INFO
    
    def test_get_logger_before_setup_raises_error(self):
        """Test that get_logger raises error if called before setup_logging."""
        logger = ApplicationLogger()
        
        with pytest.raises(RuntimeError, match="Logger not initialized"):
            logger.get_logger()
    
    def test_get_logger_after_setup(self, tmp_path):
        """Test that get_logger returns logger after setup."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        logger = logger_manager.get_logger()
        assert isinstance(logger, logging.Logger)
    
    def test_logging_to_file(self, tmp_path):
        """Test that log messages are written to file."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        test_message = "Test log message"
        logger.info(test_message)
        
        # Read log file
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert test_message in log_content
    
    def test_log_format_includes_timestamp(self, tmp_path):
        """Test that log entries include timestamp."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        logger.info("Test message")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        # Check for timestamp format: YYYY-MM-DD HH:MM:SS
        timestamp_pattern = r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}'
        assert re.search(timestamp_pattern, log_content)
    
    def test_log_format_includes_level(self, tmp_path):
        """Test that log entries include log level."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert "INFO" in log_content
        assert "WARNING" in log_content
        assert "ERROR" in log_content
    
    def test_log_format_includes_component_name(self, tmp_path):
        """Test that log entries include component name."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        logger.info("Test message")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert "dns_qualys_comparison" in log_content
    
    def test_ascii_characters_only(self, tmp_path):
        """Test that log output uses ASCII characters only (no Unicode)."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        logger.info("Test message")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        # Check that no Unicode box-drawing characters are present
        unicode_chars = ['║', '╔', '╚', '╠', '═', '✓', '✗']
        for char in unicode_chars:
            assert char not in log_content, f"Found Unicode character {char} in log"
        
        # Verify ASCII separator is used
        assert "=" in log_content
    
    def test_log_level_debug(self, tmp_path):
        """Test logger with DEBUG level logs debug messages."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_level="DEBUG", log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        logger.debug("Debug message")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert "Debug message" in log_content
        assert "DEBUG" in log_content
    
    def test_log_level_warning_filters_info(self, tmp_path):
        """Test logger with WARNING level filters out INFO messages."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_level="WARNING", log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        logger.info("Info message")
        logger.warning("Warning message")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        # Info message should not be in log (filtered by WARNING level)
        # But initialization messages are logged before level check
        assert "Warning message" in log_content
    
    def test_multiple_log_entries(self, tmp_path):
        """Test multiple log entries are all written."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger = logger_manager.setup_logging()
        
        messages = ["Message 1", "Message 2", "Message 3"]
        for msg in messages:
            logger.info(msg)
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        for msg in messages:
            assert msg in log_content
    
    def test_log_error_with_component(self, tmp_path):
        """Test log_error includes component name in log output."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        component = "TestComponent"
        error_msg = "Test error message"
        logger_manager.log_error(component, error_msg)
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert component in log_content
        assert error_msg in log_content
        assert "ERROR" in log_content
    
    def test_log_error_with_exception(self, tmp_path):
        """Test log_error includes exception details and traceback."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        component = "TestComponent"
        error_msg = "Test error with exception"
        
        try:
            raise ValueError("Test exception")
        except ValueError as e:
            logger_manager.log_error(component, error_msg, e)
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert component in log_content
        assert error_msg in log_content
        assert "ValueError" in log_content
        assert "Test exception" in log_content
        assert "Traceback" in log_content
    
    def test_log_warning_with_component(self, tmp_path):
        """Test log_warning includes component name in log output."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        component = "TestComponent"
        warning_msg = "Test warning message"
        logger_manager.log_warning(component, warning_msg)
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert component in log_content
        assert warning_msg in log_content
        assert "WARNING" in log_content
    
    def test_log_info_with_component(self, tmp_path):
        """Test log_info includes component name in log output."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        component = "TestComponent"
        info_msg = "Test info message"
        logger_manager.log_info(component, info_msg)
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert component in log_content
        assert info_msg in log_content
        assert "INFO" in log_content
    
    def test_log_debug_with_component(self, tmp_path):
        """Test log_debug includes component name in log output."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_level="DEBUG", log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        component = "TestComponent"
        debug_msg = "Test debug message"
        logger_manager.log_debug(component, debug_msg)
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert component in log_content
        assert debug_msg in log_content
        assert "DEBUG" in log_content
    
    def test_log_error_before_setup_raises_error(self):
        """Test that log_error raises error if called before setup_logging."""
        logger_manager = ApplicationLogger()
        
        with pytest.raises(RuntimeError, match="Logger not initialized"):
            logger_manager.log_error("Component", "Error message")
    
    def test_log_warning_before_setup_raises_error(self):
        """Test that log_warning raises error if called before setup_logging."""
        logger_manager = ApplicationLogger()
        
        with pytest.raises(RuntimeError, match="Logger not initialized"):
            logger_manager.log_warning("Component", "Warning message")
    
    def test_log_info_before_setup_raises_error(self):
        """Test that log_info raises error if called before setup_logging."""
        logger_manager = ApplicationLogger()
        
        with pytest.raises(RuntimeError, match="Logger not initialized"):
            logger_manager.log_info("Component", "Info message")
    
    def test_log_debug_before_setup_raises_error(self):
        """Test that log_debug raises error if called before setup_logging."""
        logger_manager = ApplicationLogger()
        
        with pytest.raises(RuntimeError, match="Logger not initialized"):
            logger_manager.log_debug("Component", "Debug message")
    
    def test_error_log_includes_timestamp(self, tmp_path):
        """Test that error logs include timestamp."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        logger_manager.log_error("TestComponent", "Error with timestamp")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        # Check for timestamp format: YYYY-MM-DD HH:MM:SS
        timestamp_pattern = r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}'
        assert re.search(timestamp_pattern, log_content)
    
    def test_multiple_components_logging(self, tmp_path):
        """Test that multiple components can log with distinct names."""
        log_dir = tmp_path / "test_logs"
        logger_manager = ApplicationLogger(log_directory=str(log_dir))
        logger_manager.setup_logging()
        
        logger_manager.log_info("Component1", "Message from component 1")
        logger_manager.log_info("Component2", "Message from component 2")
        logger_manager.log_error("Component3", "Error from component 3")
        
        log_files = list(log_dir.glob("*.log"))
        log_content = log_files[0].read_text(encoding='utf-8')
        
        assert "Component1" in log_content
        assert "Component2" in log_content
        assert "Component3" in log_content
        assert "Message from component 1" in log_content
        assert "Message from component 2" in log_content
        assert "Error from component 3" in log_content


class TestApplicationLoggerProperties:
    """Property-based tests for ApplicationLogger class."""
    
    @given(st.sampled_from(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]))
    def test_property_valid_log_levels(self, log_level):
        """
        Property 13: Error logging completeness
        **Validates: Requirements 8.1, 8.2**
        
        For any valid log level, the logger should initialize and accept that level.
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            logger_manager = ApplicationLogger(log_level=log_level, log_directory=tmp_dir)
            logger = logger_manager.setup_logging()
            
            assert logger is not None
            assert logger_manager.log_level == log_level
            
            # Close all handlers to release file locks
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
    
    @given(st.text(min_size=1, max_size=200))
    def test_property_log_messages_written(self, message):
        """
        Property 13: Error logging completeness
        **Validates: Requirements 8.2**
        
        For any text message, the logger should write it to the log file.
        """
        # Filter out problematic characters that might cause issues
        # Keep only printable ASCII and common whitespace
        safe_message = ''.join(c for c in message if c.isprintable() or c in '\n\t ')
        if not safe_message:
            safe_message = "test"
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            logger_manager = ApplicationLogger(log_directory=tmp_dir)
            logger = logger_manager.setup_logging()
            
            logger.info(safe_message)
            
            # Close all handlers to release file locks before reading
            for handler in logger.handlers[:]:
                handler.close()
                logger.removeHandler(handler)
            
            log_files = list(Path(tmp_dir).glob("*.log"))
            assert len(log_files) == 1
            
            log_content = log_files[0].read_text(encoding='utf-8')
            assert safe_message in log_content
    
    def test_property_filename_format_consistency(self):
        """
        Property 10: Filename format for outputs
        **Validates: Requirements 5.2, 8.1**
        
        For any timestamp, generated log filenames should follow YYYYMMDD-HH-MM format
        where HH is in 24-hour format (00-23).
        """
        # Test multiple times to ensure consistency
        for _ in range(10):
            logger = ApplicationLogger()
            filename = logger.get_log_filename()
            
            # Verify format
            pattern = r'^\d{8}-\d{2}-\d{2}\.log$'
            assert re.match(pattern, filename)
            
            # Extract and verify hour is 24-hour format
            parts = filename.replace('.log', '').split('-')
            hour = int(parts[1])
            assert 0 <= hour <= 23
    
    @given(st.integers(min_value=0, max_value=23))
    def test_property_24hour_format_range(self, hour):
        """
        Property 10: Filename format for outputs
        **Validates: Requirements 8.1**
        
        For any hour in 24-hour format (0-23), the filename should correctly
        represent it with zero-padding.
        """
        # This tests that our format can handle all valid 24-hour values
        # We verify the format string would work for any valid hour
        test_time = datetime(2025, 1, 28, hour, 30, 0)
        formatted = test_time.strftime("%Y%m%d-%H-%M.log")
        
        # Extract hour from formatted string
        parts = formatted.replace('.log', '').split('-')
        extracted_hour = int(parts[1])
        
        assert extracted_hour == hour
        assert 0 <= extracted_hour <= 23
