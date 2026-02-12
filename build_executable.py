#!/usr/bin/env python3
"""
Build Script for DNS-Qualys Comparison Application

This script packages the application as a Windows executable using PyInstaller
and creates a distribution zip file with the version number in the filename.

Build Process:
1. Clear Python cache (must be done before building)
2. Build executable with PyInstaller
3. Create zip file with version number

Usage:
    python build_executable.py

Requirements:
    - PyInstaller must be installed: pip install pyinstaller
    - clear_python_cache.ps1 must be run before building

Author: Mark Oldham
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
import zipfile
from datetime import datetime


# Project configuration
PROJECT_NAME = "dns-qualys-comparison"
MAIN_SCRIPT = "src/main.py"
VERSION_FILE = "src/__version__.py"
DIST_DIR = Path("dist")
BUILD_DIR = Path("build")
ARCHIVE_DIR = Path("archives")


def get_version():
    """Read version from __version__.py"""
    if not Path(VERSION_FILE).exists():
        print(f"Error: Version file not found: {VERSION_FILE}")
        sys.exit(1)
    
    # Import version module
    import importlib.util
    spec = importlib.util.spec_from_file_location("version", VERSION_FILE)
    version_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(version_module)
    
    return version_module.__version__


def check_cache_cleared():
    """Check if Python cache has been cleared"""
    cache_dirs = list(Path(".").rglob("__pycache__"))
    pyc_files = list(Path(".").rglob("*.pyc"))
    
    if cache_dirs or pyc_files:
        print("WARNING: Python cache not cleared!")
        print("Found cached files:")
        for cache_dir in cache_dirs[:5]:  # Show first 5
            print(f"  - {cache_dir}")
        if len(cache_dirs) > 5:
            print(f"  ... and {len(cache_dirs) - 5} more __pycache__ directories")
        
        print("\nRecommendation: Run clear_python_cache.ps1 before building:")
        print("  .\\clear_python_cache.ps1")
        print("\nContinuing with build...")


def clean_build_dirs():
    """Clean previous build and dist directories"""
    print("Cleaning previous build directories...")
    
    if BUILD_DIR.exists():
        try:
            shutil.rmtree(BUILD_DIR)
            print(f"  Removed {BUILD_DIR}")
        except PermissionError:
            print(f"  Warning: Could not remove {BUILD_DIR} (in use), will continue anyway")
    
    if DIST_DIR.exists():
        try:
            shutil.rmtree(DIST_DIR)
            print(f"  Removed {DIST_DIR}")
        except PermissionError:
            print(f"  Warning: Could not remove {DIST_DIR} (in use), will overwrite files")


def build_executable(version):
    """Build executable using PyInstaller"""
    print(f"\nBuilding executable for version {version}...")
    
    # PyInstaller command
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile",  # Single executable file
        "--name", PROJECT_NAME,
        "--clean",
        "--noconfirm",
        f"--add-data=config.ini{os.pathsep}.",  # Include config.ini
        MAIN_SCRIPT
    ]
    
    print(f"Running: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(result.stdout)
        print(f"\nExecutable built successfully: {DIST_DIR / f'{PROJECT_NAME}.exe'}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error building executable:")
        print(e.stdout)
        print(e.stderr)
        return False


def create_distribution_zip(version):
    """Create distribution zip file with version number"""
    print(f"\nCreating distribution zip...")
    
    # Create archives directory if it doesn't exist
    ARCHIVE_DIR.mkdir(exist_ok=True)
    
    # Zip filename with version
    zip_filename = ARCHIVE_DIR / f"{PROJECT_NAME}-{version}.zip"
    
    # Files to include in distribution
    exe_file = DIST_DIR / f"{PROJECT_NAME}.exe"
    config_file = Path("config.ini")
    
    if not exe_file.exists():
        print(f"Error: Executable not found: {exe_file}")
        return False
    
    # Create zip file
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        # Add executable
        zipf.write(exe_file, f"{PROJECT_NAME}.exe")
        print(f"  Added: {PROJECT_NAME}.exe")
        
        # Add config file if it exists
        if config_file.exists():
            zipf.write(config_file, "config.ini")
            print(f"  Added: config.ini")
        
        # Add README if it exists
        readme_file = Path("README.md")
        if readme_file.exists():
            zipf.write(readme_file, "README.md")
            print(f"  Added: README.md")
    
    print(f"\nDistribution created: {zip_filename}")
    print(f"Size: {zip_filename.stat().st_size / 1024 / 1024:.2f} MB")
    
    return True


def main():
    print("=" * 60)
    print("DNS-Qualys Comparison Application - Build Script")
    print("=" * 60)
    
    # Get version
    version = get_version()
    print(f"\nVersion: {version}")
    print(f"Build Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    # Check if cache is cleared
    check_cache_cleared()
    
    # Clean previous builds
    clean_build_dirs()
    
    # Build executable
    if not build_executable(version):
        print("\nBuild failed!")
        sys.exit(1)
    
    # Create distribution zip
    if not create_distribution_zip(version):
        print("\nDistribution creation failed!")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Build completed successfully!")
    print("=" * 60)
    print(f"\nDistribution file: archives/{PROJECT_NAME}-{version}.zip")
    print("\nNext steps:")
    print("  1. Test the executable in dist/ directory")
    print("  2. Extract and test the zip file from archives/")
    print("  3. Push to GitHub only if explicitly instructed")


if __name__ == "__main__":
    main()
