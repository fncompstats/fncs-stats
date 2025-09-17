from collections import defaultdict

from tabulate import tabulate
from pprint import pprint

from util import get_fn_tracker_session_urls, get_lp_cumulative_url
import fntracker_scraper as ft
import fntracker_selenium_scraper as fts
import liquipedia_scraper as lp
from fn_tracker_selenium_scraper import *
from liquipedia_scraper import *


def get_id_tournament_map(event: str, region: str) -> dict:

    lp_url = get_lp_cumulative_url(event, region)
    lp_tournament_performances = lp.scrape_tournament_performances(lp_url)
    ft_url = get_fn_tracker_cumulative_url(event, region)
    ft_tournament_performances = fst.scrape_session_performances(ft_url)
    print(tabulate(lp_tournament_performances, headers="keys", tablefmt="grid"))
    print(tabulate(ft_tournament_performances, headers="keys", tablefmt="grid"))
    name_to_ign = {}
    name_to_ft_profile = {}

    for i, team_perf in enumerate(lp_tournament_performances):
        players_db = team_perf["names"]
        display_names = ft_tournament_performances[i]["player_display_names"]
        profile_paths = ft_tournament_performances[i]["player_profile_paths"]
        for j, player in enumerate(players_db):
            name_to_ign[player] = display_names[j]
            name_to_ft_profile[player] = profile_paths[j]

    return name_to_ign, name_to_ft_profile


def get_teams(event: str, region: str) -> set[tuple[str]]:
    """
    Returns a list of all the teams participating in the tournament
    """
    session_urls = get_fn_tracker_session_urls(event, region)
    tourney_info = scrape_session_info(session_urls[0])
    mode = tourney_info["mode"]
    num_teams = 100/mode

    match_urls: list[str] = get_match_urls(event, region)

    teams: set[tuple] = set()
    for url in match_urls:
        match_performances: list[dict] = scrape_match_performances(url)

        for team_perf in match_performances:
            players = team_perf["names"]
            players_tuple = tuple(sorted(players))
            teams.add(players_tuple)

            if len(teams) == mode*num_teams:
                print(f"breaking: len(teammate_map) == {len(teammate_map)}")
                return teams

    return teams


def get_teammate_map(event: str, region: str) -> dict:
    """
    Returns a dict mapping each player to a list of all their teammates
    """
    session_urls = get_fn_tracker_session_urls(event, region)
    tourney_info = scrape_session_info(session_urls[0])
    mode = tourney_info["mode"]
    num_teams = 100/mode

    match_urls: list[str] = get_match_urls(event, region)

    teammate_map = {}
    for url in match_urls:
        match_performances: list[dict] = scrape_match_performances(url)

        for team_perf in match_performances:
            players = team_perf["names"]

            for player in players:

                if player not in teammate_map:
                    teammate_map[player] = set()

                teammate_map[player].update({other_player for other_player in players if player != other_player})

            if len(teammate_map) == mode*num_teams:
                print(f"breaking: len(teammate_map) == {len(teammate_map)}")
                return teammate_map

    return teammate_map


def get_tournament_performances_from_sessions(event: str, region: str) -> list[dict]:
    cumulative_keys = {"points", "matches_played", "matches_won", "total_placement", "total_time_alive_seconds", "eliminations", "deaths"}

    session_urls = get_fn_tracker_session_urls(event, region)
    # print(f"session_urls: {session_urls}")

    tournament_performances: dict[str,dict] = {}        # aggregates the results

    for i, url in enumerate(session_urls):      # day 1 and day 2 are scraped separately
        # print(f"type(url): {type(url)}")
        session_performances: list[dict] = scrape_session_performances(url)     # all the team performances for a given session
        print(tabulate(session_performances, headers="keys", tablefmt="grid"))

        for j, team_perf in enumerate(session_performances):
            team_key = "".join(sorted(name for name in team_perf["player_profile_paths"]))        # acts as the id for a team so stats are aggregated correctly
            # print(team_key)

            if team_key not in tournament_performances:
                tournament_performances[team_key] = team_perf
            else:
                team_stats = tournament_performances[team_key]
                for key, value in team_perf.items():
                    if key in cumulative_keys:
                        team_stats[key] += value

    # final placement still needs to be determined
    # sort list of dicts by key "total_points" and then iterate and assign "final_placement" to index + 1
    sorted_tournament_performances = sorted(
        tournament_performances.values(), key=lambda x: x["points"], reverse=True
    )
    # pprint(sorted_tournament_performances)
    for i, team_perf in enumerate(sorted_tournament_performances, start=1):
        team_perf["final_placement"] = i

    return sorted_tournament_performances


