import time
import os
import requests
import numpy as np

from datetime import datetime
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from tabulate import tabulate
from pprint import pprint

from util import lp_url_to_db, get_lp_cumulative_url, to_bs4


def get_liquipedia_chrome_options():

    chrome_options = Options()
    chrome_options.add_argument("--window-size=1920,580")      # Set window size for consistency
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")     # Optional, for Linux systems
    prefs = {
        "profile.managed_default_content_settings.images": 2,  # Disable images
        "profile.managed_default_content_settings.css": 2  # Disable CSS
    }
    chrome_options.add_experimental_option("prefs", prefs)
    chrome_options.page_load_strategy = "eager"

    return chrome_options


def scrape_player(ign) -> list[dict]:
    """
    Scrapes all FNCS Grand Finals events (including Globals) for player `ign` and returns
    a list of dicts, each containing information related to a performance, in chronological order.
    
    Each performance object holds all the information in the Liquipedia columns:
    - Date
    - Placement
    - Tournament (an object with its own attributes)
    - Teammates
    - Earnings
    """

    URL = f"https://liquipedia.net/fortnite/{ign}/Results"
    player_results_page = requests.get(URL)
    soup = BeautifulSoup(player_results_page.content, "html.parser")
    
    main_content_div = soup.find("div", class_='mw-body-content mw-content-ltr')
    tournament_results_div = main_content_div.find("div", class_='table-responsive')
    results_table = tournament_results_div.find("table", class_="wikitable wikitable-striped sortable")
    tourney_entries = results_table.find_all("tr")
    
    performances: list[dict] = []

    for i in range(len(tourney_entries)):
        # all table rows, before filtering for only FNCS
        tourney_entry = tourney_entries[i]

        # Liquipedia S-Tier Event
        s_tier_anchor = tourney_entry.find("a", href="/fortnite/S-Tier_Tournaments")

        # FNCS Grand Finals - Regional
        grands_anchor = tourney_entry.find("a", string=lambda text: "Grand Finals" in text if text else False)
        grand_royale = tourney_entry.find("a", string=lambda text: "Grand Royale -" in text if text else False)
        fncs_regionals = (grands_anchor is not None or grand_royale is not None) and s_tier_anchor is not None

        # FNCS Globals (2022 Invitational, 2023 Globals, 2024 Globals)
        globals_anchor = tourney_entry.find("a", string=lambda text: "Global Championship" in text if text else False)
        invitational_anchor = tourney_entry.find("a", string=lambda text: "Invitational 2022" in text if text else False)
        fncs_globals = (globals_anchor is not None or invitational_anchor is not None) and s_tier_anchor is not None

        # filter scraped tournaments only to regional Grand Finals or Global Championships (2022 Invitational is included)
        if fncs_regionals or fncs_globals:
            info = tourney_entry.find_all("td")     # list[<td>] column data for tournament entry

            date_str = info[0].text.strip()
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            placement = int(info[1].get("data-sort-value")) 
            lp_tournament_name = info[4].text.strip()
            lp_tournament_url = f"https://liquipedia.net/{info[4].find("a").get("href")}"
            tournament = {
                "name": lp_url_to_db(lp_tournament_url)[0],
                "url": lp_tournament_url
            }

            teammate_anchors = info[5].find_all("a")
            teammates = []
            for anchor in teammate_anchors:     # len(teammate_anchors) >= 1 (empty string "" for Solo FNCS)
                teammate_str = anchor.text.strip()
                if len(teammate_str) > 0:       # teammates is sometimes empty string "" for Solo FNCS
                    teammates.append(anchor.text.strip())

            earnings_str = info[6].text.strip().replace("$", "").replace(",", "")
            earnings = int(earnings_str)
 
            performances.append({
                "date": date_obj.strftime("%Y-%m-%d"),
                "placement": placement,
                "tournament": tournament,
                "teammates": ", ".join(teammates),
                "earnings": earnings
            })

    return performances


