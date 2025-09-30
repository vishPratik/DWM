import pandas as pd
from sqlalchemy import create_engine
import urllib

# --- 1. DATABASE CONNECTION ---
# This block is the same as your ETL script, connecting to your warehouse.
db_server = r'localhost,49780'
db_name = 'sports_dw'
db_user = 'sports_user'
db_password = 'sports_password123'

params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={db_server};"
    f"DATABASE={db_name};"
    f"UID={db_user};"
    f"PWD={db_password};"
)
conn_string = f"mssql+pyodbc:///?odbc_connect={params}"
engine = create_engine(conn_string)
print("✅ Connection to the Sports Analytics Data Warehouse established.")


# --- 2. THE SQL QUERY (The "Mining" part) ---
# This query joins the fact and dimension tables to get our answer.
top_scorers_query = """
SELECT TOP 10
    p.player_name,
    SUM(f.runs_scored) AS total_runs
FROM
    dbo.Fact_Match_Performance AS f
JOIN
    dbo.Dim_Player AS p ON f.batsman_id = p.player_id
GROUP BY
    p.player_name
ORDER BY
    total_runs DESC;
"""

print("🚀 Running query to find top 10 run scorers...")


# --- 3. EXECUTE AND DISPLAY RESULTS ---
# We use pandas to run the query and load the results into a clean table.
top_scorers_df = pd.read_sql(top_scorers_query, engine)

print("\n🏆 Top 10 All-Time IPL Run Scorers 🏆")
print(top_scorers_df.to_string(index=False))