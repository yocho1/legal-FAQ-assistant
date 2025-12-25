#!/usr/bin/env python3
"""
Project Verification Script

Validates that all Phase 1 deliverables are present and functional.
"""

import os
import sys
from pathlib import Path
from typing import List, Tuple

# ANSI color codes
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'

def check_file_exists(path: str) -> Tuple[bool, str]:
    """Check if file exists."""
    file_path = Path(path)
    if file_path.exists():
        size = file_path.stat().st_size
        return True, f"{size} bytes"
    return False, "NOT FOUND"

def check_directory_exists(path: str) -> Tuple[bool, str]:
    """Check if directory exists."""
    dir_path = Path(path)
    if dir_path.exists() and dir_path.is_dir():
        file_count = len(list(dir_path.glob('*')))
        return True, f"{file_count} items"
    return False, "NOT FOUND"

def print_header(text: str) -> None:
    """Print formatted header."""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{text:^60}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")

def print_check(name: str, passed: bool, detail: str = "") -> None:
    """Print check result."""
    status = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
    detail_str = f" ({detail})" if detail else ""
    print(f"  {status} {name}{detail_str}")

def main() -> int:
    """Run verification checks."""
    
    print_header("LEGAL FAQ ASSISTANT - PHASE 1 VERIFICATION")
    
    all_passed = True
    
    # Check Python version
    print(f"{YELLOW}Environment Checks{RESET}")
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    python_ok = sys.version_info >= (3, 11)
    print_check(f"Python {python_version}", python_ok, "Need 3.11+")
    all_passed = all_passed and python_ok
    
    # Check source files
    print(f"\n{YELLOW}Source Code{RESET}")
    source_files = [
        ("src/data_pipeline/__init__.py", "Data Pipeline Package"),
        ("src/data_pipeline/secure_data_loader.py", "AES-256 Encryption Module"),
        ("src/data_pipeline/data_validator.py", "PII Detection & Validation"),
        ("src/__init__.py", "Main Package"),
        ("src/training/__init__.py", "Training Module"),
        ("src/inference/__init__.py", "Inference Module"),
        ("src/monitoring/__init__.py", "Monitoring Module"),
    ]
    
    for file_path, description in source_files:
        passed, detail = check_file_exists(file_path)
        print_check(description, passed, detail)
        all_passed = all_passed and passed
    
    # Check test files
    print(f"\n{YELLOW}Test Suite{RESET}")
    test_files = [
        ("tests/__init__.py", "Test Package"),
        ("tests/unit/__init__.py", "Unit Tests Package"),
        ("tests/unit/test_data_pipeline.py", "Data Pipeline Tests"),
        ("tests/integration/__init__.py", "Integration Tests Package"),
    ]
    
    for file_path, description in test_files:
        passed, detail = check_file_exists(file_path)
        print_check(description, passed, detail)
        all_passed = all_passed and passed
    
    # Check configuration files
    print(f"\n{YELLOW}Configuration Files{RESET}")
    config_files = [
        ("requirements.txt", "Python Dependencies"),
        ("pyproject.toml", "Project Configuration"),
        (".env.example", "Environment Template"),
        ("setup.sh", "Setup Script"),
    ]
    
    for file_path, description in config_files:
        passed, detail = check_file_exists(file_path)
        print_check(description, passed, detail)
        all_passed = all_passed and passed
    
    # Check Docker files
    print(f"\n{YELLOW}Docker & Deployment{RESET}")
    docker_files = [
        ("docker/Dockerfile.data-pipeline", "Data Pipeline Container"),
        ("docker/docker-compose.yml", "Compose Configuration"),
        ("docker/prometheus.yml", "Prometheus Configuration"),
    ]
    
    for file_path, description in docker_files:
        passed, detail = check_file_exists(file_path)
        print_check(description, passed, detail)
        all_passed = all_passed and passed
    
    # Check documentation
    print(f"\n{YELLOW}Documentation{RESET}")
    doc_files = [
        ("README.md", "Main README"),
        ("IMPLEMENTATION_SUMMARY.md", "Implementation Summary"),
        ("docs/DATA_PIPELINE.md", "Data Pipeline Guide"),
        ("docs/SECURITY.md", "Security Architecture"),
    ]
    
    for file_path, description in doc_files:
        passed, detail = check_file_exists(file_path)
        print_check(description, passed, detail)
        all_passed = all_passed and passed
    
    # Check directories
    print(f"\n{YELLOW}Directory Structure{RESET}")
    directories = [
        ("src", "Source Code"),
        ("tests", "Test Suite"),
        ("docker", "Docker Configuration"),
        ("kubernetes", "Kubernetes Manifests"),
        ("docs", "Documentation"),
    ]
    
    for dir_path, description in directories:
        passed, detail = check_directory_exists(dir_path)
        print_check(description, passed, detail)
        all_passed = all_passed and passed
    
    # Check file line counts
    print(f"\n{YELLOW}Code Metrics{RESET}")
    metrics = [
        ("src/data_pipeline/secure_data_loader.py", 450, "AES-256 Implementation"),
        ("src/data_pipeline/data_validator.py", 400, "PII Detection"),
        ("tests/unit/test_data_pipeline.py", 400, "Test Suite"),
    ]
    
    for file_path, min_lines, description in metrics:
        try:
            with open(file_path, 'r') as f:
                line_count = len(f.readlines())
            passed = line_count >= min_lines
            print_check(description, passed, f"{line_count} lines (min: {min_lines})")
            all_passed = all_passed and passed
        except FileNotFoundError:
            print_check(description, False, "File not found")
            all_passed = False
    
    # Check imports
    print(f"\n{YELLOW}Module Imports{RESET}")
    try:
        sys.path.insert(0, str(Path.cwd()))
        
        from src.data_pipeline import SecureDataLoader, DataValidator
        print_check("SecureDataLoader", True, "Imported successfully")
        print_check("DataValidator", True, "Imported successfully")
        
        # Try to initialize (without encryption key)
        os.environ["ENCRYPTION_KEY"] = "test-key-for-verification"
        loader = SecureDataLoader(enable_audit_logging=False)
        print_check("SecureDataLoader initialization", True, "Success")
        
        validator = DataValidator()
        print_check("DataValidator initialization", True, "Success")
        
    except Exception as e:
        print_check("Module imports", False, str(e))
        all_passed = False
    
    # Summary
    print_header("VERIFICATION SUMMARY")
    
    if all_passed:
        print(f"{GREEN}✓ All Phase 1 deliverables present and verified!{RESET}\n")
        print("Next steps:")
        print("  1. Review .env.example and set ENCRYPTION_KEY")
        print("  2. Run: pytest tests/unit/test_data_pipeline.py -v")
        print("  3. Run: docker-compose -f docker/docker-compose.yml up -d")
        print("  4. See IMPLEMENTATION_SUMMARY.md for complete details")
        return 0
    else:
        print(f"{RED}✗ Some checks failed. Please review above.{RESET}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
