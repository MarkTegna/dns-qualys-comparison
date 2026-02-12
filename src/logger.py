"""
Application Logger Module

Provides centralized logging functionality with file and console output.
Uses ASCII characters only to avoid Windows cp1252 encoding errors.

Author: Mark Oldham
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional


class ApplicationLogger:
    """
    Manages application logging to both file and console.
    
    Creates log files with YYYYMMDD-HH-MM format (24-hour time).
    Uses ASCII characters only for Windows compatibility.
    """
    
    def __init__(self, log_level: str = "INFO", log_directory: str = "./logs"):
        """
        Initialize the application logger.
        
        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_directory: Directory where log files will be created
        """
        self.log_level = log_level.upper()
        self.log_directory = Path(log_directory)
        self.logger: Optional[logging.Logger] = None
        self.log_filename: Optional[str] = None
        
    def setup_logging(self) -> logging.Logger:
        """
        Set up logging configuration with file and console handlers.
        
        Returns:
            Configured logger instance
            
        Raises:
            OSError: If log directory cannot be created or log file cannot be written
        """
        # Create log directory if it doesn't exist
        try:
            self.log_directory.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            print(f"[FAIL] Cannot create log directory {self.log_directory}: {e}")
            raise
        
        # Generate log filename
        self.log_filename = self.get_log_filename()
        log_path = self.log_directory / self.log_filename
        
        # Create logger
        self.logger = logging.getLogger("dns_qualys_comparison")
        self.logger.setLevel(getattr(logging, self.log_level))
        
        # Remove existing handlers to avoid duplicates
        self.logger.handlers.clear()
        
        # Create formatters using ASCII characters only
        # Format: YYYY-MM-DD HH:MM:SS | LEVEL | Component | Message
        log_format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        date_format = "%Y-%m-%d %H:%M:%S"
        formatter = logging.Formatter(log_format, datefmt=date_format)
        
        # File handler
        try:
            file_handler = logging.FileHandler(log_path, encoding='utf-8')
            file_handler.setLevel(getattr(logging, self.log_level))
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
        except OSError as e:
            print(f"[FAIL] Cannot create log file {log_path}: {e}")
            raise
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, self.log_level))
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        # Log initialization
        self.logger.info("=" * 70)
        self.logger.info("DNS-Qualys Comparison Application")
        self.logger.info("Log file: %s", log_path)
        self.logger.info("Log level: %s", self.log_level)
        self.logger.info("=" * 70)
        
        return self.logger
    
    def get_log_filename(self) -> str:
        """
        Generate log filename using YYYYMMDD-HH-MM format.
        
        Returns:
            Filename string in format YYYYMMDD-HH-MM.log
            
        Example:
            20250128-14-30.log for January 28, 2025 at 2:30 PM
        """
        now = datetime.now()
        # Format: YYYYMMDD-HH-MM where HH is 24-hour format
        filename = now.strftime("%Y%m%d-%H-%M.log")
        return filename
    
    def get_logger(self) -> logging.Logger:
        """
        Get the configured logger instance.
        
        Returns:
            Logger instance
            
        Raises:
            RuntimeError: If setup_logging() has not been called
        """
        if self.logger is None:
            raise RuntimeError("Logger not initialized. Call setup_logging() first.")
        return self.logger
    
    def log_error(self, component: str, error_message: str, exception: Optional[Exception] = None) -> None:
        """
        Log an error with component context.
        
        Ensures all error logs include timestamp, component name, and error message.
        
        Args:
            component: Name of the component where the error occurred
            error_message: Description of the error
            exception: Optional exception object for additional context
            
        Example:
            logger.log_error("SQLRetriever", "Failed to connect to database", exc)
        """
        if self.logger is None:
            raise RuntimeError("Logger not initialized. Call setup_logging() first.")
        
        # Create a child logger with the component name for context
        component_logger = self.logger.getChild(component)
        
        if exception:
            # Log with exception traceback
            component_logger.error("%s: %s", error_message, str(exception), exc_info=True)
        else:
            component_logger.error("%s", error_message)
    
    def log_warning(self, component: str, warning_message: str) -> None:
        """
        Log a warning with component context.
        
        Args:
            component: Name of the component where the warning occurred
            warning_message: Description of the warning
            
        Example:
            logger.log_warning("DNSQuery", "PTR query timeout for IP 192.168.1.1")
        """
        if self.logger is None:
            raise RuntimeError("Logger not initialized. Call setup_logging() first.")
        
        component_logger = self.logger.getChild(component)
        component_logger.warning("%s", warning_message)
    
    def log_info(self, component: str, info_message: str) -> None:
        """
        Log an informational message with component context.
        
        Args:
            component: Name of the component logging the message
            info_message: Informational message
            
        Example:
            logger.log_info("ComparisonEngine", "Processing 150 records")
        """
        if self.logger is None:
            raise RuntimeError("Logger not initialized. Call setup_logging() first.")
        
        component_logger = self.logger.getChild(component)
        component_logger.info("%s", info_message)
    
    def log_debug(self, component: str, debug_message: str) -> None:
        """
        Log a debug message with component context.
        
        Args:
            component: Name of the component logging the message
            debug_message: Debug message
            
        Example:
            logger.log_debug("ConfigManager", "Loaded SQL config: server=awe-sql02-pd")
        """
        if self.logger is None:
            raise RuntimeError("Logger not initialized. Call setup_logging() first.")
        
        component_logger = self.logger.getChild(component)
        component_logger.debug("%s", debug_message)
