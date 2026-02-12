"""
SQL Data Retriever Module

Handles connection to SQL Server database and retrieval of host records
from the Qualys database.

Author: Mark Oldham
"""

from dataclasses import dataclass
import logging
from typing import List, Optional

import pyodbc

from src.config_manager import SQLConfig
from src.validators import validate_ipv4


@dataclass
class HostRecord:
    """
    Represents a host record from the SQL database.

    Attributes:
        ip_address: IPv4 address of the host
        hostname: Short hostname
        fqdn: Fully qualified domain name
    """
    ip_address: str
    hostname: str
    fqdn: str

    def get_short_name(self) -> str:
        """
        Extract short name from FQDN.

        Returns the substring before the first dot character,
        converted to lowercase. If FQDN is empty or None,
        returns empty string.

        Returns:
            Short name (lowercase) or empty string
        """
        if not self.fqdn:
            return ""
        return self.fqdn.split('.')[0].lower()


class SQLConnectionError(Exception):
    """Raised when SQL connection fails"""


class SQLDataRetriever:
    """
    Manages SQL Server database connections and host record retrieval.
    
    Uses pyodbc for SQL Server connectivity and handles connection errors
    gracefully with comprehensive logging.
    """
    
    def __init__(self, config: SQLConfig, logger: logging.Logger):
        """
        Initialize SQL Data Retriever.
        
        Args:
            config: SQLConfig object with database connection parameters
            logger: Logger instance for logging connection attempts and errors
        """
        self.config = config
        self.logger = logger.getChild("SQLRetriever")
        self.connection: Optional[pyodbc.Connection] = None
        self.cursor: Optional[pyodbc.Cursor] = None
    
    def connect(self) -> bool:
        """
        Connect to SQL Server database.
        
        Attempts to establish a connection using the provided configuration.
        Logs connection attempts and failures with detailed information.
        
        Returns:
            True if connection successful
            
        Raises:
            SQLConnectionError: If connection fails
        """
        # Build connection string
        if self.config.username and self.config.password:
            # SQL Server authentication
            connection_string = (
                f"DRIVER={{SQL Server}};"
                f"SERVER={self.config.server},{self.config.port};"
                f"DATABASE={self.config.database};"
                f"UID={self.config.username};"
                f"PWD={self.config.password};"
                f"Connection Timeout={self.config.timeout};"
            )
            auth_method = "SQL Server authentication"
        else:
            # Windows authentication
            connection_string = (
                f"DRIVER={{SQL Server}};"
                f"SERVER={self.config.server},{self.config.port};"
                f"DATABASE={self.config.database};"
                f"Trusted_Connection=yes;"
                f"Connection Timeout={self.config.timeout};"
            )
            auth_method = "Windows authentication"
        
        # Log connection attempt (without password)
        self.logger.info(
            f"Attempting to connect to SQL Server: "
            f"server={self.config.server}, "
            f"database={self.config.database}, "
            f"port={self.config.port}, "
            f"auth={auth_method}"
        )
        
        try:
            # Attempt connection
            self.connection = pyodbc.connect(connection_string)
            self.cursor = self.connection.cursor()
            
            # Log success
            self.logger.info(
                f"Successfully connected to SQL Server: "
                f"{self.config.server}/{self.config.database}"
            )
            
            return True
            
        except pyodbc.Error as e:
            # Log detailed error information
            error_msg = (
                f"Failed to connect to SQL Server: "
                f"server={self.config.server}, "
                f"database={self.config.database}, "
                f"port={self.config.port}"
            )
            self.logger.error(f"{error_msg}: {str(e)}", exc_info=True)
            
            # Raise custom exception with context
            raise SQLConnectionError(
                f"{error_msg}. Error: {str(e)}"
            ) from e
    
    def disconnect(self) -> None:
        """
        Disconnect from SQL Server database.
        
        Closes cursor and connection if they exist. Logs disconnection.
        Safe to call even if not connected.
        """
        try:
            if self.cursor:
                self.cursor.close()
                self.cursor = None
                self.logger.debug("Closed database cursor")
            
            if self.connection:
                self.connection.close()
                self.connection = None
                self.logger.info("Disconnected from SQL Server")
                
        except pyodbc.Error as e:
            self.logger.warning(f"Error during disconnect: {str(e)}")

    def retrieve_hosts(self) -> List[HostRecord]:
        """
        Retrieve host records from the SQL database.

        Executes a SQL query to retrieve distinct IP addresses, hostnames,
        and FQDNs from the AssetHost_HOST table. Validates IP addresses
        and skips invalid records with warning logs.

        Returns:
            List of HostRecord objects with valid IP addresses

        Raises:
            SQLConnectionError: If not connected to database
            Exception: If query execution fails
        """
        if not self.connection or not self.cursor:
            raise SQLConnectionError("Not connected to database. Call connect() first.")

        # Build SQL query
        query = f"""
            SELECT DISTINCT
                IP,
                HOSTNAME,
                FQDN
            FROM {self.config.table}
            WHERE IP IS NOT NULL
            ORDER BY IP
        """

        self.logger.info(f"Executing query to retrieve host records from {self.config.table}")

        try:
            # Execute query
            self.cursor.execute(query)
            rows = self.cursor.fetchall()

            self.logger.info(f"Retrieved {len(rows)} rows from database")

            # Process rows and validate
            host_records = []
            skipped_count = 0

            for row in rows:
                ip_address = row.IP
                hostname = row.HOSTNAME if row.HOSTNAME else ""
                fqdn = row.FQDN if row.FQDN else ""

                # Validate IP address
                if not validate_ipv4(ip_address):
                    self.logger.warning(
                        f"Skipping record with invalid IP address: '{ip_address}' "
                        f"(hostname: {hostname})"
                    )
                    skipped_count += 1
                    continue

                # Create HostRecord
                host_record = HostRecord(
                    ip_address=ip_address,
                    hostname=hostname,
                    fqdn=fqdn
                )
                host_records.append(host_record)

            # Log summary
            self.logger.info(
                f"Processed {len(host_records)} valid host records, "
                f"skipped {skipped_count} invalid records"
            )

            return host_records

        except pyodbc.Error as e:
            error_msg = f"Failed to execute query on {self.config.table}"
            self.logger.error(f"{error_msg}: {str(e)}", exc_info=True)
            raise Exception(f"{error_msg}. Error: {str(e)}") from e
