import os
import json
import redis
import pyodbc
import time
import struct
from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Redis connection
redis_host = os.getenv("AZURE_REDIS_HOST")
redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))
credential_provider = create_from_default_azure_credential(("https://redis.azure.com/.default",))

r = redis.Redis(
    host=redis_host,
    port=redis_port,
    ssl=True,
    credential_provider=credential_provider,
    decode_responses=True
)

# Azure SQL connection from environment variables
sql_server = os.getenv("sql_server")
sql_db = os.getenv("sql_db")

# Validate SQL configuration
if not sql_server or not sql_db:
    raise ValueError("sql_server and sql_db must be configured in .env file")

print(f"🔗 Connecting to SQL Server: {sql_server}")
print(f"📊 Database: {sql_db}")

# -------------------------------
# Azure SQL connection (Entra ID)
# -------------------------------
# Acquire token from Entra ID
scope = "https://database.windows.net/.default"
credential = DefaultAzureCredential()
access_token = credential.get_token(scope).token.encode("utf-16-le")

# Create tokenstruct in the format ODBC expects:
exptoken = struct.pack("=i", len(access_token)) + access_token
tokenstruct = {1256: exptoken}  # 1256 = SQL_COPT_SS_ACCESS_TOKEN

conn = pyodbc.connect(
    f"DRIVER={{ODBC Driver 18 for SQL Server}};"
    f"SERVER={sql_server};DATABASE={sql_db};Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=120;Login Timeout=120;",
    attrs_before=tokenstruct
)
cursor = conn.cursor()
# -------------------------------
# Cache test function
# -------------------------------
def get_customer(customer_id):
    cache_key = f"sql-customer:{customer_id}"
    cache_key2 = f"SQL-customer-contact:{customer_id}"

    # 1. Try Redis
    cached = r.get(cache_key)
    if cached:
        print("✅ Cache hit")
        return cached

    print("⚠️ Cache miss → querying Azure SQL...")
    cursor.execute("SELECT CompanyName,SalesPerson,EmailAddress FROM SalesLT.Customer WHERE CustomerID = ?", customer_id)
    row = cursor.fetchone()
    if not row:
        return None

    customer_name = row[0]
    sales_person = row[1]
    email = row[2]

    # 2. Store in Redis with TTL=60s
    r.setex(cache_key, 60, customer_name)
    r.setex(cache_key2, 6000, json.dumps({"SalesPerson": sales_person, "EmailAddress": email}))
    print("Stored in Redis with TTL=60s")
    return customer_name

# -------------------------------
# Test run
# -------------------------------
print("\n🧪 Starting Basic Cache Test:")
print("📝 This will retrieve customer names from Redis cache (if exists) or Azure SQL (if not found in Redis)")
print("🔄 Each subsequent call should hit the cache until TTL expires...\n")

for i in range(3):
    print(f"\nRun {i+1}")
    start = time.time()
    result = get_customer(1)   # Replace with a valid CustomerID
    print("Result:", result)
    print("Time:", time.time() - start, "seconds")


import random

# -------------------------------
# Enhanced Test Run
# -------------------------------
print("\n\n🚀 Starting Enhanced Cache Test:")
print("📊 This will test multiple customer IDs with random selection")
print("💾 Data will be retrieved from Redis cache (if exists) or Azure SQL (if cache miss)")
print("⏰ TTL expiration will be simulated after 9th run to demonstrate cache refresh\n")

def run_tests():
    for i in range(10):
        print(f"\n🔁 Test Run {i+1}")
        # Random customer ID between 1 and 5
        customer_id = random.randint(1, 5)
        print(f"Testing Customer ID: {customer_id}")

        # Simulate TTL expiration after 9th run
        if i == 9:
            print("Sleeping for 65 seconds to let TTL expire...")
            time.sleep(65)

        start = time.time()
        result = get_customer(customer_id)
        duration = time.time() - start

        print(f"🧾 Result: {result}")
        print(f"⏱️ Time taken: {duration:.4f} seconds")

run_tests()