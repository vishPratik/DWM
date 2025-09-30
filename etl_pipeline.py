import pandas as pd
from sqlalchemy import create_engine, text
import urllib

# --- DATABASE CONNECTION ---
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
print("Connection to MS SQL Server database established using SQL Login.")

# --- CLEAR OLD DATA ---
with engine.connect() as connection:
    try:
        connection.execute(text("DROP TABLE dbo.Fact_Match_Performance"))
        connection.commit()
        print("Existing Fact table dropped.")
    except Exception:
        print("Fact table does not exist yet. Proceeding.")
        connection.rollback()

# --- 1. EXTRACT ---
try:
    matches_df = pd.read_csv('matches.csv')
    deliveries_df = pd.read_csv('deliveries.csv')
    print("CSV files loaded successfully.")
except FileNotFoundError as e:
    print(f"Error: {e}.")
    exit()

# --- 2. TRANSFORM & LOAD DIMENSIONS ---
print("Loading dimension tables...")

# ... (Dimension table loading is the same)
# a) Dim_Team
teams1 = matches_df['team1'].unique()
teams2 = matches_df['team2'].unique()
all_teams = pd.Series(list(set(teams1) | set(teams2))).dropna()
dim_team = pd.DataFrame(all_teams, columns=['team_name'])
dim_team.to_sql('Dim_Team', engine, if_exists='replace', index=False, schema='dbo')
print("Dim_Team populated.")
# b) Dim_Venue
matches_df['city'] = matches_df['city'].fillna('Unknown')
dim_venue = matches_df[['venue', 'city']].drop_duplicates().reset_index(drop=True)
dim_venue.rename(columns={'venue': 'venue_name'}, inplace=True)
dim_venue.to_sql('Dim_Venue', engine, if_exists='replace', index=False, schema='dbo')
print("Dim_Venue populated.")
# c) Dim_Player
batters = deliveries_df['batter'].unique()
bowlers = deliveries_df['bowler'].unique()
non_strikers = deliveries_df['non_striker'].unique()
all_players = pd.Series(list(set(batters) | set(bowlers) | set(non_strikers))).dropna()
dim_player = pd.DataFrame(all_players, columns=['player_name'])
dim_player.to_sql('Dim_Player', engine, if_exists='replace', index=False, schema='dbo')
print("Dim_Player populated.")
# d) Dim_Date
matches_df['date'] = pd.to_datetime(matches_df['date'])
dim_date = matches_df[['date']].dropna().drop_duplicates().copy()
dim_date.rename(columns={'date': 'date_id'}, inplace=True)
dim_date['year'] = dim_date['date_id'].dt.year
dim_date['month'] = dim_date['date_id'].dt.month
dim_date['day'] = dim_date['date_id'].dt.day
dim_date['day_of_week'] = dim_date['date_id'].dt.dayofweek
dim_date.to_sql('Dim_Date', engine, if_exists='replace', index=False, schema='dbo')
print("Dim_Date populated.")


# --- 3. ADD PRIMARY KEY COLUMNS & CONSTRAINTS ---
print("Adding primary key columns and enforcing constraints...")
with engine.connect() as connection:
    connection.execute(text('ALTER TABLE dbo.Dim_Team ADD team_id INT IDENTITY(1,1) NOT NULL'))
    connection.execute(text('ALTER TABLE dbo.Dim_Venue ADD venue_id INT IDENTITY(1,1) NOT NULL'))
    connection.execute(text('ALTER TABLE dbo.Dim_Player ADD player_id INT IDENTITY(1,1) NOT NULL'))
    connection.execute(text('ALTER TABLE dbo.Dim_Date ALTER COLUMN date_id DATE NOT NULL'))
    
    connection.execute(text('ALTER TABLE dbo.Dim_Team ADD CONSTRAINT PK_Dim_Team PRIMARY KEY (team_id)'))
    connection.execute(text('ALTER TABLE dbo.Dim_Venue ADD CONSTRAINT PK_Dim_Venue PRIMARY KEY (venue_id)'))
    connection.execute(text('ALTER TABLE dbo.Dim_Player ADD CONSTRAINT PK_Dim_Player PRIMARY KEY (player_id)'))
    connection.execute(text('ALTER TABLE dbo.Dim_Date ADD CONSTRAINT PK_Dim_Date PRIMARY KEY (date_id)'))
    connection.commit()
print("Primary keys enforced.")


# --- 4. CREATE & PREPARE FACT TABLE ---
print("Recreating and preparing the Fact_Match_Performance table...")
with engine.connect() as connection:
    # UPDATED: Changed 'over INT' to '[over] INT'
    connection.execute(text("""
    CREATE TABLE Fact_Match_Performance (
        performance_id INT IDENTITY(1,1) PRIMARY KEY,
        match_id INT,
        [over] INT, 
        date_id DATE FOREIGN KEY REFERENCES Dim_Date(date_id),
        venue_id INT FOREIGN KEY REFERENCES Dim_Venue(venue_id),
        batsman_id INT FOREIGN KEY REFERENCES Dim_Player(player_id),
        bowler_id INT FOREIGN KEY REFERENCES Dim_Player(player_id),
        batting_team_id INT FOREIGN KEY REFERENCES Dim_Team(team_id),
        bowling_team_id INT FOREIGN KEY REFERENCES Dim_Team(team_id),
        runs_scored INT,
        is_wicket INT,
        extras INT
    )
    """))
    connection.commit()

# ... (The rest of the script is the same)
teams_from_db = pd.read_sql('SELECT * FROM dbo.Dim_Team', engine)
venues_from_db = pd.read_sql('SELECT * FROM dbo.Dim_Venue', engine)
players_from_db = pd.read_sql('SELECT * FROM dbo.Dim_Player', engine)

fact_df = deliveries_df.merge(matches_df[['id', 'date', 'venue']], left_on='match_id', right_on='id')
fact_df = fact_df.merge(teams_from_db, left_on='batting_team', right_on='team_name').drop('team_name', axis=1)
fact_df.rename(columns={'team_id': 'batting_team_id'}, inplace=True)
fact_df = fact_df.merge(teams_from_db, left_on='bowling_team', right_on='team_name').drop('team_name', axis=1)
fact_df.rename(columns={'team_id': 'bowling_team_id'}, inplace=True)
fact_df = fact_df.merge(venues_from_db, left_on='venue', right_on='venue_name').drop(['venue', 'venue_name', 'city'], axis=1)
fact_df = fact_df.merge(players_from_db, left_on='batter', right_on='player_name').drop('player_name', axis=1)
fact_df.rename(columns={'player_id': 'batsman_id'}, inplace=True)
fact_df = fact_df.merge(players_from_db, left_on='bowler', right_on='player_name').drop('player_name', axis=1)
fact_df.rename(columns={'player_id': 'bowler_id'}, inplace=True)

fact_df.rename(columns={
    'date': 'date_id',
    'batsman_runs': 'runs_scored',
    'extra_runs': 'extras'
}, inplace=True)

final_fact_df = fact_df[[
    'match_id', 'date_id', 'venue_id', 'batsman_id', 'bowler_id', 'batting_team_id',
    'bowling_team_id', 'runs_scored', 'is_wicket', 'extras', 'over'
]]

# --- 5. LOAD FACT TABLE ---
print("Loading data into Fact_Match_Performance...")
final_fact_df.to_sql('Fact_Match_Performance', engine, if_exists='append', index=False, schema='dbo')

print("\nETL PROCESS COMPLETE! YOUR DATA WAREHOUSE IS NOW POPULATED. 🎉")