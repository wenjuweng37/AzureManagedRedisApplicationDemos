import os
import struct
from azure.identity import DefaultAzureCredential
import pyodbc
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

sql_server = os.getenv("sql_server")
sql_db = os.getenv("sql_db")

# Validate SQL configuration
if not sql_server or not sql_db:
    raise ValueError("SQL_SERVER and SQL_DB must be configured in .env file")

# Acquire token from Entra ID
scope = "https://database.windows.net/.default"
credential = DefaultAzureCredential()
access_token = credential.get_token(scope).token.encode("utf-16-le")

# Create tokenstruct in the format ODBC expects:
exptoken = struct.pack("=i", len(access_token)) + access_token
tokenstruct = {1256: exptoken}  # 1256 = SQL_COPT_SS_ACCESS_TOKEN

conn = pyodbc.connect(
    f"DRIVER={{ODBC Driver 18 for SQL Server}};"
    f"SERVER={sql_server};DATABASE={sql_db};Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=30;Login Timeout=30;",
    attrs_before=tokenstruct
)

cursor = conn.cursor()
cursor.execute("SELECT SUSER_SNAME()")
print("Connected as:", cursor.fetchone())


cursor.execute("SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'")
rows = cursor.fetchall()
for row in rows:
    print(f"{row.TABLE_SCHEMA}.{row.TABLE_NAME}")


cursor.execute("select top 20 * from SalesLT.Customer")
 
while True:
    row = cursor.fetchone()
    if not row:
        break
    print(row[0])



# Run query for 20 records
cursor.execute("SELECT TOP 20 * FROM SalesLT.Customer")

# Get column names from cursor.description
columns = [column[0] for column in cursor.description]
print(" | ".join(columns))   # print header row

# Fetch rows
rows = cursor.fetchall()
for row in rows:
    # Convert row tuple to strings and print aligned with columns
    print(" | ".join(str(val) for val in row))
