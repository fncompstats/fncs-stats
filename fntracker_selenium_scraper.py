import re
import requests
import time
import undetected_chromedriver as uc

from datetime import datetime

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from tabulate import tabulate
from pprint import pprint

from util import get_fn_tracker_cumulative_url, get_fn_tracker_session_urls, duration_str_to_seconds, to_bs4, print_dict_list


def get_chrome_options():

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


def get_uc_options():

    uc_options = uc.ChromeOptions()
    uc_options.add_argument("--window-size=1920,580")
    uc_options.add_argument("--disable-burl-features=AutomationControlled")

    return uc_options


def scrape_session_info(url: str) -> dict:
    """
    Scrapes and returns information regarding tournament:
        - Mode
        - Format: points for placement and eliminations
        - Date: date of event
        - Time: local time of event
    """
    driver = webdriver.Chrome(options=get_chrome_options())
    try:
        driver.set_page_load_timeout(5) 
        driver.get(url)
        driver.maximize_window()

        wait = WebDriverWait(driver, 5)

        # Scrape Point and Elimination Format
        point_format_lists = driver.find_elements(By.CSS_SELECTOR, "div.fne-scores__list")
        placement_format_entries = point_format_lists[0].find_elements(By.CSS_SELECTOR, "div.fne-scores__entry")

        placement_format = {}
        print("Placement Format:")
        for i, entry in enumerate(placement_format_entries):
            spans = entry.find_elements(By.TAG_NAME, "span")
            if len(spans) >= 2:
                desc = spans[0].text.strip()
                numbers = re.findall(r'\d+', desc)
                place = 1 if (len(numbers) == 0 and i == 0) else int(numbers[0])
                score = int(spans[1].text.replace("+", "").strip())
                print(f"{place}: {score}")
                placement_format[place] = score

        print("Elimination Format")
        elim_format_entries = point_format_lists[1].find_elements(By.CSS_SELECTOR, "div.fne-scores__entry")
        spans = elim_format_entries[0].find_elements(By.TAG_NAME, "span")
        desc = spans[0].text.strip()
        score = spans[1].text.replace("+", "").strip()
        print(f"{desc}: {score}")

        table = wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))
        row = table.find_element(By.XPATH, ".//tr[starts-with(@id, 'row')]")
        row_data = row.find_elements(By.TAG_NAME, "td")
        names_div = row_data[1].find_elements(By.CSS_SELECTOR, "div.fne-leaderboard__player-name")
        mode = len(names_div)

        return {
            "mode": mode,
            "placement_format": placement_format,
            "elimination_format": score
        }

    except Exception as scraping_error:
        print(f"Error scraping url: {url}")
        print(f"{scraping_error}")

    finally:
        if driver.session_id:
            driver.quit()

    return None


