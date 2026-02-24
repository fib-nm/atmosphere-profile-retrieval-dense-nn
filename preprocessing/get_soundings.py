import requests

from bs4 import BeautifulSoup

import re
import json
import time
import gzip

from tqdm import tqdm
from pathlib import Path
from datetime import datetime
from collections import Counter

import concurrent.futures


PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
STATION_LIST_PATH = DATA_DIR / "station_list.json"

BASE_URL = "http://weather.uwyo.edu/wsgi/sounding" # Иногда https версия отпадает и приходится использовать http


def generate_station_to_src():
    st_to_src = {}
    with open(STATION_LIST_PATH, 'r') as st:
        station_list_json = json.load(st)
    
    for station_json in station_list_json['stations']:
        station_id = station_json['stationid']
        station_src = station_json['src']
        st_to_src[station_id] = station_src
    
    return st_to_src


def load_all_inventories():
    station_timestamp = []

    for inv in tqdm(STATIONS_DIR.rglob(r"[0-9][0-9][0-9][0-9].txt.gz")):
        station_id = inv.parent.parent.name

        with gzip.open(inv, 'rt', encoding="utf-8") as f:
            for timestamp in f:
                timestamp = timestamp.strip()
                if not timestamp:
                    continue
                station_timestamp.append((station_id, timestamp))
    
    return station_timestamp



if __name__ == "__main__":
    # station_id = "94578"
    # print(len(load_station_inventories(station_id)))
    # print(len(load_all_inventories_oldv2()))
    st = load_all_inventories()
