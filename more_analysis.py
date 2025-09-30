import pandas as pd
from sqlalchemy import create_engine
import urllib

# --- 1. DATABASE CONNECTION ---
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

# --- 2. ANALYSIS 2: TOP 10 WICKET-TAKERS ---
top_wickets_query = """
SELECT TOP 10
    p.player_name,
    SUM(f.is_wicket) AS total_wickets
FROM
    dbo.Fact_Match_Performance AS f
JOIN
    dbo.Dim_Player AS p ON f.bowler_id = p.player_id
WHERE
    f.is_wicket = 1
GROUP BY
    p.player_name
ORDER BY
    total_wickets DESC;
"""

print("\n🚀 Running query to find top 10 wicket-takers...")
top_wickets_df = pd.read_sql(top_wickets_query, engine)

print("\n🔥 Top 10 All-Time IPL Wicket-Takers 🔥")
print(top_wickets_df.to_string(index=False))


# --- 3. ANALYSIS 3: MOST EFFECTIVE DEATH OVER BATSMEN ---
death_overs_query = """
SELECT TOP 10
    p.player_name,
    SUM(f.runs_scored) AS total_runs,
    COUNT(*) AS balls_faced,
    CAST(SUM(f.runs_scored) * 100.0 / COUNT(*) AS DECIMAL(5, 2)) AS strike_rate
FROM
    dbo.Fact_Match_Performance AS f
JOIN
    dbo.Dim_Player AS p ON f.batsman_id = p.player_id
WHERE
    f.[over] >= 16 -- The fix is here: [over]
GROUP BY
    p.player_name
HAVING
    COUNT(*) >= 200
ORDER BY
    strike_rate DESC;
"""

print("\n🚀 Running query to find the best death over batsmen...")
death_overs_df = pd.read_sql(death_overs_query, engine)

print("\n💥 Top 10 Most Effective Death Over Batsmen (min 200 balls) 💥")
print(death_overs_df.to_string(index=False))