def scrape_session_performances(url: str) -> list[dict]:
    """
    Scrapes and returns the following for every participating team for the given session:
        - Display names
        - Profile paths
        - Session placement
        - Matches played
        - Matches won
        - Total points
        - Total placement
        - Total time alive (in seconds)
        - Total eliminations
        - Total deaths
    """
    driver = webdriver.Chrome(options=get_chrome_options())
    try:
        driver.set_page_load_timeout(5) 
        driver.get(url)
        driver.maximize_window()

        wait = WebDriverWait(driver, 5)

        # Scrape Point and Elimination Format
        point_format_lists = driver.find_elements(By.CSS_SELECTOR, "div.fne-scores__list")
        placement_format_entries = point_format_lists[0].find_elements(By.CSS_SELECTOR, "div.fne-scores__entry")

        print("Placement Format:")
        for i, entry in enumerate(placement_format_entries):
            spans = entry.find_elements(By.TAG_NAME, "span")
            if len(spans) >= 2:
                desc = spans[0].text.strip()
                numbers = re.findall(r'\d+', desc)
                place = 1 if (len(numbers) == 0 and i == 0) else int(numbers[0])
                score = int(spans[1].text.replace("+", "").strip())
                print(f"{place}: {score}")

        print("Elimination Format")
        elim_format_entries = point_format_lists[1].find_elements(By.CSS_SELECTOR, "div.fne-scores__entry")
        spans = elim_format_entries[0].find_elements(By.TAG_NAME, "span")
        desc = spans[0].text.strip()
        score = spans[1].text.replace("+", "").strip()
        print(f"{desc}: {score}")

        # Scrape Column attributes
        headers = []
        table_headers = driver.find_elements(By.CSS_SELECTOR, "thead th")
        print("Table headers and attributes")
        for index, header in enumerate(table_headers):
            header_text = header.text.strip()
            header_class = header.get_attribute("class")
            headers.append(header_text)
        print(f"Headers: {headers}")

        # Scrape table stats
        # Interactively locate and click each of the table rows and then scrape game stats from side
        table = wait.until(EC.presence_of_element_located((By.TAG_NAME, "table")))

        rows = table.find_elements(By.XPATH, ".//tr[starts-with(@id, 'row')]")
        print(f"Found {len(rows)} team entries to process")

        performances = []
        for i, row in enumerate(rows):
            try:
                print(f"Clicking row {i} with ID: {row.get_attribute("id")}")
                # driver.execute_script("arguments[0].scrollIntoView(true);", row)
                row.click()

                side_div = wait.until(
                    EC.presence_of_element_located((By.CLASS_NAME, "fne-affix"))
                )
                side_content = side_div.text.strip()

                player_display_names = []       # The in-game nametags of the players during the tournament
                player_profile_paths = []
                WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "fne-affix__players"))
                )
                display_names_div = side_div.find_elements(By.CLASS_NAME, "fne-affix__player-name")     # Find the innermost <a> tag inside the player names div
                for name_tag in display_names_div:
                    display_name = name_tag.text.strip()
                    profile_path = name_tag.get_attribute("href")
                    match = re.search(r"/profile/all/([^/]+)", profile_path)
                    profile_path = match.group(1)

                    player_display_names.append(display_name)
                    player_profile_paths.append(profile_path)

                aggregate_stats = {}
                aggregate_stats_div = side_div.find_element(By.CLASS_NAME, "fne-affix__stats")
                stat_labels = aggregate_stats_div.find_elements(By.CSS_SELECTOR, "span.fne-affix__stat-name")
                stat_values = aggregate_stats_div.find_elements(By.CSS_SELECTOR, "span.fne-affix__stat-value")

                for j, label in enumerate(stat_labels):
                    aggregate_stats[label.text.strip().lower()] = stat_values[j].text.strip().lower()
                
                damage = aggregate_stats.pop("damage", "damage not found")
                damage_recieved = aggregate_stats.pop("damage recv.", "damage recv. not found")

                points = int(aggregate_stats.pop("points", -1).replace(",", ""))
                matches = int(aggregate_stats.pop("matches", -1))
                wins = int(aggregate_stats.pop("wins", -1))
                avg_points = float(aggregate_stats.pop("avg. points", -1.0))
                avg_placement = float(aggregate_stats.pop("avg. place", -1.0))
                eliminations = int(aggregate_stats.pop("eliminations", -1))
                avg_eliminations = float(aggregate_stats.pop("avg. elims", -1.0))
                kd_ratio = float(aggregate_stats.pop("k/d ratio", -1.0))
                avg_time_alive_str = aggregate_stats.pop("avg. time alive", "0m 0s")
                match = re.match(r'(?:(\d+)m)?\s*(?:(\d+)s)?', avg_time_alive_str.strip())
                if not match:
                    raise ValueError("Invalid duration format")
                # Extract the minute and second parts, defaulting to 0 if not found
                minutes = int(match.group(1)) if match.group(1) else 0
                seconds = int(match.group(2)) if match.group(2) else 0
                avg_time_alive_seconds = minutes * 60 + seconds

                # extract cumulative stats from averages and ratios
                deaths = (eliminations/kd_ratio) if (kd_ratio != 0.0) else (matches * 2)
                total_time_alive_seconds = round(avg_time_alive_seconds * matches)
                total_placement = round(avg_placement * matches)

                # change to only return totals (no averages or ratios)
                performances.append({
                    "session_placement": i+1,
                    "player_display_names": player_display_names,
                    "player_profile_paths": player_profile_paths,
                    "points": points,
                    "matches_played": matches,
                    "matches_won": wins,
                    "total_placement": total_placement,
                    "total_time_alive_seconds": total_time_alive_seconds,
                    "eliminations": eliminations,
                    "deaths": deaths
                })

            except Exception as row_error:
                print(f"Error processing row {i}: {row_error}")

        return performances

    except Exception as scraping_error:
        print(f"Error scraping url: {url}")
        print(f"{scraping_error}")

    finally:
        if driver.session_id:
            driver.quit()

    return None


def scrape_match_urls(session_url: str) -> list[str]:

    matches_url = session_url + "#matches"
    driver = webdriver.Chrome(options=get_chrome_options())

    try:
        # driver.set_page_load_timeout(10) 
        driver.get(matches_url)

        match_container = WebDriverWait(driver, 10).until(
            # driver still quits too early, need to find
            # EC.presence_of_element_located((By.CSS_SELECTOR, "div.fn-event-match__container"))
            lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.fn-event-match__container a")) > 0
        )
        match_container = driver.find_element(By.CSS_SELECTOR, "div.fn-event-match__container")
        # driver.execute_script("window.stop()")

        match_container = BeautifulSoup(match_container.get_attribute("outerHTML"), "html.parser")

        match_tags = match_container.find_all("a")
        match_urls = ["https://fortnitetracker.com" + tag.get("href") for tag in match_tags]

        return match_urls[::-1]

    except Exception as scraping_error:
        print(f"Error scraping url: {url}")
        print(f"{scraping_error}")

    finally:
        if driver.session_id:
            driver.quit()

    return None


