"""Quick script to check actual column names in the database"""
import pyodbc

# Connect to database
connection_string = (
    "DRIVER={SQL Server};"
    "SERVER=awe-sql02-pd,1433;"
    "DATABASE=hqdsQualysApp;"
    "Trusted_Connection=yes;"
)

try:
    conn = pyodbc.connect(connection_string)
    cursor = conn.cursor()
    
    # Get column names from the table
    cursor.execute("SELECT TOP 1 * FROM AssetHost_HOST")
    columns = [column[0] for column in cursor.description]
    
    print("Column names in AssetHost_HOST table:")
    for col in columns:
        print(f"  - {col}")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f"Error: {e}")
