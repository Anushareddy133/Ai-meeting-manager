#!/usr/bin/env python3
"""
Comprehensive Test Runner for AI Meeting Manager Backend

This script runs all tests including unit tests, integration tests, and performance tests.
"""

import os
import sys
import subprocess
import time
import json
from datetime import datetime
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def run_command(command, description):
    """Run a command and return the result"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print(f"{'='*60}")
    
    start_time = time.time()
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=project_root
        )
        end_time = time.time()
        
        print(f"Exit code: {result.returncode}")
        print(f"Duration: {end_time - start_time:.2f} seconds")
        
        if result.stdout:
            print("STDOUT:")
            print(result.stdout)
        
        if result.stderr:
            print("STDERR:")
            print(result.stderr)
        
        return {
            "success": result.returncode == 0,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "duration": end_time - start_time
        }
    except Exception as e:
        print(f"Error running command: {e}")
        return {
            "success": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": str(e),
            "duration": 0
        }

def run_unit_tests():
    """Run unit tests for all services"""
    print("\n" + "="*80)
    print("RUNNING UNIT TESTS")
    print("="*80)
    
    test_files = [
        "tests/test_auth.py",
        "tests/test_meetings.py",
        "tests/test_ai_services.py",
        "tests/test_reporting_service.py",
        "tests/test_job_queue.py",
        "tests/test_semantic_search.py",
        "tests/test_calendar_service.py",
        "tests/test_data_processing_service.py",
        "tests/test_security_service.py"
    ]
    
    results = {}
    
    for test_file in test_files:
        if os.path.exists(test_file):
            result = run_command(
                f"python -m pytest {test_file} -v --tb=short",
                f"Unit tests for {test_file}"
            )
            results[test_file] = result
        else:
            print(f"Test file not found: {test_file}")
            results[test_file] = {"success": False, "error": "File not found"}
    
    return results

def run_integration_tests():
    """Run integration tests for API endpoints"""
    print("\n" + "="*80)
    print("RUNNING INTEGRATION TESTS")
    print("="*80)
    
    # Test API endpoints
    api_tests = [
        "tests/test_api_endpoints.py"
    ]
    
    results = {}
    
    for test_file in api_tests:
        if os.path.exists(test_file):
            result = run_command(
                f"python -m pytest {test_file} -v --tb=short",
                f"Integration tests for {test_file}"
            )
            results[test_file] = result
        else:
            print(f"Test file not found: {test_file}")
            results[test_file] = {"success": False, "error": "File not found"}
    
    return results

def run_performance_tests():
    """Run performance tests"""
    print("\n" + "="*80)
    print("RUNNING PERFORMANCE TESTS")
    print("="*80)
    
    # Create a simple performance test
    performance_test = """
import asyncio
import time
from app.services.ai_services import ai_services
from app.services.reporting import reporting_service
from app.services.job_queue import job_queue

async def test_ai_services_performance():
    start_time = time.time()
    
    # Test embedding generation performance
    for i in range(10):
        await ai_services.generate_embedding(f"Test text {i}")
    
    ai_duration = time.time() - start_time
    print(f"AI Services Performance: {ai_duration:.2f}s for 10 operations")
    
    return ai_duration

async def test_job_queue_performance():
    start_time = time.time()
    
    # Test job creation performance
    for i in range(50):
        await job_queue.add_job(
            job_type="test",
            payload={"test": f"data_{i}"},
            priority=1
        )
    
    job_duration = time.time() - start_time
    print(f"Job Queue Performance: {job_duration:.2f}s for 50 operations")
    
    return job_duration

