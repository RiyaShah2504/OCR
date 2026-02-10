import redis
import ssl

print("🔍 Testing Redis Connection...")
print("-" * 50)

# Your Redis credentials
REDIS_HOST = 'redis-17490.c330.asia-south1-1.gce.cloud.redislabs.com'
REDIS_PORT = 17490
REDIS_PASSWORD = 'T3fhTPEx87yVRf1P60rTkBnSOXgagfc9'

print(f"Host: {REDIS_HOST}")
print(f"Port: {REDIS_PORT}")
print(f"Password: {'*' * len(REDIS_PASSWORD)}")
print("-" * 50)

# Test 1: Basic connection without SSL
print("\n📡 Test 1: Connection without SSL...")
try:
    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True
    )
    client.ping()
    print("✅ SUCCESS: Connected without SSL")
except Exception as e:
    print(f"❌ FAILED: {e}")

# Test 2: Connection with SSL (basic)
print("\n🔒 Test 2: Connection with SSL (basic)...")
try:
    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True,
        ssl=True
    )
    client.ping()
    print("✅ SUCCESS: Connected with basic SSL")
except Exception as e:
    print(f"❌ FAILED: {e}")

# Test 3: Connection with SSL (no cert verification)
print("\n🔓 Test 3: Connection with SSL (no cert verification)...")
try:
    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True,
        ssl=True,
        ssl_cert_reqs=ssl.CERT_NONE
    )
    client.ping()
    print("✅ SUCCESS: Connected with SSL (no cert verification)")
except Exception as e:
    print(f"❌ FAILED: {e}")

# Test 4: Connection with SSL (full bypass)
print("\n🚫 Test 4: Connection with SSL (full bypass)...")
try:
    client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True,
        ssl=True,
        ssl_cert_reqs=ssl.CERT_NONE,
        ssl_check_hostname=False
    )
    client.ping()
    print("✅ SUCCESS: Connected with SSL (full bypass)")
    
    # Try setting and getting a value
    print("\n📝 Testing Redis operations...")
    client.set("test_key", "Hello Redis!")
    value = client.get("test_key")
    print(f"✅ Set and Get test: {value}")
    client.delete("test_key")
    print("✅ Delete test: OK")
    
except Exception as e:
    print(f"❌ FAILED: {e}")

# Test 5: Check Redis module version
print("\n📦 Redis Module Info:")
print(f"Redis version: {redis.__version__}")

print("\n" + "=" * 50)
print("🎯 DIAGNOSIS COMPLETE")
print("=" * 50)
