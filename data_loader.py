import time
import sqlite3
import fntracker_scraper as ft
import fntracker_selenium_scraper as fts
import liquipedia_scraper as lp
from datetime import datetime
from rapidfuzz import fuzz

from util import get_fn_tracker_cumulative_url, get_fn_tracker_session_urls, get_lp_cumulative_url


def init_players_lp():
    players = lp.scrape_players()
    conn = sqlite3.connect("data/fncs_data.db")
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")

    for player in players:
        cursor.execute("""
            INSERT OR IGNORE INTO player (
                canonical_name,
                legal_name,
                country,
                lp_region,
                twitter,
                twitch
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            player["name"],
            player.get("legal_name"),
            player["country"],
            player["region"],
            player.get("twitter"),
            player.get("twitch")
        ))
        # print(f"Loaded player {player["name"]}")

    conn.commit()
    conn.close()


def _find_by_exact(cur: sqlite3.Cursor, data: dict[str, any]):
    """
    Return the row (sqlite3.Row) if any exact key matches; else None.
    """
    cur.execute(
        """
        SELECT *
          FROM player
         WHERE canonical_name = :canonical_name
            OR twitter        = :twitter
            OR twitch         = :twitch
            OR canonical_name = :display_name
         LIMIT 1;
        """,
        data,
    )
    # find exact match by canonical_name
    if data.get("canonical_name"):
        cur.execute(
            """
            SELECT * FROM player WHERE canonical_name = ? 
            LIMIT 1;
            """,
            (data["canonical_name"],)
        )
        if (row := cur.fetchone()):
            print(f"Found EXACT match based on canonical_name:\nPlayer data: {data}\nExisting entry:")
            cur.execute("SELECT * FROM player WHERE canonical_name = ?", (data["canonical_name"],))
            existing_row = cur.fetchone()
            return row
    # find exact match by twitter
    if data.get("twitter"):
        cur.execute(
            """
            SELECT * FROM player WHERE twitter = ? 
            LIMIT 1;
            """,
            (data["twitter"],)
        )
        if (row := cur.fetchone()):
            print(f"Found EXACT match based on twitter:\nPlayer data: {data}\nExisting entry:")
            cur.execute("SELECT * FROM player WHERE twitch = ?", (data["twitch"],))
            existing_row = cur.fetchone()
            return row
    # find exact match by twitch
    if data.get("twitch"):
        cur.execute(
            """
            SELECT * FROM player WHERE twitch = ? 
            LIMIT 1;
            """,
            (data["twitch"],)
        )
        if (row := cur.fetchone()):
            print(f"Found EXACT match based on twitch:\nPlayer data: {data}\nExisting entry:")
            cur.execute("SELECT * FROM player WHERE twitch = ?", (data["twitch"],))
            existing_row = cur.fetchone()
            return row
    # find exact match by display_name on canonical_name
    if data.get("display_name"):
        cur.execute(
            """
            SELECT * FROM player WHERE canonical_name = ? 
            LIMIT 1;
            """,
            (data["display_name"],)
        )
        if (row := cur.fetchone()):
            print(f"Found EXACT match based on display_name matching canonical_name:\nPlayer data: {data}\nExisting entry:")
            cur.execute("SELECT * FROM player WHERE display_name = ?", (data["display_name"],))
            existing_row = cur.fetchone()
            return row

    # could not find DB player entry with exact match in any of the fields
    return cur.fetchone()          # -> Row | None


def _find_by_fuzzy(cur: sqlite3.Cursor, data: dict[str, any], threshold: int = 90):
    """
    Try to match display_name / twitter / twitch *approximately* to canonical_name.
    Return (player_id, score) if found, else (None, 0)
    """
    cur.execute("SELECT player_id, canonical_name FROM player;")
    best_pid, best_score = None, 0

    targets = [data.get("display_name"), data.get("twitter"), data.get("twitch")]

    for row in cur.fetchall():                      # Every canonical_name in DB
        canon = row["canonical_name"]
        for cand in targets:
            if not cand:
                continue
            score = fuzz.partial_ratio(cand.lower(), canon.lower())
            if score > best_score:
                best_pid, best_score = row["player_id"], score

    return (best_pid, best_score) if best_score >= threshold else (None, 0)


def _update_player(cur: sqlite3.Cursor, player_id: int, data: dict[str, any]) -> None:
    """
    Update NULL columns for existing player entry.
    """
    try:
        cur.execute(
            """
            UPDATE player
                SET epic_id        = COALESCE(epic_id,        :epic_id),
                    display_name   = COALESCE(display_name,   :display_name),
                    country_symbol = COALESCE(country_symbol, :country_symbol),
                    twitter        = COALESCE(twitter,        :twitter),
                    twitch         = COALESCE(twitch,         :twitch)
            WHERE player_id = :player_id;
            """,
            {**data, "player_id": player_id},
        )
    except Exception as e:
        print(f"{e}")
        print(f"Exception for player:")
        print(data)
        print(f"Existing entry:")
        cur.execute("SELECT * FROM player WHERE twitch = ?", (data["twitch"],))

        row = cur.fetchone()
        for entry in row:
            print(entry)

FUZZY_THRESHOLD = 90

def find_or_create_player(cur: sqlite3.Cursor, player: dict[str, any]) -> int:
    """
    Insert the player or update missing columns if the row already exists.
    Returns the integer player_id of the resulting row.

    Attempts to find player either based on:
        - data[canonical_name] = db[canonical_name]
        - data[twitter] = db[twitter]
        - data[twitch] = db[twitch]
    If there are no exact matches, we attempt to fuzzy match:
        (rapidfuzz.fuzz.partial_ratio(a.lower(), b.lower()))
        - data[display_name] fuzzy match db[canonical_name]
        - data[twitter] fuzzy match db[canonical_name]
        - data[twitch] fuzzy match db[canonical_name]
    If fuzzy match is weak (below threshold, insert brand new row)
    """

    # exact matching
    print(f"Finding by exact:")
    row = _find_by_exact(cur, player)
    if row:
        print(f"Exact match found for player:\n{player}")
        _update_player(cur, row["player_id"], player)
        return row["player_id"]

    # fuzzy matching
    maybe_pid, score = _find_by_fuzzy(cur, player, FUZZY_THRESHOLD)
    if maybe_pid:
        _update_player(cur, maybe_pid, player)
        return maybe_pid

    # could not find player by any of the fields, create new player entry
    cur.execute(
        """
        INSERT INTO player (epic_id, canonical_name, display_name,
                            country_symbol, twitter, twitch)
        VALUES (:epic_id, :display_name, :display_name,
                :country_symbol, :twitter, :twitch);
        """,
        player,
    )
    return cur.lastrowid


def find_or_create_historic_team(cur: sqlite3.Cursor, player_ids: list[int]) -> int:
    """
    Given the *unordered* list of player_ids that make up a roster,
    return the historic_team_id representing that exact set.

    Creates the team (and the junction rows) if it does not exist yet.
    """
    player_ids_sorted = sorted(set(player_ids))
    canonical_key = '-'.join(map(str, player_ids_sorted))
    # 2. Insert-or-fetch the team row (RETURNING avoids a 2nd SELECT)
    cur.execute(
        """
        INSERT INTO historic_team (canonical_key, player_count)
        VALUES (?, ?)
        ON CONFLICT(canonical_key) DO UPDATE              -- row already there?
           SET player_count = player_count                -- no real change
        RETURNING historic_team_id;
        """,
        (canonical_key, len(player_ids)),
    )
    historic_team_id = cur.fetchone()[0]                   # always comes back

    # 3. Make sure every member is linked to that team
    cur.executemany(
        """
        INSERT OR IGNORE INTO historic_team_player (historic_team_id, player_id)
        VALUES (?, ?);
        """,
        [(historic_team_id, pid) for pid in player_ids_sorted],
    )

    return historic_team_id


def find_or_create_team(cur: sqlite3.Cursor, player_ids: list[int], event_id: int) -> int:
    pass

def find_or_create_team_event_participation(cur: sqlite3.Cursor, team_id: int, event_id: int) -> int:
    pass

def find_or_create_team_match_participation(cur: sqlite3.Cursor, team_id: int, match_id: int) -> int:
    pass

# TODO: new table – stat table

def init_from_event(event: str, region: str) -> None:

    url = get_fn_tracker_cumulative_url(event, region)
    data = ft.scrape_lb_page(url)

    session_urls = get_fn_tracker_session_urls(event, region)
    session1_event_data = ft.scrape_lb_page(session_urls[0])["event_data"]
    session2_event_data = ft.scrape_lb_page(session_urls[-1])["event_data"]

    start_date = datetime.fromisoformat(session1_event_data["start_time"]).date().isoformat()
    end_date = datetime.fromisoformat(session2_event_data["end_time"]).date().isoformat()
    event_data = {
        "name": event,
        "region": region,
        "start_date": start_date,
        "end_date": end_date,
        "gamemode": data["event_data"]["gamemode"]
    }

    team_results: list[dict] = data["results"]

    conn = sqlite3.connect("data/fncs_data.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # TODO: call find_or_create_event()

    # iterate through the leaderboard row data
    for team in team_results:

        placement = team["placement"]
        players: list[dict] = team["players"]
        points = team["points"]
        match_history = team["match_history"]

        # create player entries if they do not exist already
        player_ids = []
        for player in players:
            '''
            if player["canonical_name"] is None:
                player["canonical_name"] = match_player_db(player)
            '''
            print("-"*100)
            print(f"Attempting to add player: {player}")
            id = find_or_create_player(cur, player) # guarantees that id is returned either from existing entry or new entry
            player_ids.append(id)
        
        historic_team_id = find_or_create_historic_team(cur, player_ids)
        # team_id = find_or_create_team(cur, players, event_data, historic_team_id)

    # scrape match participations
    match_urls = data["matches"]

    for url in match_urls:
        match_results = ft.scrape_match_page(url) # to implement
        for team_result in match_results:
            # TODO:
            # get team id from the DB with the current players
            # create team match participation entry
            pass
        kill_feed = ft.scrape_match_kill_feed(url) # to implement
        for action in kill_feed:
            # TODO:
            # create match action id (use event_id)
            pass

        # TODO: kill tallyer
    
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_players_lp()
    time.sleep(1)
    print("initialized all players from LP")
    time.sleep(3)
    init_from_event("C6S2", "NAC")