def get_match_urls(event: str, region: str) -> list[str]:
    fn_tracker_session_urls = get_fn_tracker_session_urls(event, region)
    match_urls = []
    for url in fn_tracker_session_urls:
        session_match_urls = scrape_match_urls(url)
        match_urls.extend(session_match_urls)

    return match_urls


def get_tournament_performances_from_matches(event: str, region: str) -> list[dict]:
    
    match_urls = get_match_urls(event, region)
    # print(f"len(match_urls): {len(match_urls)}")
    cumulative_keys = {"points", "eliminations", "time_played_seconds"}

    tournament_performances: dict[str,dict] = {}

    for i, url in enumerate(match_urls):
        match_performances: list[dict] = scrape_match_performances(url)

        for j, team_perf in enumerate(match_performances):
            team_key = ",".join(sorted(name for name in team_perf["names"]))
            
            if team_key not in tournament_performances:
                tournament_performances[team_key] = team_perf
            else:
                to_aggregate = tournament_performances[team_key]
                for key, value in team_perf.items():
                    if key in cumulative_keys:
                        to_aggregate[key] += value

    sorted_tournament_performances = sorted(
        tournament_performances.values(), key=lambda x: x["points"], reverse=True
    )
    for i, team_perf in enumerate(sorted_tournament_performances, start=1):
        team_perf["final_placement"] = i

    return sorted_tournament_performances


def get_match_performances(event: str, region: str) -> list[list[dict]]:

    match_urls = get_match_urls(event, region)
    match_performances = []
    for url in match_urls:
        match_perfs = scrape_match_performances(url)
        match_performances.append(match_perfs)

    return match_performances


def get_tournament_match_feeds(event: str, region: str) -> list[list[dict]]:

    match_urls = []
    for session_url in get_fn_tracker_session_urls(event, region):
        session_match_urls = scrape_match_urls(session_url)
        match_urls.extend(session_match_urls)

    tournament_match_feeds = []
    for i, url in enumerate(match_urls):
        match_feed = scrape_game_feed(url)
        tournament_match_feeds.append(match_feed)

    return tournament_match_feeds


def get_individual_tournament_stats(event: str, region: str) -> dict[str, dict]:
    """
    Tallys and returns cumulative individual tournament statistics for each player:
    - eliminiations, deaths, knocks, knocked, finishes, revived, rebooted
    """
    teams = get_teams(event, region)      # dict: player -> {teammate1, teammate2, ...}
    match_feeds: list[list[dict]] = get_tournament_match_feeds(event, region)
    match_performances: list[dict] = get_match(event, region)

    for match_feed in match_feeds:
        match_stats = get_individual_match_stats(match_feed, match_performances)
        pass

    return



def get_individual_match_stats(match_performances, match_feed: list[dict]) -> dict:

    individual_stats = {player: {"eliminations": 0,
                                 "deaths": 0,
                                 "knocks": 0,
                                 "knocked": 0,
                                 "finishes": 0,
                                 "revived": 0,
                                 "rebooted": 0}
                        for player in teammate_map}

    team_status: dict[str, dict] = {}

    for team in teams:
        status = {
            "players": {
                player: "dead"
            for p in team},
            "alive_lb": 3,
            "wiped": False
        }
        for player in team: 
            team_status[player] = status        # shared between teammates

    match_urls = get_match_urls()
    winning_team = scrape_match_performances()


if __name__ == '__main__':
    event = "C4S2"
    region = "NAC"

    # testing tournament_performances_from_sessions()
    '''
    tournament_performances_from_sessions = get_tournament_performances_from_sessions(event, region)
    tournament_performances_print = list(tournament_performances_from_sessions.values())
    print(tabulate(tournament_performances_from_sessions, headers="keys", tablefmt="grid"))
    '''

    # testing tournament_performances_from_matches()
    '''
    tournament_performances_from_matches = get_tournament_performances_from_matches(event, region)
    print(tabulate(tournament_performances_from_matches, headers="keys", tablefmt="grid"))
    '''
    
    # testing get_id_tournament_map
    '''
    name_to_ign, name_to_ft_profile = get_id_tournament_map(event, region)
    pprint(name_to_ign)
    pprint(name_to_ft_profile)
    '''

    # testing get_teammate_map
    teammate_map = get_teammate_map(event, region)
    pprint(teammate_map)

    # testing get_individual_tournament_stats
    match_feeds = get_tournament_match_feeds(event, region)
    for i, feed in enumerate(match_feeds):
        print(tabulate(feed, headers="keys", tablefmt="grid"))
