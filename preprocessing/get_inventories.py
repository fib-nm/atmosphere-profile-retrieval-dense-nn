import requests

from bs4 import BeautifulSoup

import re
import json
import time
import gzip

from tqdm import tqdm
from pathlib import Path
from datetime import datetime
from contextlib import nullcontext

import concurrent.futures



PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"

FAILED_PATH = DATA_DIR / "failed.txt"
STATIONS_DIR = DATA_DIR / "stations"
STATION_LIST_PATH = DATA_DIR / "station_list.json"

BASE_URL = "http://weather.uwyo.edu/wsgi/sounding" # Иногда https версия отпадает и приходится использовать http


def load_available_years(station_id: str):
    file_path = STATIONS_DIR / station_id / "available_years.txt"

    available_years_list = None

    if file_path.exists():
        with open(file_path) as f:
            available_years_list = list(map(int, f.read().split(",")))
    
    return available_years_list

def load_all_avyears():
    with open(STATION_LIST_PATH, 'r') as st:
        station_list_json = json.load(st)
    
    station_year = []
    for station_json in station_list_json['stations']:
        station_id = station_json['stationid']
    
        file_path = STATIONS_DIR / station_id / "available_years.txt"

        with open(file_path) as f:
            available_years_list = list(map(int, f.read().split(",")))
            for av_year in available_years_list:
                station_year.append((station_id, av_year))
    
    return station_year



def generate_station_to_src():
    st_to_src = {}
    with open(STATION_LIST_PATH, 'r') as st:
        station_list_json = json.load(st)
    
    for station_json in station_list_json['stations']:
        station_id = station_json['stationid']
        station_src = station_json['src']
        st_to_src[station_id] = station_src
    
    return st_to_src



def get_inventory(station_id: str, year: int, session=None, st_to_src=None):
    inv_dir = STATIONS_DIR / station_id / "inventories"
    inv_dir.mkdir(parents=True, exist_ok=True)

    file_path = inv_dir / f"{year}.txt.gz"

    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/147.0"
    }

    src = "UNKNOWN" if st_to_src is None else st_to_src[station_id]

    payload = {
        "datetime": f"{year}-01-01 00:00:00",
        "id": station_id,
        "type": "INVENTORY",
        "src": src
    }

    timeout = 30 # seconds

    try:
        if session is not None:
            r = session.get(BASE_URL, params=payload, headers=headers, timeout=timeout)
        else:
            r = requests.get(BASE_URL, params=payload, headers=headers, timeout=timeout)
    except requests.exceptions.ConnectionError:
        file_path.touch()
        with open(FAILED_PATH, 'a') as f:
            f.write(f"{station_id},{year},connection error\n")
        return
    except requests.exceptions.ReadTimeout:
        file_path.touch()
        with open(FAILED_PATH, 'a') as f:
            f.write(f"{station_id},{year},timeout\n")
        return
    
    try:
        r.raise_for_status()
    except requests.exceptions.HTTPError:
        file_path.touch()
        with open(FAILED_PATH, 'a') as f:
            f.write(f"{station_id},{year},HTTP error\n")
        return
    
    soup = BeautifulSoup(r.text, 'html.parser')
    maincolumn = soup.find("div", id="maincolumn")
    m_iter = re.finditer(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", str(maincolumn))
    datetimes = []
    for m in m_iter:
        datetimes.append(m.group())
    
    with gzip.open(file_path, 'w') as f:
        cur_str = "\n".join(datetimes)
        f.write(cur_str.encode())


def get_inventories_all_years(station_id: str, session=None, pbar=None):
    if session is None:
        context = requests.Session()
    else:
        context = nullcontext(session)

    with context as s:
        inv_dir = STATIONS_DIR / station_id / "inventories"
        inv_dir.mkdir(parents=True, exist_ok=True)

        available_years = load_available_years(station_id)

        if available_years is None:
            raise "Available years file does not exist"

        for year in available_years:
            if pbar is not None:
                pbar.set_postfix(id=station_id, year=year)

            file_path = inv_dir / f"{year}.txt.gz"

            if file_path.exists():
                continue
        
            get_inventory(station_id, year, s)
            time.sleep(0.5)


def get_all_inventories():
    station_year = load_all_avyears()

    st_to_src = generate_station_to_src()

    with requests.Session() as s:
        pbar = tqdm(station_year)
        for station_id, year in pbar:
            pbar.set_postfix(id=station_id, year=year)

            inv_dir = STATIONS_DIR / station_id / "inventories"
            inv_dir.mkdir(parents=True, exist_ok=True)

            file_path = inv_dir / f"{year}.txt.gz"

            if file_path.exists():
                continue

            get_inventory(station_id, year, s, st_to_src)
            time.sleep(0.5)


if __name__ == "__main__":
    # station_id = "01001"
    # get_inventories_all_years(station_id)

    get_all_inventories()
