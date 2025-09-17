from curl_cffi import requests
from bs4 import BeautifulSoup
from pprint import pprint
import json
import re


def scrape_lb_page(url: str):

    response = requests.get(
            url,
            # params=params, 
            impersonate='chrome')

    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
    else:
        f'response error: {response.status_code}'

    for script in soup.find_all('script', {'type': 'text/javascript'}):
        if script.string and 'var imp_leaderboard' in script.string:
            content_lb = script.string
        elif script.string and 'var imp_matches' in script.string:
            content_matches = script.string
        elif script.string and 'var imp_eventWindow' in script.string:
            content_event_window = script.string

    if content_lb:
        match = re.search(r'var imp_leaderboard\s*=\s*(\{.*?\});', content_lb, re.DOTALL)
        if match:
            js_object = match.group(1)
            try:
                data = json.loads(js_object)
            except json.JSONDecodeError:
                js_object_cleaned = js_object.replace("'", '"')  # Basic single-to-double quote replacement
                js_object_cleaned = re.sub(r',\s*}', '}', js_object_cleaned)  # Remove trailing commas
                js_object_cleaned = re.sub(r',\s*\]', ']', js_object_cleaned)
                data = json.loads(js_object_cleaned)

    results = []
    for entry in data['entries']:
        placement = entry['rank']
        points = entry['pointsEarned']
        players = []
        for player_id in entry['teamAccountIds']:
            if player_id in data['internal_Accounts']:
                esportsNickname = data['internal_Accounts'][player_id].get('esportsNickname')
                if esportsNickname is not None:
                    esportsNickname.strip()
                    print(f"stripped esports nickname: {esportsNickname}")
                    print(f"stripped esports nickname length: {len(esportsNickname)}")
                nickname = data['internal_Accounts'][player_id].get('nickname')
                country_symbol = data['internal_Accounts'][player_id].get('countryCode')
                twitter = data['internal_Accounts'][player_id].get("twitter")
                twitch = data['internal_Accounts'][player_id].get("twitch")
                players.append({
                    "epic_id": player_id,
                    "canonical_name": esportsNickname,
                    "display_name": nickname,
                    "country_symbol": country_symbol,
                    "twitter": twitter,
                    "twitch": twitch
                })
        match_history = []
        for i, game in enumerate(entry['sessionHistory']):
            match_number = i+1
            match_id = game['sessionId']
            end_time = game['endTime']
            match_stats = game['matchStats']
            stats = {
                "elims": match_stats['elims'],
                "placement": match_stats['placement'],
                "time_alive": match_stats['timeAlive']
            }
            match_history.append({
                "match_number": match_number,
                "match_id": match_id,
                "end_time": end_time,
                "stats": stats
            })
        results.append({ 
            "placement": placement,
            "points": points,
            "players": players,
            "match_history": match_history
        })

    matches = []
    # getting match links
    if content_matches:
        match = re.search(r'var imp_matches\s*=\s*(\[.*?\]);', content_matches, re.DOTALL)
        if match:
            js_object = match.group(1)
            try:
                data = json.loads(js_object)
            except json.JSONDecodeError:
 
                js_object_cleaned = re.sub(r',\s*}', '}', js_object_cleaned)  # Remove trailing commas
                js_object_cleaned = re.sub(r',\s*\]', ']', js_object_cleaned)
                data = json.loads(js_object_cleaned)

    for i, entry in enumerate(data):
        match_number = i+1
        match_id = entry['sessionId']
        start_time = entry['startTime']
        winners = entry['winners']

    if content_event_window:
        match = re.search(r'var imp_eventWindow\s*=\s*(\{.*?\});', content_event_window, re.DOTALL)
        if match:
            js_object = match.group(1)
            try:
                data = json.loads(js_object)
            except json.JSONDecodeError:
                js_object_cleaned = js_object.replace("'", '"')  # Basic single-to-double quote replacement
                js_object_cleaned = re.sub(r',\s*}', '}', js_object_cleaned)  # Remove trailing commas
                js_object_cleaned = re.sub(r',\s*\]', ']', js_object_cleaned)
                data = json.loads(js_object_cleaned)

    event_data = {
        "start_time": data["beginTime"],
        "end_time": data["endTime"],
        "gamemode": len(results[0]["players"])
    }

    return {
        "event_data": event_data,
        "results": results,
        "matches": matches
    }


def scrape_match_page(url: str):
    response = requests.get(f'https://fortnitetracker.com/events/sessions/{id}', params=params, impersonate='chrome')
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
    else:
        f'response error: {response.status_code}'


def scrape_match_kill_feed(url: str):
    response = requests.get(f'https://fortnitetracker.com/events/sessions/{id}', params=params, impersonate='chrome')
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
    else:
        f'response error: {response.status_code}'


def scrape_profile(url: str):
    pass


if __name__ == '__main__':
    url = "https://fortnitetracker.com/events/epicgames_S34_FNCSMajor2_Final_NAC?window=S34_FNCSMajor2_Final_Day2_NAC"
    lb_page_data = scrape_lb_page(url)
    # pprint(lb_page_data, indent=4)
