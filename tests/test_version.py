"""Unit tests for build metadata in __version__.py"""

import re
import pytest
from src.__version__ import __version__, __author__, __compile_date__


class TestVersionMetadata:
    """Test suite for version metadata validation"""
    
    def test_version_format_valid(self):
        """Test that version number follows MAJOR.MINOR.PATCH[LETTER] format"""
        # Valid formats: 0.0.1, 1.2.15, 0.0.1a, 0.0.1b, etc.
        version_pattern = r'^\d+\.\d+\.\d+[a-z]?$'
        
        assert re.match(version_pattern, __version__), \
            f"Version '{__version__}' does not match format MAJOR.MINOR.PATCH[LETTER]"
    
    def test_version_components_valid(self):
        """Test that version components are valid numbers"""
        # Remove optional letter suffix
        version_without_letter = re.sub(r'[a-z]$', '', __version__)
        parts = version_without_letter.split('.')
        
        assert len(parts) == 3, "Version must have exactly 3 numeric components"
        
        # Verify each part is a valid integer
        for part in parts:
            assert part.isdigit(), f"Version component '{part}' is not a valid number"
            assert int(part) >= 0, f"Version component '{part}' must be non-negative"
    
    def test_version_letter_suffix_valid(self):
        """Test that optional letter suffix is lowercase single letter"""
        # Check if version has a letter suffix
        if re.search(r'[a-z]$', __version__):
            letter = __version__[-1]
            assert letter.islower(), "Version letter suffix must be lowercase"
            assert letter.isalpha(), "Version letter suffix must be alphabetic"
    
    def test_author_present(self):
        """Test that author information is present and correct"""
        assert __author__ is not None, "Author information must be present"
        assert isinstance(__author__, str), "Author must be a string"
        assert len(__author__.strip()) > 0, "Author cannot be empty"
        assert __author__ == "Mark Oldham", "Author must be 'Mark Oldham'"
    
    def test_compile_date_present(self):
        """Test that compile date is present"""
        assert __compile_date__ is not None, "Compile date must be present"
        assert isinstance(__compile_date__, str), "Compile date must be a string"
        assert len(__compile_date__.strip()) > 0, "Compile date cannot be empty"
    
    def test_compile_date_format(self):
        """Test that compile date follows YYYY-MM-DD format"""
        date_pattern = r'^\d{4}-\d{2}-\d{2}$'
        
        assert re.match(date_pattern, __compile_date__), \
            f"Compile date '{__compile_date__}' does not match format YYYY-MM-DD"
    
    def test_compile_date_components_valid(self):
        """Test that compile date components are valid"""
        parts = __compile_date__.split('-')
        
        assert len(parts) == 3, "Compile date must have exactly 3 components (YYYY-MM-DD)"
        
        year, month, day = parts
        
        # Validate year (reasonable range)
        assert year.isdigit(), "Year must be numeric"
        year_int = int(year)
        assert 2020 <= year_int <= 2100, f"Year {year_int} is outside reasonable range"
        
        # Validate month
        assert month.isdigit(), "Month must be numeric"
        month_int = int(month)
        assert 1 <= month_int <= 12, f"Month {month_int} must be between 1 and 12"
        
        # Validate day
        assert day.isdigit(), "Day must be numeric"
        day_int = int(day)
        assert 1 <= day_int <= 31, f"Day {day_int} must be between 1 and 31"
    
    def test_all_metadata_fields_exist(self):
        """Test that all required metadata fields exist and are non-empty"""
        # Check __version__
        assert __version__ is not None, "__version__ must exist"
        assert isinstance(__version__, str), "__version__ must be a string"
        assert len(__version__.strip()) > 0, "__version__ cannot be empty"
        
        # Check __author__
        assert __author__ is not None, "__author__ must exist"
        assert isinstance(__author__, str), "__author__ must be a string"
        assert len(__author__.strip()) > 0, "__author__ cannot be empty"
        
        # Check __compile_date__
        assert __compile_date__ is not None, "__compile_date__ must exist"
        assert isinstance(__compile_date__, str), "__compile_date__ must be a string"
        assert len(__compile_date__.strip()) > 0, "__compile_date__ cannot be empty"


class TestVersionExamples:
    """Test suite for specific version format examples"""
    
    def test_initial_version_format(self):
        """Test that initial version 0.0.1 is valid"""
        test_version = "0.0.1"
        version_pattern = r'^\d+\.\d+\.\d+[a-z]?$'
        assert re.match(version_pattern, test_version)
    
    def test_automatic_build_version_format(self):
        """Test that automatic build versions (with letter suffix) are valid"""
        test_versions = ["0.0.1a", "0.0.1b", "0.4.13c", "1.2.15z"]
        version_pattern = r'^\d+\.\d+\.\d+[a-z]?$'
        
        for version in test_versions:
            assert re.match(version_pattern, version), \
                f"Automatic build version '{version}' is invalid"
    
    def test_user_build_version_format(self):
        """Test that user build versions (no letter suffix) are valid"""
        test_versions = ["0.0.2", "0.4.14", "1.0.0", "2.5.10"]
        version_pattern = r'^\d+\.\d+\.\d+[a-z]?$'
        
        for version in test_versions:
            assert re.match(version_pattern, version), \
                f"User build version '{version}' is invalid"
    
    def test_invalid_version_formats(self):
        """Test that invalid version formats are rejected"""
        invalid_versions = [
            "1.2",           # Too few components
            "1.2.3.4",       # Too many components
            "1.2.3A",        # Uppercase letter
            "1.2.3ab",       # Multiple letters
            "1.2.3-beta",    # Hyphen separator
            "v1.2.3",        # Prefix
            "1.2.x",         # Non-numeric component
        ]
        version_pattern = r'^\d+\.\d+\.\d+[a-z]?$'
        
        for version in invalid_versions:
            assert not re.match(version_pattern, version), \
                f"Invalid version '{version}' should not match pattern"
