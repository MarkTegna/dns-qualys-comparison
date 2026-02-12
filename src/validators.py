"""
Data validation utilities for DNS-Qualys Comparison Application.

This module provides validation functions for IP addresses, hostnames, and other data types.

Author: Mark Oldham
"""

import ipaddress
from typing import Optional


def validate_ipv4(ip_string: str) -> bool:
    """
    Validate if a string is a valid IPv4 address.
    
    Accepts valid IPv4 addresses with four octets (0-255) separated by dots.
    Rejects invalid formats including:
    - Non-numeric octets
    - Octets outside 0-255 range
    - Wrong number of octets
    - Empty or None values
    
    Args:
        ip_string: String to validate as IPv4 address
        
    Returns:
        True if valid IPv4 address, False otherwise
        
    Examples:
        >>> validate_ipv4("192.168.1.1")
        True
        >>> validate_ipv4("256.1.1.1")
        False
        >>> validate_ipv4("192.168.1")
        False
        >>> validate_ipv4("")
        False
    """
    if not ip_string or not isinstance(ip_string, str):
        return False
    
    try:
        # Use ipaddress module for robust validation
        ipaddress.IPv4Address(ip_string)
        return True
    except (ipaddress.AddressValueError, ValueError):
        return False


def validate_hostname(hostname: str) -> bool:
    """
    Validate if a string is a valid hostname.
    
    Accepts hostnames with:
    - Alphanumeric characters
    - Hyphens, underscores
    - Dots (for FQDNs)
    
    Rejects:
    - Empty or None values
    - Hostnames starting or ending with hyphen
    - Invalid special characters
    
    Args:
        hostname: String to validate as hostname
        
    Returns:
        True if valid hostname, False otherwise
        
    Examples:
        >>> validate_hostname("server01")
        True
        >>> validate_hostname("web-server.example.com")
        True
        >>> validate_hostname("")
        False
    """
    if not hostname or not isinstance(hostname, str):
        return False
    
    # Check for empty string after stripping whitespace
    if not hostname.strip():
        return False
    
    # Basic hostname validation
    # Allow alphanumeric, hyphens, underscores, and dots
    # Each label (part between dots) should not start or end with hyphen
    labels = hostname.split('.')
    
    for label in labels:
        if not label:  # Empty label (e.g., "host..com")
            return False
        if label.startswith('-') or label.endswith('-'):
            return False
        # Check if label contains only valid characters
        for char in label:
            if not (char.isalnum() or char in '-_'):
                return False
    
    return True


def is_null_or_empty(value: Optional[str]) -> bool:
    """
    Check if a value is None, empty string, or whitespace-only.
    
    Args:
        value: Value to check
        
    Returns:
        True if value is None, empty, or whitespace-only
        
    Examples:
        >>> is_null_or_empty(None)
        True
        >>> is_null_or_empty("")
        True
        >>> is_null_or_empty("   ")
        True
        >>> is_null_or_empty("valid")
        False
    """
    if value is None:
        return True
    if not isinstance(value, str):
        return False
    return not value.strip()
