#!/usr/bin/env python3
"""
Test runner for Family Superhero Adventure Creator

This script runs all tests and provides coverage reports.
Usage:
    python run_tests.py              # Run all tests
    python run_tests.py --coverage   # Run with coverage report
    python run_tests.py --verbose    # Run with verbose output
"""

import sys
import subprocess
import argparse
import os

def run_command(cmd, description):
    """Run a command and handle errors"""
    print(f"\n{'='*60}")
    print(f"🧪 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("Warnings/Info:")
            print(result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running: {cmd}")
        print(f"Exit code: {e.returncode}")
        if e.stdout:
            print("STDOUT:")
            print(e.stdout)
        if e.stderr:
            print("STDERR:")
            print(e.stderr)
        return False

def install_test_dependencies():
    """Install test dependencies if needed"""
    print("📦 Installing test dependencies...")
    return run_command("pip install -r test_requirements.txt", "Installing test dependencies")

def run_tests(verbose=False, coverage=False):
    """Run the test suite"""
    success = True
    
    # Check if pytest is installed
    try:
        import pytest
    except ImportError:
        print("❌ pytest not found. Installing test dependencies...")
        if not install_test_dependencies():
            return False
    
    # Build pytest command
    cmd_parts = ["python", "-m", "pytest"]
    
    if verbose:
        cmd_parts.append("-v")
    
    if coverage:
        cmd_parts.extend([
            "--cov=app",
            "--cov=generate_hero_profiles",
            "--cov=generate_comic_script", 
            "--cov=generate_trading_card",
            "--cov-report=html",
            "--cov-report=term-missing"
        ])
    
    cmd_parts.append("tests/")
    
    cmd = " ".join(cmd_parts)
    success = run_command(cmd, "Running Test Suite")
    
    if coverage and success:
        print("\n📊 Coverage report generated in htmlcov/index.html")
    
    return success

def run_linting():
    """Run code linting (optional)"""
    print("\n🔍 Running code quality checks...")
    
    # Try to run flake8 if available
    try:
        result = subprocess.run(["flake8", "--version"], capture_output=True)
        if result.returncode == 0:
            return run_command("flake8 app.py generate_*.py --max-line-length=120", "Code Quality Check")
    except FileNotFoundError:
        print("ℹ️  flake8 not found, skipping code quality checks")
    
    return True

def main():
    parser = argparse.ArgumentParser(description="Run tests for Family Superhero Adventure Creator")
    parser.add_argument("--coverage", action="store_true", help="Generate coverage report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose test output")
    parser.add_argument("--lint", action="store_true", help="Run code linting")
    parser.add_argument("--install-deps", action="store_true", help="Install test dependencies only")
    
    args = parser.parse_args()
    
    print("🦸‍♀️ Family Superhero Adventure Creator - Test Suite 🦸‍♂️")
    print("=" * 60)
    
    if args.install_deps:
        success = install_test_dependencies()
        sys.exit(0 if success else 1)
    
    all_success = True
    
    # Run tests
    if not run_tests(verbose=args.verbose, coverage=args.coverage):
        all_success = False
    
    # Run linting if requested
    if args.lint:
        if not run_linting():
            all_success = False
    
    # Final summary
    print(f"\n{'='*60}")
    if all_success:
        print("🎉 All tests passed! Your superhero app is ready for action!")
    else:
        print("❌ Some tests failed. Check the output above for details.")
    print(f"{'='*60}")
    
    sys.exit(0 if all_success else 1)

if __name__ == "__main__":
    main() 