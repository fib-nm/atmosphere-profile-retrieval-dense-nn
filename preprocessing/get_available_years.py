import requests
from bs4 import BeautifulSoup

from pathlib import Path
from datetime import datetime
import re
import json
from tqdm import tqdm
import time


PREPROCESSING_DIR = Path(__file__).resolve().parent
STATIONS_DIR = PREPROCESSING_DIR / "data" / "stations"
STATION_LIST_PATH = PREPROCESSING_DIR / "data" / "station_list.json"

BASE_URL = "http://weather.uwyo.edu/wsgi/sounding" # Иногда https версия отпадает и приходится использовать http


def get_available_years(station_id: str, session=None):
    station_dir = STATIONS_DIR / station_id
    station_dir.mkdir(parents=True, exist_ok=True)

    cur_date = datetime.now()
    cur_year = cur_date.year
    years = [str(cur_year)]

    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/147.0"
    }

    payload = {
        "datetime": f"{cur_year}-01-01 00:00:00",
        "id": station_id,
        "type": "INVENTORY",
        "src": "UNKNOWN"
    }
    if session is not None:
        r = session.get(BASE_URL, params=payload, headers=headers)
    else:
        r = requests.get(BASE_URL, params=payload, headers=headers)
    
    r.raise_for_status()

    soup = BeautifulSoup(r.text, 'html.parser')
    leftmenu = soup.find("div", id="leftmenu")
    for a in leftmenu.find_all("a"):
        text = a.get_text()
        if re.fullmatch(r"\d{4}", text) is not None:
            years.append(text)
    
    file_path = station_dir / "available_years.txt"
    with open(file_path, 'w') as f:
        f.write(",".join(years))
    

def print_available_years(station_id: str):
    file_path = STATIONS_DIR / station_id / "available_years.txt"

    if file_path.exists():
        with open(file_path) as f:
            print(f"Available years for station {station_id}: {f.read()}")
    else:
        print(f"No available_years.txt for station {station_id}.")


def get_all_available_years():
    with open(STATION_LIST_PATH, 'r') as st:
        js = json.load(st)
    with requests.Session() as s:
        pbar = tqdm(js['stations'])
        for station in pbar:
            station_id = station['stationid']

            pbar.set_postfix(id=station_id)

            file_path = STATIONS_DIR / station_id / "available_years.txt"
            if file_path.exists():
                continue

            get_available_years(station_id, s)
            time.sleep(0.5)

if __name__ == "__main__":
    # station_id = "14240"
    # get_available_years(station_id)
    # print_available_years(station_id)
    get_all_available_years()
