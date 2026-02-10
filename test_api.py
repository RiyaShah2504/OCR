#!/usr/bin/env python3
"""
Test script for OCR API endpoints
"""

import requests
import json
import time
import os

# Configuration
API_BASE = "http://localhost:5000"
TEST_FILE_PATH = "test-document.pdf"  # Update with your test file path

def print_response(title, response):
    """Pretty print API response"""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)
    print(f"{'='*60}\n")

def test_health_check():
    """Test health check endpoint"""
    print("🏥 Testing Health Check...")
    response = requests.get(f"{API_BASE}/health")
    print_response("Health Check", response)
    return response.status_code == 200

def test_redis_connection():
    """Test Redis connection"""
    print("🔌 Testing Redis Connection...")
    response = requests.get(f"{API_BASE}/api/redis/test")
    print_response("Redis Test", response)
    return response.status_code == 200

def test_upload_document():
    """Test document upload"""
    print("📤 Testing Document Upload...")
    
    # Create a dummy file if test file doesn't exist
    if not os.path.exists(TEST_FILE_PATH):
        print(f"⚠️  Test file not found. Creating dummy file...")
        with open(TEST_FILE_PATH, "w") as f:
            f.write("Sample Tax Document\nAmount: $1,234.56\nDate: 02/10/2024\nSSN: 123-45-6789")
    
    with open(TEST_FILE_PATH, "rb") as f:
        files = {"file": (TEST_FILE_PATH, f, "application/pdf")}
        response = requests.post(f"{API_BASE}/api/ocr/upload", files=files)
    
    print_response("Document Upload", response)
    
    if response.status_code == 201:
        data = response.json()
        return data.get("doc_id")
    return None

def test_get_status(doc_id):
    """Test getting document status"""
    print(f"📊 Testing Get Status for {doc_id}...")
    response = requests.get(f"{API_BASE}/api/ocr/status/{doc_id}")
    print_response("Document Status", response)
    return response.status_code == 200

def test_queue_stats():
    """Test queue statistics"""
    print("📈 Testing Queue Statistics...")
    response = requests.get(f"{API_BASE}/api/queue/stats")
    print_response("Queue Stats", response)
    return response.status_code == 200

def test_list_documents():
    """Test listing all documents"""
    print("📋 Testing List Documents...")
    response = requests.get(f"{API_BASE}/api/tax/documents")
    print_response("List Documents", response)
    return response.status_code == 200

def test_get_next_from_queue():
    """Test getting next document from queue"""
    print("⏭️  Testing Get Next from Queue...")
    response = requests.get(f"{API_BASE}/api/queue/next")
    print_response("Next Document", response)
    return response.status_code == 200

def test_webhook(doc_id):
    """Test webhook endpoint (simulating n8n)"""
    print(f"🪝 Testing Webhook for {doc_id}...")
    
    payload = {
        "doc_id": doc_id,
        "extracted_text": "Sample extracted text from OCR\nAmount: $1,234.56\nDate: 02/10/2024",
        "confidence": 0.95,
        "entities": {
            "amounts": ["$1,234.56"],
            "dates": ["02/10/2024"],
            "tax_id": "123-45-6789"
        }
    }
    
    response = requests.post(
        f"{API_BASE}/api/ocr/webhook",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    print_response("Webhook", response)
    return response.status_code == 200

def test_get_result(doc_id):
    """Test getting OCR result"""
    print(f"📄 Testing Get OCR Result for {doc_id}...")
    response = requests.get(f"{API_BASE}/api/ocr/result/{doc_id}")
    print_response("OCR Result", response)
    return response.status_code == 200

def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("🧪 Starting OCR API Tests")
    print("="*60)
    
    results = {}
    
    # Test 1: Health Check
    results["Health Check"] = test_health_check()
    time.sleep(0.5)
    
    # Test 2: Redis Connection
    results["Redis Connection"] = test_redis_connection()
    time.sleep(0.5)
    
    # Test 3: Upload Document
    doc_id = test_upload_document()
    results["Upload Document"] = doc_id is not None
    time.sleep(0.5)
    
    if doc_id:
        # Test 4: Get Status
        results["Get Status"] = test_get_status(doc_id)
        time.sleep(0.5)
        
        # Test 5: Queue Stats
        results["Queue Stats"] = test_queue_stats()
        time.sleep(0.5)
        
        # Test 6: Get Next from Queue
        results["Get Next from Queue"] = test_get_next_from_queue()
        time.sleep(0.5)
        
        # Test 7: Webhook (simulate n8n)
        results["Webhook"] = test_webhook(doc_id)
        time.sleep(0.5)
        
        # Test 8: Get Result
        results["Get Result"] = test_get_result(doc_id)
        time.sleep(0.5)
    
    # Test 9: List Documents
    results["List Documents"] = test_list_documents()
    
    # Print Summary
    print("\n" + "="*60)
    print("📊 Test Results Summary")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name:.<40} {status}")
    
    total = len(results)
    passed = sum(results.values())
    print(f"\nTotal: {passed}/{total} tests passed")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        run_all_tests()
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to API server")
        print("Make sure the Flask app is running: python app.py")
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
