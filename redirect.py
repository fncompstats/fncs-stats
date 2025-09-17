import sys
import requests

from liquipedia_scraper import lp_url_to_db
from util import get_fn_tracker_cumulative_url, get_fn_tracker_session_urls


def generate_cumulative_url(event: str, region: str):
    urls = get_fn_tracker_session_urls(event, region)
    for i, url in enumerate(urls):
        res = requests.get(url)
        if res is not None:
            print("valid url")
            print(f"Session {i+1}:")
            print(url)
        else:
            print()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 redirect.py <event> <region>")
        sys.exit(1)
    elif len(sys.argv) != 2:
        event = sys.argv[1]
        region = sys.argv[2]
        generate_cumulative_url(event, region)
    else:
        pass
