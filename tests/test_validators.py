"""
Unit tests for validators module.

Tests IP address validation, hostname validation, and null/empty value checking.

Author: Mark Oldham
"""

from src.validators import validate_ipv4, validate_hostname, is_null_or_empty


class TestValidateIPv4:
    """Test cases for IPv4 address validation."""
    
    def test_valid_ipv4_addresses(self):
        """Test that valid IPv4 addresses are accepted."""
        valid_ips = [
            "0.0.0.0",
            "192.168.1.1",
            "10.0.0.1",
            "172.16.0.1",
            "255.255.255.255",
            "8.8.8.8",
            "1.2.3.4",
        ]
        for ip in valid_ips:
            assert validate_ipv4(ip), f"Expected {ip} to be valid"
    
    def test_invalid_ipv4_octets_out_of_range(self):
        """Test that IP addresses with octets > 255 are rejected."""
        invalid_ips = [
            "256.1.1.1",
            "1.256.1.1",
            "1.1.256.1",
            "1.1.1.256",
            "300.168.1.1",
            "192.168.1.300",
        ]
        for ip in invalid_ips:
            assert not validate_ipv4(ip), f"Expected {ip} to be invalid"
    
    def test_invalid_ipv4_wrong_number_of_octets(self):
        """Test that IP addresses with wrong number of octets are rejected."""
        invalid_ips = [
            "192.168.1",
            "192.168",
            "192",
            "192.168.1.1.1",
            "1.2.3.4.5",
        ]
        for ip in invalid_ips:
            assert not validate_ipv4(ip), f"Expected {ip} to be invalid"
    
    def test_invalid_ipv4_non_numeric(self):
        """Test that IP addresses with non-numeric octets are rejected."""
        invalid_ips = [
            "abc.def.ghi.jkl",
            "192.168.1.abc",
            "192.168.x.1",
            "a.b.c.d",
        ]
        for ip in invalid_ips:
            assert not validate_ipv4(ip), f"Expected {ip} to be invalid"
    
    def test_invalid_ipv4_empty_and_none(self):
        """Test that empty strings and None are rejected."""
        assert not validate_ipv4("")
        assert not validate_ipv4(None)
    
    def test_invalid_ipv4_special_characters(self):
        """Test that IP addresses with special characters are rejected."""
        invalid_ips = [
            "192.168.1.1/24",
            "192.168.1.1:80",
            "192.168.1.1-10",
            "192.168.1.*",
        ]
        for ip in invalid_ips:
            assert not validate_ipv4(ip), f"Expected {ip} to be invalid"
    
    def test_invalid_ipv4_whitespace(self):
        """Test that IP addresses with whitespace are rejected."""
        invalid_ips = [
            " 192.168.1.1",
            "192.168.1.1 ",
            "192. 168.1.1",
            "192.168. 1.1",
        ]
        for ip in invalid_ips:
            assert not validate_ipv4(ip), f"Expected {ip} to be invalid"
    
    def test_invalid_ipv4_negative_numbers(self):
        """Test that IP addresses with negative numbers are rejected."""
        invalid_ips = [
            "-1.168.1.1",
            "192.-168.1.1",
            "192.168.-1.1",
            "192.168.1.-1",
        ]
        for ip in invalid_ips:
            assert not validate_ipv4(ip), f"Expected {ip} to be invalid"


class TestValidateHostname:
    """Test cases for hostname validation."""
    
    def test_valid_hostnames(self):
        """Test that valid hostnames are accepted."""
        valid_hostnames = [
            "server01",
            "web-server",
            "db_server",
            "host123",
            "my-server-01",
            "server_with_underscore",
        ]
        for hostname in valid_hostnames:
            assert validate_hostname(hostname), f"Expected {hostname} to be valid"
    
    def test_valid_fqdns(self):
        """Test that valid FQDNs are accepted."""
        valid_fqdns = [
            "server.example.com",
            "web-server.example.com",
            "db01.internal.company.com",
            "host-01.subdomain.example.org",
        ]
        for fqdn in valid_fqdns:
            assert validate_hostname(fqdn), f"Expected {fqdn} to be valid"
    
    def test_valid_hostnames_with_numbers(self):
        """Test that hostnames with numbers are accepted."""
        valid_hostnames = [
            "server123",
            "web01",
            "db2",
            "host-01-prod",
        ]
        for hostname in valid_hostnames:
            assert validate_hostname(hostname), f"Expected {hostname} to be valid"
    
    def test_invalid_hostname_empty_and_none(self):
        """Test that empty strings and None are rejected."""
        assert not validate_hostname("")
        assert not validate_hostname(None)
        assert not validate_hostname("   ")
    
    def test_invalid_hostname_starting_with_hyphen(self):
        """Test that hostnames starting with hyphen are rejected."""
        invalid_hostnames = [
            "-server",
            "-web-server",
        ]
        for hostname in invalid_hostnames:
            assert not validate_hostname(hostname), f"Expected {hostname} to be invalid"
    
    def test_invalid_hostname_ending_with_hyphen(self):
        """Test that hostnames ending with hyphen are rejected."""
        invalid_hostnames = [
            "server-",
            "web-server-",
        ]
        for hostname in invalid_hostnames:
            assert not validate_hostname(hostname), f"Expected {hostname} to be invalid"
    
    def test_invalid_hostname_empty_labels(self):
        """Test that hostnames with empty labels are rejected."""
        invalid_hostnames = [
            "server..com",
            ".server.com",
            "server.com.",
        ]
        for hostname in invalid_hostnames:
            assert not validate_hostname(hostname), f"Expected {hostname} to be invalid"
    
    def test_valid_hostname_special_characters(self):
        """Test that hostnames with valid special characters are accepted."""
        # Hyphens and underscores should be accepted
        valid_hostnames = [
            "web-server",
            "db_server",
            "host-01_prod",
        ]
        for hostname in valid_hostnames:
            assert validate_hostname(hostname), f"Expected {hostname} to be valid"


class TestIsNullOrEmpty:
    """Test cases for null/empty value checking."""
    
    def test_none_value(self):
        """Test that None is detected as null/empty."""
        assert is_null_or_empty(None)
    
    def test_empty_string(self):
        """Test that empty string is detected as null/empty."""
        assert is_null_or_empty("")
    
    def test_whitespace_only(self):
        """Test that whitespace-only strings are detected as null/empty."""
        assert is_null_or_empty("   ")
        assert is_null_or_empty("\t")
        assert is_null_or_empty("\n")
        assert is_null_or_empty("  \t\n  ")
    
    def test_valid_strings(self):
        """Test that non-empty strings are not detected as null/empty."""
        assert not is_null_or_empty("valid")
        assert not is_null_or_empty("  valid  ")
        assert not is_null_or_empty("a")
    
    def test_non_string_values(self):
        """Test that non-string values are handled correctly."""
        # Non-string, non-None values should return False
        assert not is_null_or_empty(123)
        assert not is_null_or_empty(0)
        assert not is_null_or_empty([])
        assert not is_null_or_empty({})
