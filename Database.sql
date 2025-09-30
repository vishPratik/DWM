-- CREATE DATABASE sports_dw;
-- Tell SQL Server which database to use for the next commands ✅
USE sports_dw;
GO

-- Dimension Table for Teams
CREATE TABLE Dim_Team (
    team_id INT IDENTITY(1,1) PRIMARY KEY,
    team_name NVARCHAR(100) UNIQUE NOT NULL
);

-- Dimension Table for Venues
CREATE TABLE Dim_Venue (
    venue_id INT IDENTITY(1,1) PRIMARY KEY,
    venue_name NVARCHAR(255) NOT NULL,
    city NVARCHAR(100),
    CONSTRAINT unique_venue_city UNIQUE (venue_name, city)
);

-- Dimension Table for Players
CREATE TABLE Dim_Player (
    player_id INT IDENTITY(1,1) PRIMARY KEY,
    player_name NVARCHAR(100) UNIQUE NOT NULL
);

-- Dimension Table for Dates
CREATE TABLE Dim_Date (
    date_id DATE PRIMARY KEY,
    year INT,
    month INT,
    day INT,
    day_of_week INT
);

-- Fact Table connecting everything
CREATE TABLE Fact_Match_Performance (
    performance_id INT IDENTITY(1,1) PRIMARY KEY,
    match_id INT,
    date_id DATE FOREIGN KEY REFERENCES Dim_Date(date_id),
    venue_id INT FOREIGN KEY REFERENCES Dim_Venue(venue_id),
    batsman_id INT FOREIGN KEY REFERENCES Dim_Player(player_id),
    bowler_id INT FOREIGN KEY REFERENCES Dim_Player(player_id),
    batting_team_id INT FOREIGN KEY REFERENCES Dim_Team(team_id),
    bowling_team_id INT FOREIGN KEY REFERENCES Dim_Team(team_id),
    runs_scored INT,
    is_wicket INT,
    extras INT
);