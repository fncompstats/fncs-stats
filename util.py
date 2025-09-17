import re
from bs4 import BeautifulSoup


EVENTS = [
    "C1S10", 
    "C2S1", "C2S2", "2020 Invitational", "C2S3", "C2S4", "C2S5", "C2S6", "C2S7", "All-Star", "C2S8", "Grand Royale", 
    "C3S1", "C3S2", "C3S3", "2022 Invitational", 
    "C4S1", "C4S2", "C4S3", "2023 Globals", 
    "C5S1", "C5S2", "C5S3", "2024 Globals",
    "C6S1"
]

REGIONS_FOR_EVENT = {
    "C1S10": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S1": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S2": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "2020 Invitational": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S3": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S4": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S5": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S6": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S7": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "All-Star": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C2S8": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "Grand Royale": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C3S1": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C3S2": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C3S3": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "2022 Invitational": ["Global"],
    "C4S1": ["EU", "NAE", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C4S2": ["EU", "NAC", "BR", "ASIA", "OCE", "ME"],
    "C4S3": ["EU", "NAC", "BR", "ASIA", "OCE", "ME"],
    "2023 Globals": ["Global"],
    "C5S1": ["EU", "NAC", "BR", "ASIA", "OCE", "ME"],
    "C5S2": ["EU", "NAC", "BR", "ASIA", "OCE", "ME"],
    "C5S3": ["EU", "NAC", "BR", "ASIA", "OCE", "ME"],
    "2024 Globals": ["Global"],
    "C6S1": ["EU", "NAC", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C6S2": ["EU", "NAC", "NAW", "BR", "ASIA", "OCE", "ME"],
    "C6S3": ["EU", "NAC", "NAW", "BR", "ASIA", "OCE", "ME"],
}

FN_TRACKER_CUMULATIVE_URLS = {
    # C1 Grands
    "C1S10": "https://fortnitetracker.com/events/epicgames_S10_FNCS_Finals_{region_upper}",     # C1S10

    # C2 Grands
    "C2S1": "https://fortnitetracker.com/events/epicgames_S11_FNCS_Finals_{region_upper}",      # C2S1
    "C2S2": "https://fortnitetracker.com/events/epicgames_s12_fncs_finals_pc_{region_lower}?window=S12_FNCS_Finals_{region_upper}_PC_Event5",      # C2S2
    "2020 Invitational": "https://fortnitetracker.com/events/epicgames_S12_FNCS_Invitational_{region_upper}_Week3",       # 2020 Invitational
    "C2S3": "https://fortnitetracker.com/events/epicgames_S13_FNCS_{region_upper}_Finals_PC",      # C2S3
    "C2S4": "https://fortnitetracker.com/events/epicgames_S14_FNCS_Finals_{region_upper}_PC_Grandfinals?window=S14_FNCS_Finals_{region_upper}_PC_Grandfinals_Event2&sm=floating",      # C2S4
    "C2S5": "https://fortnitetracker.com/events/epicgames_S15_FNCS_GrandFinals_{region_upper}?window=S15_FNCS_GrandFinals_{region_upper}_Round2&sm=floating",      # C2S5
    "C2S6": "https://fortnitetracker.com/events/epicgames_S16_FNCS_Finals_{region_upper}?window=S16_FNCS_Finals_{region_upper}_Round2&sm=floating",        # C2S6
    "All-Star": "https://fortnitetracker.com/events/epicgames_S17_FNCS_SoloFinals_{region_upper}",     # All-Star
    "C2S7": "https://fortnitetracker.com/events/epicgames_S17_FNCS_Finals_{region_upper}?window=S17_FNCS_Finals_{region_upper}_Round2&sm=floating",        # C2S7
    "C2S8": "https://fortnitetracker.com/events/epicgames_S18_FNCS_Finals_{region_upper}?window=S18_FNCS_Finals_{region_upper}_Round2&sm=floating",        # C2S8
    "Grand Royale": "https://fortnitetracker.com/events/epicgames_S18_GrandRoyale_Finals_{region_upper}?window=S18_GrandRoyale_Finals_{region_upper}_Round2&sm=floating",      # Grand Royale

    # C3 Grands
    "C3S1": "https://fortnitetracker.com/events/epicgames_S19_FNCS_Finals_{region_upper}?window=S19_FNCS_Finals_{region_upper}_Round2&sm=floating",        # C3S1
    "C3S2": "https://fortnitetracker.com/events/epicgames_S20_FNCS_Finals_{region_upper}?window=S20_FNCS_Finals_{region_upper}_Round2&sm=floating",        # C3S2
    "C3S3": "https://fortnitetracker.com/events/epicgames_S21_FNCS_Finals_{region_upper}?window=S21_FNCS_Finals_{region_upper}_Round2&sm=floating",        # C3S3
    "2022 Invitational": "https://fortnitetracker.com/events/epicgames_S22_Invitational?window=S22_Invitational_Day2&sm=floating",      # 2022 Invitational

    # C4 Grands
    "C4S1": "https://fortnitetracker.com/events/epicgames_S23_FNCS_Major1_GrandFinals_{region_upper}?window=S23_FNCS_Major1_GrandFinals_{region_upper}_Day2&sm=S23FNCS_FloatingLeaderboardDef",        # C4S1
    "C4S2": "https://fortnitetracker.com/events/epicgames_S24_FNCS_Major2_GrandFinals_{region_upper}?window=S24_FNCS_Major2_GrandFinals_{region_upper}_Day2&sm=S24FNCS_GrandFinalsFloatingLeaderboardDef",     # C4S2
    "C4S3": "https://fortnitetracker.com/events/epicgames_S25_FNCS_Major3_GrandFinals_{region_upper}?window=S25_FNCS_Major3_GrandFinals_{region_upper}_Day2&sm=S25FNCS_GrandFinalsFloatingLeaderboardDef",     # C4S3
    "2023 Globals": "https://fortnitetracker.com/events/epicgames_FNCSGC_2023",        # 2023 Globals

    # C5 Grands
    "C5S1": "https://fortnitetracker.com/events/epicgames_S28_FNCS_Major1_GrandFinals_{region_upper}?window=S28_FNCS_Major1_GrandFinalDay2_{region_upper}&sm=S28_FNCS_Major1_GrandFinalDay2_CumulativeLeaderboardDef",     # C5S1
    "C5S2": "https://fortnitetracker.com/events/epicgames_S29_FNCS_Major2_GrandFinals_{region_upper}?window=S29_FNCS_Major2_GrandFinalDay2_{region_upper}&sm=S29_FNCS_Major2_GrandFinalDay2_CumulativeLeaderboardDef",     # C5S2
    "C5S3": "https://fortnitetracker.com/events/epicgames_S30_FNCS_Major3_GrandFinals_{region_upper}?window=S30_FNCS_Major3_GrandFinalDay2_{region_upper}&sm=S30_FNCS_Major3_GrandFinalDay2_CumulativeLeaderboardDef",     # C5S3
    "2024 Globals": "https://fortnitetracker.com/events/epicgames_BambiRaptor?window=BambiRaptor_Day2&sm=FNCSLAN_FinalCumulativeLeaderboardDef",       # 2024 Globals
    "C6S1": "https://fortnitetracker.com/events/epicgames_S33_FNCSMajor1_Final_{region_upper}?window=S33_FNCSMajor1_Final_Day1_{region_upper}&sm=S33_FNCSMajor1_Final_CumulativeLeaderboardDef",    # C6S1
    "C6S2": "https://fortnitetracker.com/events/epicgames_S34_FNCSMajor2_Final_{region_upper}?window=S34_FNCSMajor2_Final_Day1_{region_upper}&sm=S34_FNCSMajor2_Final_CumulativeLeaderboardDef",    # C6S2
    "C6S3": "https://fortnitetracker.com/events/epicgames_S36_FNCSMajor3_Final_EU",    # C6S3
}

FN_TRACKER_SESSION_PATHS = {
    "C1S10": (1, "/epicgames_S10_FNCS_Finals_{region_upper}"),      # 1-Day Event
    "C2S1": (1, "/epicgames_S11_FNCS_Finals_{region_upper}"),       # 1-Day Event
    "C2S2": (1, "/epicgames_s12_fncs_finals_pc_{region_lower}?window=S12_FNCS_Finals_{region_upper}_PC_Event5"),       # 1-Day Event
    "C2S3": (1, "/epicgames_S13_FNCS_{region_upper}_Finals_PC"),       # 1-Day Event
    "C2S4": (2, "/epicgames_S14_FNCS_Finals_EU_PC_Grandfinals?window=S14_FNCS_Finals_EU_PC_Grandfinals_Event{session}"), 
    "C2S5": (2, "/epicgames_S15_FNCS_GrandFinals_EU?window=S15_FNCS_GrandFinals_EU_Round{session}"), 
    "C2S6": (2, "/epicgames_S16_FNCS_Finals_EU?window=S16_FNCS_Finals_EU_Round{session}"),
    "All-Star": (1, "/epicgames_S17_FNCS_SoloFinals_{region_upper}"),      # 1-Day Event
    "C2S7": (2, "/epicgames_S17_FNCS_Finals_{region_upper}?window=S17_FNCS_Finals_{region_upper}_Round{session}"),
    "C2S8": (2, "/epicgames_S18_FNCS_Finals_{region_upper}?window=S18_FNCS_Finals_{region_upper}_Round{session}"),
    "Grand Royale": (2, "/epicgames_S18_GrandRoyale_Finals_{region_upper}?window=S18_GrandRoyale_Finals_{region_upper}_Round{session}"),
    "C3S1": (2, "/epicgames_S19_FNCS_Finals_{region_upper}?window=S19_FNCS_Finals_{region_upper}_Round{session}"),
    "C3S2": (2, "/epicgames_S20_FNCS_Finals_{region_upper}?window=S20_FNCS_Finals_{region_upper}_Round{session}"),
    "C3S3": (2, "/epicgames_S21_FNCS_Finals_{region_upper}?window=S21_FNCS_Finals_{region_upper}_Round{session}"),
    "2022 Invitational": (2, "/epicgames_S22_Invitational?window=S22_Invitational_Day{session}"),
    "C4S1": (2, "/epicgames_S23_FNCS_Major1_GrandFinals_{region_upper}?window=S23_FNCS_Major1_GrandFinals_{region_upper}_Day{session}"),
    "C4S2": (2, "/epicgames_S24_FNCS_Major2_GrandFinals_{region_upper}?window=S24_FNCS_Major2_GrandFinals_{region_upper}_Day{session}"),
    "C4S3": (2, "/epicgames_S25_FNCS_Major3_GrandFinals_{region_upper}?window=S25_FNCS_Major3_GrandFinals_{region_upper}_Day{session}"),
    "2023 Globals": (1, "/epicgames_FNCSGC_2023"),       # 1-Day Event
    "C5S1": (2, "/epicgames_S28_FNCS_Major1_GrandFinals_{region_upper}?window=S28_FNCS_Major1_GrandFinalDay{session}_{region_upper}"),
    "C5S2": (2, "/epicgames_S29_FNCS_Major2_GrandFinals_{region_upper}?window=S29_FNCS_Major2_GrandFinalDay{session}_{region_upper}"),
    "C5S3": (2, "/epicgames_S30_FNCS_Major3_GrandFinals_{region_upper}?window=S30_FNCS_Major3_GrandFinalDay{session}_{region_upper}"),
    "2024 Globals": (2, "/epicgames_BambiRaptor?window=BambiRaptor_Day{session}"),
    "C6S1": (2, "/epicgames_S33_FNCSMajor1_Final_{region_upper}?window=S33_FNCSMajor1_Final_Day1_{region_upper}"),
    "C6S2": (2, "/epicgames_S34_FNCSMajor2_Final_{region_upper}?window=S34_FNCSMajor2_Final_Day1_{region_upper}"),
    "C6S3": (2, "/epicgames_S36_FNCSMajor3_Final_{region_upper}?window=S36_FNCSMajor3_Final_Day2_{region_upper}"),
}


def get_fn_tracker_cumulative_url(event_db: str, region_db: str):
    """
    Returns the FN Tracker url for the given event and region.
    """
    url = FN_TRACKER_CUMULATIVE_URLS[event_db].format(
        region_upper=region_db.upper(),
        region_lower=region_db.lower()
    )
    return url


def get_fn_tracker_session_urls(event_db: str, region_db: str) -> list[str]: 
    """
    Returns session urls for FN Tracker based on event and region.
    """
    session_count, path = FN_TRACKER_SESSION_PATHS[event_db]
    session_urls = []
    for i in range(session_count):
        url = "https://fortnitetracker.com/events" + path.format(
            region_upper=region_db.upper(),
            region_lower=region_db.lower(),
            session=i+1
        )
        session_urls.append(url)
    return session_urls


LP_GLOBALS_URL_TO_DB = {
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2022/Invitational": "2022 Invitational",      # 2022 Invitational
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2023": "2023 Globals",        # 2023 Globals
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2024": "2024 Globals",        # 2024 Globals
}

LP_EVENT_URL_TO_DB = {
    # C1 Grands
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Season_X/Grand_Finals/": "C1S10",

    # C2 Grands
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_1/Grand_Finals/": "C2S1",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Invitational/Grand_Finals/Europe": "2020 Invitational",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_2/Grand_Finals/": "C2S2",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_3/Grand_Finals/": "C2S3",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_4/Grand_Finals/": "C2S4",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_5/Grand_Finals/": "C2S5",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_6/Grand_Finals/": "C2S6",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/All-Star_Showdown/Solo/Grand_Finals/Europe": "All-Star",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_7/Grand_Finals/": "C2S7",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_2/Season_8/Grand_Finals/": "C2S8",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2021/Grand_Royale/": "Grand Royale",

    # C3 Grands
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_3/Season_1/Grand_Finals/": "C3S1",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_3/Season_2/Grand_Finals/": "C3S2",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/Chapter_3/Season_3/Grand_Finals/": "C3S3",

    # C4 Grands
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2023/Major_1/": "C4S1",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2023/Major_2/": "C4S2",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2023/Major_3/": "C4S3",

    # C5 Grands
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2024/Major_1/": "C5S1",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2024/Major_2/": "C5S2",
    "https://liquipedia.net/fortnite/Fortnite_Champion_Series/2024/Major_3/": "C5S3",
}

LP_CUMULATIVE_URLS = {
    "C1S10": "/Season_X/Grand_Finals/{region_lp}",
    "C2S1": "/Chapter_2/Season_1/Grand_Finals/{region_lp}",
    "C2S2": "/Chapter_2/Season_2/Grand_Finals/{region_lp}",
    "2020 Invitational": "/Invitational/Grand_Finals/{region_lp}",
    "C2S3": "/Chapter_2/Season_3/Grand_Finals/{region_lp}",
    "C2S4": "/Chapter_2/Season_4/Grand_Finals/{region_lp}",
    "C2S5": "/Chapter_2/Season_5/Grand_Finals/{region_lp}",
    "C2S6": "/Chapter_2/Season_6/Grand_Finals/{region_lp}",
    "All-Star": "/All-Star_Showdown/Solo/Grand_Finals/{region_lp}",
    "C2S7": "/Chapter_2/Season_7/Grand_Finals/{region_lp}",
    "C2S8": "/Chapter_2/Season_8/Grand_Finals/{region_lp}",
    "Grand Royale": "/2021/Grand_Royale/{region_lp}",
    "C3S1": "/Chapter_3/Season_1/Grand_Finals/{region_lp}",
    "C3S2": "/Chapter_3/Season_2/Grand_Finals/{region_lp}",
    "C3S3": "/Chapter_3/Season_3/Grand_Finals/{region_lp}",
    "2022 Invitational": "/2022/Invitational",
    "C4S1": "/2023/Major_1/{region_lp}",
    "C4S2": "/2023/Major_2/{region_lp}",
    "C4S3": "/2023/Major_3/{region_lp}",
    "2023 Globals": "/2023",
    "C5S1": "/2024/Major_1/{region_lp}",
    "C5S2": "/2024/Major_2/{region_lp}",
    "C5S3": "/2024/Major_3/{region_lp}",
    "2024 Globals": "/2024",
}

LP_REGION_TO_DB = {
    "North_America": "NAC",
    "North_America_East": "NAE",
    "North_America_West": "NAW",
    "Europe": "EU",
    "Brazil": "BR",
    "Asia": "ASIA",
    "Oceania": "OCE",
    "Middle_East": "ME",
    "Global": "Global",
}

DB_REGION_TO_LP = {value: key for key, value in LP_REGION_TO_DB.items()}


def lp_url_to_db(url: str) -> tuple[str, str]:
    """
    Converts a Liquipedia url to the DB event and region.
    """
    name_db = None
    region_db = None
    if url in LP_GLOBALS_URL_TO_DB:
        name_db = LP_GLOBALS_URL_TO_DB[url]
        region_db = "Global"
    else:
        event_lp, region_lp = url.rsplit("/", 1)
        event_lp += "/"
        region_db = LP_REGION_TO_DB[region_lp]
        name_db = LP_EVENT_URL_TO_DB[event_lp]

    return name_db, region_db


def get_lp_cumulative_url(event_db: str, region_db: str) -> str:
    """
    Returns the url to the Liquipedia event tournament page, given the event and region DB strings
    """
    region_lp = DB_REGION_TO_LP[region_db]
    if event_db == "All-Star" and region_db in ["NAE", "NAW"]:
        region_lp = region_db
    event_lp_path = LP_CUMULATIVE_URLS[event_db].format(region_lp=region_lp, region_lp_abrv=region_db)
    print("https://liquipedia.net/fortnite/Fortnite_Champion_Series" + event_lp_path)

    return "https://liquipedia.net/fortnite/Fortnite_Champion_Series" + event_lp_path


#####################################
#####################################


def duration_str_to_seconds(duration_str) -> int:
    match = re.match(r'(?:(\d+)m)?\s*(?:(\d+)s)?', duration_str.strip())
    if not match:
        raise ValueError("Invalid duration format")
    minutes = int(match.group(1)) if match.group(1) else 0
    seconds = int(match.group(2)) if match.group(2) else 0
    duration_seconds = minutes * 60 + seconds

    return duration_seconds


def to_bs4(selenium_element):
    soup = BeautifulSoup(selenium_element.get_attribute("outerHTML"), "html.parser")
    return soup


def print_dict_list(li: list[dict]) -> None:
    for item in li:
        for key, value in item.items():
            print(f"{key}: {value}")
        print()


if __name__ == "__main__":
    event = "C4S2"
    region = "BR"
    event_link = get_lp_cumulative_url(event, region)
    print(event_link)