def scrape_tournament_performances(url: str) -> list[dict]:
    
    res = requests.get(url)
    soup = BeautifulSoup(res.content, "html.parser")
    table = soup.find("div", class_=["csstable-widget", "collapsed", "general-collapsible prizepooltable"])
    table_rows = table.find_all("div", class_="csstable-widget-row")

    tournament_performances = []

    header_data = table_rows[0]
    # print(header_data.prettify())
    headers = [div.text.strip() for div in header_data.find_all("div", recursive=False)]
    # print(headers)
    name_idx = 2 if len(headers) == 3 else 3
    curr_placement = 1

    for i, row in enumerate(table_rows[1:]):
        if row.get("class", []) == ["csstable-widget-row", "ppt-toggle-expand"]:
            continue
        row_data = row.find_all("div", recursive=False)
        placement = curr_placement
        curr_placement += 1
        earnings = int(row_data[1].text.strip().replace("$", "").replace(",", ""))
        names = []
        name_divs = row_data[name_idx].find_all("a")
        for j, tag in enumerate(name_divs):
            name = tag.text.strip()
            if len(name) > 0:
                names.append(name)

        tournament_performances.append({
            "names": names,
            "placement": placement,
            "earnings": earnings,
        })

    return tournament_performances


def scrape_players():
    player_urls = {
        "Europe": "https://liquipedia.net/fortnite/Portal:Players/Europe",
        "North America": "https://liquipedia.net/fortnite/Portal:Players/North_America",
        "South America": "https://liquipedia.net/fortnite/Portal:Players/South_America",
        "Asia": "https://liquipedia.net/fortnite/Portal:Players/Asia",
        "Oceania": "https://liquipedia.net/fortnite/Portal:Players/Oceania",
        "Middle East and Africa": "https://liquipedia.net/fortnite/Portal:Players/MEA"
    }
    players = []
    for region, url in player_urls.items():
        res = requests.get(url)
        soup = BeautifulSoup(res.content, "html.parser")
        player_data = soup.find("div", style="overflow-x:auto")
        country_headers = player_data.find_all("h3")
        country_tables = player_data.find_all("table", class_="wikitable collapsible smwtable")
        countries = list(zip(country_headers, country_tables))
        for header, table in countries:
            country_name = header.find("span").find("span")["id"]
            for tr in table.find_all("tr")[2:]:
                cells = tr.find_all("td")
                name_cell = cells[0].find("a")
                profile_url = name_cell["href"]
                name = name_cell.get_text(strip=True)
                legal_name = val if (val := cells[1].get_text(strip=True)) else None
                team_cell = cells[2].find_all("a") # logo link and text link
                team_url = team_cell[-1]["href"] if team_cell else None
                team_name = team_cell[-1].get_text(strip=True) if team_cell else None
                socials = cells[3].find_all("a")
                # print(f"socials for player {name}:")
                # pprint(socials)
                twitter = twitch = None
                for a in socials:
                    platform_class = a.find("i").get("class")
                    # print(f"platform_class: {platform_class}")
                    if "lp-twitch" in platform_class:
                        # print(f"\tFound twitch for player {name}")
                        twitch = a.get("href").rsplit('/', 1)[-1]
                    elif "lp-twitter" in platform_class:
                        # print(f"\tFound twitter for player {name}")
                        twitter = a.get("href").rsplit('/', 1)[-1]
                players.append({
                    "name": name,
                    "profile_url": profile_url,
                    "legal_name": legal_name,
                    "team_name": team_name,
                    "team_url": team_url,
                    "region": region,
                    "country": country_name,
                    "twitter": twitter,
                    "twitch": twitch
                })
    return players


def main():
    event = "2020 Invitational"
    region = "NAE"
    lp_tournament_url = get_lp_cumulative_url(event, region)
    results = scrape_tournament_performances(lp_tournament_url)
    print(tabulate(results, headers="keys", tablefmt="grid"))


def get_players():
    players = scrape_players()
    pprint(players)
    for player in players[:100]:
        pprint(player)


if __name__ == "__main__":
    # main()
    get_players()
