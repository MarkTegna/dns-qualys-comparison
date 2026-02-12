#!/usr/bin/env python3
"""
Version Management Script for DNS-Qualys Comparison Application

This script manages version numbers following the format: MAJOR.MINOR.PATCH[LETTER]

Usage:
    python increment_build.py --auto    # Automatic build (increment letter suffix)
    python increment_build.py --user    # User build (remove letter, increment PATCH)
    python increment_build.py --major   # Increment MAJOR version
    python increment_build.py --minor   # Increment MINOR version

Version Rules:
- Initial version: 0.0.1
- Automatic builds: increment letter suffix (0.0.1 -> 0.0.1a -> 0.0.1b)
- User builds: remove letter, increment PATCH (0.0.1b -> 0.0.2)
- Letter overflow (z): internal PATCH++ and reset to 'a'
- MAJOR/MINOR increments: only on explicit instruction

Author: Mark Oldham
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path


VERSION_FILE = Path("src/__version__.py")


def read_current_version():
    """Read the current version from __version__.py"""
    if not VERSION_FILE.exists():
        print(f"Error: Version file not found: {VERSION_FILE}")
        sys.exit(1)
    
    content = VERSION_FILE.read_text()
    match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
    
    if not match:
        print(f"Error: Could not find version in {VERSION_FILE}")
        sys.exit(1)
    
    return match.group(1)


def parse_version(version_str):
    """Parse version string into components: (major, minor, patch, letter)"""
    pattern = r'^(\d+)\.(\d+)\.(\d+)([a-z]?)$'
    match = re.match(pattern, version_str)
    
    if not match:
        print(f"Error: Invalid version format: {version_str}")
        print("Expected format: MAJOR.MINOR.PATCH[LETTER]")
        sys.exit(1)
    
    major, minor, patch, letter = match.groups()
    return int(major), int(minor), int(patch), letter


def format_version(major, minor, patch, letter=''):
    """Format version components into version string"""
    version = f"{major}.{minor}.{patch}"
    if letter:
        version += letter
    return version


def increment_automatic(version_str):
    """Increment version for automatic build (add/increment letter suffix)"""
    major, minor, patch, letter = parse_version(version_str)
    
    if not letter:
        # No letter yet, add 'a'
        new_letter = 'a'
    elif letter == 'z':
        # Letter overflow: increment patch and reset to 'a'
        patch += 1
        new_letter = 'a'
        print(f"Letter overflow detected. Incrementing PATCH to {patch}")
    else:
        # Increment letter
        new_letter = chr(ord(letter) + 1)
    
    return format_version(major, minor, patch, new_letter)


def increment_user(version_str):
    """Increment version for user build (remove letter, increment PATCH)"""
    major, minor, patch, letter = parse_version(version_str)
    
    # Remove letter and increment PATCH
    patch += 1
    
    return format_version(major, minor, patch)


def increment_major(version_str):
    """Increment MAJOR version, reset MINOR and PATCH"""
    major, minor, patch, letter = parse_version(version_str)
    
    major += 1
    minor = 0
    patch = 0
    
    return format_version(major, minor, patch)


def increment_minor(version_str):
    """Increment MINOR version, reset PATCH"""
    major, minor, patch, letter = parse_version(version_str)
    
    minor += 1
    patch = 0
    
    return format_version(major, minor, patch)


def write_version(new_version):
    """Write the new version to __version__.py"""
    compile_date = datetime.now().strftime("%Y-%m-%d")
    
    content = f'''"""Version metadata for DNS-Qualys Comparison Application"""

from datetime import datetime

__version__ = "{new_version}"
__author__ = "Mark Oldham"
__compile_date__ = "{compile_date}"
'''
    
    VERSION_FILE.write_text(content)
    print(f"Updated {VERSION_FILE} with version {new_version}")


def main():
    parser = argparse.ArgumentParser(
        description="Version management for DNS-Qualys Comparison Application",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python increment_build.py --auto    # Development/troubleshooting build
  python increment_build.py --user    # Final testing build
  python increment_build.py --major   # Major version release
  python increment_build.py --minor   # Minor version release
        """
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--auto', action='store_true',
                      help='Automatic build (increment letter suffix)')
    group.add_argument('--user', action='store_true',
                      help='User build (remove letter, increment PATCH)')
    group.add_argument('--major', action='store_true',
                      help='Increment MAJOR version')
    group.add_argument('--minor', action='store_true',
                      help='Increment MINOR version')
    
    args = parser.parse_args()
    
    # Read current version
    current_version = read_current_version()
    print(f"Current version: {current_version}")
    
    # Determine new version based on build type
    if args.auto:
        new_version = increment_automatic(current_version)
        build_type = "Automatic"
    elif args.user:
        new_version = increment_user(current_version)
        build_type = "User"
    elif args.major:
        new_version = increment_major(current_version)
        build_type = "Major"
    else:  # args.minor
        new_version = increment_minor(current_version)
        build_type = "Minor"
    
    print(f"{build_type} build: {current_version} -> {new_version}")
    
    # Write new version
    write_version(new_version)
    
    print(f"\nVersion updated successfully!")
    print(f"Next steps:")
    if args.auto:
        print("  - This is a development build (no distribution artifacts)")
    elif args.user:
        print("  - Run build_executable.py to create distribution")
        print("  - Push to GitHub only if explicitly instructed")
    else:
        print("  - Run build_executable.py to create distribution")
        print("  - Update CHANGELOG.md")
        print("  - Push to GitHub only if explicitly instructed")


if __name__ == "__main__":
    main()