async def main():
    print("Running Performance Tests...")
    
    ai_perf = await test_ai_services_performance()
    job_perf = await test_job_queue_performance()
    
    print(f"\\nPerformance Summary:")
    print(f"AI Services: {ai_perf:.2f}s")
    print(f"Job Queue: {job_perf:.2f}s")
    print(f"Total: {ai_perf + job_perf:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
"""
    
    # Write performance test to temporary file
    with open("temp_performance_test.py", "w") as f:
        f.write(performance_test)
    
    try:
        result = run_command(
            "python temp_performance_test.py",
            "Performance tests"
        )
        return {"performance_test": result}
    finally:
        # Clean up temporary file
        if os.path.exists("temp_performance_test.py"):
            os.remove("temp_performance_test.py")

def run_security_tests():
    """Run security tests"""
    print("\n" + "="*80)
    print("RUNNING SECURITY TESTS")
    print("="*80)
    
    # Test security middleware and validation
    security_tests = [
        "tests/test_security_service.py"
    ]
    
    results = {}
    
    for test_file in security_tests:
        if os.path.exists(test_file):
            result = run_command(
                f"python -m pytest {test_file}::TestSecurityService -v --tb=short",
                f"Security tests for {test_file}"
            )
            results[test_file] = result
        else:
            print(f"Test file not found: {test_file}")
            results[test_file] = {"success": False, "error": "File not found"}
    
    return results

def run_coverage_tests():
    """Run tests with coverage reporting"""
    print("\n" + "="*80)
    print("RUNNING COVERAGE TESTS")
    print("="*80)
    
    result = run_command(
        "python -m pytest tests/ --cov=app --cov-report=html --cov-report=term-missing",
        "Coverage analysis"
    )
    
    return {"coverage": result}

def generate_test_report(results):
    """Generate a comprehensive test report"""
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "summary": {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "total_duration": 0
        },
        "results": results
    }
    
    # Calculate summary
    for category, tests in results.items():
        if isinstance(tests, dict):
            for test_name, test_result in tests.items():
                if isinstance(test_result, dict) and "success" in test_result:
                    report["summary"]["total_tests"] += 1
                    if test_result["success"]:
                        report["summary"]["passed"] += 1
                    else:
                        report["summary"]["failed"] += 1
                    report["summary"]["total_duration"] += test_result.get("duration", 0)
    
    # Write report to file
    with open("test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    return report

def main():
    """Main test runner function"""
    print("AI Meeting Manager Backend - Comprehensive Test Suite")
    print("=" * 80)
    print(f"Started at: {datetime.utcnow().isoformat()}")
    
    all_results = {}
    
    try:
        # Run unit tests
        unit_results = run_unit_tests()
        all_results["unit_tests"] = unit_results
        
        # Run integration tests
        integration_results = run_integration_tests()
        all_results["integration_tests"] = integration_results
        
        # Run security tests
        security_results = run_security_tests()
        all_results["security_tests"] = security_results
        
        # Run performance tests
        performance_results = run_performance_tests()
        all_results["performance_tests"] = performance_results
        
        # Run coverage tests
        coverage_results = run_coverage_tests()
        all_results["coverage_tests"] = coverage_results
        
    except KeyboardInterrupt:
        print("\n\nTest suite interrupted by user")
        return 1
    except Exception as e:
        print(f"\n\nTest suite failed with error: {e}")
        return 1
    
    # Generate and display report
    report = generate_test_report(all_results)
    
    print("\n" + "="*80)
    print("TEST SUITE SUMMARY")
    print("="*80)
    print(f"Total Tests: {report['summary']['total_tests']}")
    print(f"Passed: {report['summary']['passed']}")
    print(f"Failed: {report['summary']['failed']}")
    print(f"Total Duration: {report['summary']['total_duration']:.2f} seconds")
    print(f"Success Rate: {(report['summary']['passed'] / max(report['summary']['total_tests'], 1)) * 100:.1f}%")
    
    # Display detailed results
    print("\n" + "="*80)
    print("DETAILED RESULTS")
    print("="*80)
    
    for category, tests in all_results.items():
        print(f"\n{category.upper()}:")
        if isinstance(tests, dict):
            for test_name, test_result in tests.items():
                if isinstance(test_result, dict) and "success" in test_result:
                    status = "PASS" if test_result["success"] else "FAIL"
                    duration = test_result.get("duration", 0)
                    print(f"  {test_name}: {status} ({duration:.2f}s)")
                    if not test_result["success"] and test_result.get("stderr"):
                        print(f"    Error: {test_result['stderr'][:100]}...")
    
    print(f"\nDetailed report saved to: test_report.json")
    print(f"Coverage report available at: htmlcov/index.html")
    
    # Return appropriate exit code
    if report['summary']['failed'] > 0:
        print(f"\nTest suite completed with {report['summary']['failed']} failures")
        return 1
    else:
        print(f"\nAll tests passed successfully!")
        return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
