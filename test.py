from collections import defaultdict
from bs4 import BeautifulSoup
import requests
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import time

teammate_map = {
        "A1": set(["A2, A3"]),
        "A2": set(["A1, A3"]),
        "A3": set(["A1, A2"]),
        "B1": set(["B2, B3"]),
        "B2": set(["B1, B3"]),
        "B3": set(["B1, B2"]),
        "C1": set(["C2, C3"]),
        "C2": set(["C1, C3"]),
        "C3": set(["C1, C2"]) }


individual_stats = {player: {"eliminations": 0,
                             "deaths": 0,
                             "knocks": 0,
                             "knocked": 0,
                             "finishes": 0,
                             "revived": 0,
                             "rebooted": 0}
                    for player in teammate_map}

url = "https://liquipedia.net/fortnite/Gabix"

def fetch1(i):
    res = requests.get(url)
    print(f"Finished {i}")
    return res

start = time.time()
with ThreadPoolExecutor(max_workers=10) as executor:
    results = list(executor.map(fetch1, range(100)))
end = time.time()
print(end-start)

def fetch2(i):
    res = requests.get("https://liquipedia.net/fortnite/Gabix")
    print(f"Finished {i}")
    return res

start = time.time()
with Pool(10) as pool:
    results = pool.map(fetch2, range(100))
end = time.time()
print(end-start)
