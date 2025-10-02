import os
import struct
from azure.identity import DefaultAzureCredential
import pyodbc
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv(override=True)

sql_server = os.getenv("sql_server")
sql_db = os.getenv("sql_db")

print(f"🔍 SQL Connection Diagnostics")
print(f"SQL Server: {sql_server}")
print(f"Database: {sql_db}")
print(f"Python version: {pyodbc.version}")

# Check available ODBC drivers
print(f"\n📋 Available ODBC Drivers:")
drivers = [x for x in pyodbc.drivers() if 'SQL' in x]
for driver in drivers:
    print(f"  - {driver}")

if not drivers:
    print("❌ No SQL Server ODBC drivers found!")
    exit(1)

# Validate SQL configuration
if not sql_server or not sql_db:
    print("❌ SQL_SERVER and SQL_DB must be configured in .env file")
    exit(1)

try:
    print(f"\n🔐 Getting Azure Entra ID token...")
    scope = "https://database.windows.net/.default"
    credential = DefaultAzureCredential()
    token_result = credential.get_token(scope)
    print(f"✅ Token acquired successfully")
    print(f"Token expires at: {time.ctime(token_result.expires_on)}")
    
    access_token = token_result.token.encode("utf-16-le")
    exptoken = struct.pack("=i", len(access_token)) + access_token
    tokenstruct = {1256: exptoken}  # 1256 = SQL_COPT_SS_ACCESS_TOKEN
    
    print(f"\n🔗 Attempting database connection...")
    
    # Try with different timeout and connection options
    connection_string = (
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={sql_server};"
        f"DATABASE={sql_db};"
        f"Encrypt=yes;"
        f"TrustServerCertificate=no;"
        f"Connection Timeout=30;"
        f"Login Timeout=30;"
    )
    
    print(f"Connection string: {connection_string}")
    
    conn = pyodbc.connect(connection_string, attrs_before=tokenstruct)
    
    print(f"✅ Connection successful!")
    
    cursor = conn.cursor()
    cursor.execute("SELECT SUSER_SNAME()")
    result = cursor.fetchone()
    print(f"Connected as: {result[0]}")
    
    # Test basic query
    cursor.execute("SELECT @@VERSION")
    version = cursor.fetchone()[0]
    print(f"SQL Server version: {version[:100]}...")
    
    # List available tables
    cursor.execute("SELECT COUNT(*) as table_count FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'")
    table_count = cursor.fetchone()[0]
    print(f"Available tables: {table_count}")
    
    cursor.close()
    conn.close()
    print(f"✅ Connection test completed successfully!")
    
except Exception as e:
    print(f"❌ Connection failed: {e}")
    
    # Try alternative connection methods
    print(f"\n🔄 Trying alternative connection methods...")
    
    try:
        print(f"Trying with TrustServerCertificate=yes...")
        alt_connection_string = (
            f"DRIVER={{ODBC Driver 18 for SQL Server}};"
            f"SERVER={sql_server};"
            f"DATABASE={sql_db};"
            f"Encrypt=yes;"
            f"TrustServerCertificate=yes;"
            f"Connection Timeout=30;"
        )
        
        conn = pyodbc.connect(alt_connection_string, attrs_before=tokenstruct)
        print(f"✅ Alternative connection successful!")
        conn.close()
        
    except Exception as alt_e:
        print(f"❌ Alternative connection also failed: {alt_e}")
        
        # Suggest troubleshooting steps
        print(f"\n🛠️  Troubleshooting Suggestions:")
        print(f"1. Check if your Azure account has access to the SQL Database")
        print(f"2. Verify Azure Entra ID authentication is enabled on the SQL Server")
        print(f"3. Check if your IP address is allowed in SQL Server firewall")
        print(f"4. Verify the server and database names are correct")
        print(f"5. Try connecting with SQL Server Management Studio first")
        
        # Check Azure context
        print(f"\n🔍 Current Azure Context:")
        import subprocess
        try:
            result = subprocess.run(['az', 'account', 'show', '--query', 'user.name', '-o', 'tsv'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print(f"Logged in as: {result.stdout.strip()}")
            else:
                print(f"Azure CLI not logged in or not available")
        except:
            print(f"Could not check Azure CLI status")