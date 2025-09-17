import sqlite3

def init_db():
    """
    Initialize SQLite DB
    """

    conn = sqlite3.connect("data/fncs_data.db")
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS player (
        player_id INTEGER PRIMARY KEY AUTOINCREMENT,
        epic_id TEXT UNIQUE,
        canonical_name TEXT UNIQUE NOT NULL,
        legal_name TEXT,
        display_name TEXT UNIQUE,
        twitter TEXT UNIQUE,
        twitch TEXT UNIQUE,
        country TEXT,
        country_symbol TEXT,
        lp_region TEXT
    );
    """)

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS player_canon_uq  ON player(canonical_name);
    """)

    cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS player_twitter_uq
        ON player(twitter)
        WHERE twitter IS NOT NULL;
    """)

    cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS player_twitch_uq
        ON player(twitch)
        WHERE twitch IS NOT NULL;
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS team (
        team_id INTEGER PRIMARY KEY AUTOINCREMENT
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS event (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        region TEXT,
        start_date DATE,
        end_date DATE,
        gamemode INTEGER,
        UNIQUE (name, region)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS historic_team (
        historic_team_id INTEGER PRIMARY KEY AUTOINCREMENT,
        canonical_key INTEGER UNIQUE NOT NULL,
        player_count INTEGER
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS historic_team_player (
        historic_team_id INTEGER NOT NULL,
        player_id INTEGER NOT NULL,
        PRIMARY KEY (historic_team_id, player_id),
        FOREIGN KEY (historic_team_id) REFERENCES historic_team(historic_team_id) ON DELETE CASCADE,
        FOREIGN KEY (player_id) REFERENCES player(player_id) ON DELETE CASCADE
    );
    """) 

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS match (
        match_id TEXT PRIMARY KEY, 
        event_id INTEGER,
        match_number INTEGER,
        start_time INTEGER,
        end_time INTEGER,
        FOREIGN KEY (event_id) REFERENCES event(event_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS match_action (
        match_action_id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER,
        action_type INTEGER,
        timestamp INTEGER,
        actor_player_id INTEGER,
        recipient_player_id INTEGER,
        FOREIGN KEY (match_id) REFERENCES match(match_id),
        FOREIGN KEY (actor_player_id) REFERENCES player(player_id),
        FOREIGN KEY (recipient_player_id) REFERENCES player(player_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS team_player(
        player_id INTEGER,
        team_id INTEGER,
        PRIMARY KEY (team_id, player_id),
        FOREIGN KEY (team_id) REFERENCES team(team_id),
        FOREIGN KEY (player_id) REFERENCES player(player_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS team_event_participation (
        team_id INTEGER,
        event_id INTEGER,
        historic_team_id INTEGER,
        PRIMARY KEY (team_id, event_id),
        FOREIGN KEY (team_id) REFERENCES team(team_id),
        FOREIGN KEY (event_id) REFERENCES event(event_id),
        FOREIGN KEY (historic_team_id) REFERENCES historic_team(historic_team_id)
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS team_match_participation (
        match_participation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER,
        team_id INTEGER,
        placement INTEGER,
        points INTEGER,
        eliminations INTEGER,
        time_alive INTEGER,
        FOREIGN KEY (match_id) REFERENCES match(match_id),
        FOREIGN KEY (team_id) REFERENCES team(team_id)
    );
    """)

    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
