"""
Test script for Phase 6: Enhanced Error Handling
"""

import requests
import time
import json
from datetime import datetime

class Phase6Tester:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        
    def test_health_endpoint(self):
        """Test the enhanced health endpoint"""
        print("Testing health endpoint...")
        try:
            response = requests.get(f"{self.base_url}/api/health")
            if response.status_code == 200:
                data = response.json()
                print("✅ Health endpoint working")
                print(f"   Status: {data['status']}")
                print(f"   Redis: {'Connected' if data['redis_connected'] else 'Disconnected'}")
                print(f"   GitHub Token: {'Configured' if data['github_token_configured'] else 'Not configured'}")
                return True
            else:
                print(f"❌ Health endpoint failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Health endpoint error: {e}")
            return False
    
    def test_error_endpoints(self):
        """Test error tracking endpoints"""
        print("\nTesting error endpoints...")
        
        # Test errors endpoint
        try:
            response = requests.get(f"{self.base_url}/api/errors?limit=10")
            if response.status_code == 200:
                data = response.json()
                print("✅ Error tracking endpoint working")
                print(f"   Recent errors: {data['count']}")
            else:
                print(f"❌ Error endpoint failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error endpoint error: {e}")
    
    def test_circuit_breakers(self):
        """Test circuit breaker monitoring"""
        print("\nTesting circuit breaker endpoints...")
        
        try:
            response = requests.get(f"{self.base_url}/api/circuit-breakers")
            if response.status_code == 200:
                data = response.json()
                print("✅ Circuit breaker endpoint working")
                print(f"   Services: {len(data['circuit_breakers'])}")
                for service, status in data['circuit_breakers'].items():
                    print(f"   {service}: {status['state']} ({status['failure_count']} failures)")
            else:
                print(f"❌ Circuit breaker endpoint failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Circuit breaker endpoint error: {e}")
    
    def test_repository_search(self, username="octocat"):
        """Test repository search with error handling"""
        print(f"\nTesting repository search for {username}...")
        
        try:
            response = requests.get(f"{self.base_url}/api/repositories/{username}")
            if response.status_code == 200:
                data = response.json()
                print("✅ Repository search working")
                print(f"   Found {data['count']} repositories")
                return True
            elif response.status_code == 500:
                print("⚠️ Repository search failed (likely GitHub token issue)")
                error_data = response.json()
                print(f"   Error: {error_data.get('error', 'Unknown error')}")
                return False
            else:
                print(f"❌ Repository search failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Repository search error: {e}")
            return False
    
    def test_invalid_repository(self):
        """Test error handling for invalid repository"""
        print("\nTesting invalid repository handling...")
        
        try:
            response = requests.get(f"{self.base_url}/api/repository/invalid/invalid-repo")
            if response.status_code == 404:
                print("✅ Invalid repository handled correctly (404)")
                return True
            else:
                print(f"⚠️ Unexpected status for invalid repo: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Invalid repository test error: {e}")
            return False
    
    def run_all_tests(self):
        """Run all Phase 6 tests"""
        print("=" * 60)
        print("Phase 6: Enhanced Error Handling Tests")
        print("=" * 60)
        print(f"Testing at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Base URL: {self.base_url}")
        print("=" * 60)
        
        tests = [
            self.test_health_endpoint,
            self.test_error_endpoints,
            self.test_circuit_breakers,
            self.test_repository_search,
            self.test_invalid_repository
        ]
        
        passed = 0
        total = len(tests)
        
        for test in tests:
            try:
                if test():
                    passed += 1
            except Exception as e:
                print(f"❌ Test failed with exception: {e}")
        
        print("\n" + "=" * 60)
        print(f"Test Results: {passed}/{total} tests passed")
        print("=" * 60)
        
        return passed == total

if __name__ == "__main__":
    tester = Phase6Tester()
    tester.run_all_tests()