def scrape_match_performances(url: str) -> list[dict]:
    """
    Scrapes the standings of a single match.
    """
    driver = webdriver.Chrome(options=get_chrome_options())
    driver.get(url)
    driver.maximize_window()

    wait = WebDriverWait(driver, 10)
    match_placements_table = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.trn-table.trn-table--alternating")))

    table = BeautifulSoup(match_placements_table.get_attribute("outerHTML"), "html.parser")
    table_body = table.find("tbody")
    table_rows = table_body.find_all("tr")

    match_performances = []
    for i, tr in enumerate(table_rows):
        # print(f"i: {i}")
        tr_data = tr.find_all("td")
        place = i+1
        tags = tr_data[1].find_all("a")
        names = [tag.text.strip() for tag in tags]
        profile_paths = [tag.get("href") for tag in tags]
        points = int(tr_data[2].text.strip())
        eliminations = int(tr_data[3].text.strip())

        time_played_str = tr_data[4].text.strip()
        match = re.match(r'(?:(\d+)m)?\s*(?:(\d+)s)?', time_played_str.strip())
        if not match:
            raise ValueError("Invalid duration format")
        minutes = int(match.group(1)) if match.group(1) else 0
        seconds = int(match.group(2)) if match.group(2) else 0
        time_played = minutes * 60 + seconds

        match_performances.append({
            "session_placement": place,
            "names": names,
            "profile_paths": profile_paths,
            "points": points,
            "eliminations": eliminations,
            "time_played_seconds": time_played
        })
        # [print(f"{key}: {value}") for (key, value) in match_performances[-1].items()]

    driver.quit()
    return match_performances


def scrape_game_feed(match_details_url: str) -> list[dict]:
    try:
        driver = webdriver.Chrome(options=get_chrome_options())
        driver.get(match_details_url)
        driver.maximize_window()

        wait = WebDriverWait(driver, 10)
        trn_tabs_ul = wait.until(EC.presence_of_element_located((By.XPATH, "//ul[@class='trn-tabs']")))
        # print(to_bs4(trn_tabs_ul).prettify())
        tabs_li = trn_tabs_ul.find_elements(By.TAG_NAME, "li")      # list[<li>]
        game_feed_li = tabs_li[1]       # <li>
        # print(to_bs4(game_feed_li).prettify())
        game_feed_div = game_feed_li.find_element(By.TAG_NAME, "div")

        # print(game_feed_div.get_attribute("class"))

        if "trn-tabs__item trn-tabs__item--disabled" in game_feed_div.get_attribute("class"):
            print("game feed is unavailable for this session")
            return None

        # print("game feed is available")

        game_feed_div.click()
        games_table = driver.find_element(By.XPATH, "//table[@class='trn-table trn-table--alternating']")
        table_body = games_table.find_element(By.TAG_NAME, "tbody")
        table_rows = table_body.find_elements(By.TAG_NAME, "tr")

        game_feed = []
        for row in table_rows:
            # print(to_bs4(row).prettify())
            row_data = row.find_elements(By.TAG_NAME, "td")
            timestamp = row_data[0].text.strip()
            timestamp_seconds = duration_str_to_seconds(timestamp)
            feed_msg = row_data[1].text.strip()

            res = re.split(r'\s+(killed|knocked|disconnected)\b', feed_msg)
            print(f"res: {res}")

            game_feed.append({
                "timestamp": timestamp_seconds,
                "player1": res[0],
                "action": res[1],
                "player2": res[2] if res[2] else None
            })

        return game_feed

    except Exception as scraping_error:
        print(f"Error scraping url: {url}")
        print(f"{scraping_error}")

    finally:
        if driver.session_id:
            driver.quit()

    return None


if __name__ == '__main__':

    event = "C5S3"
    region = "EU"

    # get all the session page urls for a given event
    fn_tracker_session_urls = get_fn_tracker_session_urls(event, region)       # 1 or 2
    
    # get session metadata
    session_info = scrape_session_info(fn_tracker_session_urls[0])
    pprint(session_info)

    '''
    # print session performances for all teams
    for url in fn_tracker_session_urls:
        performances = scrape_session_performances(url)
        print(tabulate(performances, headers="keys", tablefmt="grid"))
    '''

    # get all the 6 or 12 match urls for a tournament
    match_urls = []
    for url in fn_tracker_session_urls:
        session_match_urls = scrape_match_urls(url)
        [print(url) for url in session_match_urls]
        match_urls.extend(session_match_urls)

    # match_performances = scrape_match_performances(match_urls[1])
    # print(tabulate(match_performances, headers="keys", tablefmt="grid"))

    game_feed = scrape_game_feed(match_urls[5])
    [print(f"timestamp: {event["timestamp"]}\naction: {event["action"]}\nplayer1: {event["player1"]}\nplayer2: {event["player2"]}\n") for event in game_feed]
    print(tabulate(game_feed, headers="keys", tablefmt="grid"))
