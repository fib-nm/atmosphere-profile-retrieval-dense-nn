import requests
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

from bs4 import BeautifulSoup

from pathlib import Path
from datetime import datetime
import re
import json
from tqdm import tqdm
import time
from contextlib import nullcontext
import gzip


PREPROCESSING_DIR = Path(__file__).resolve().parent
STATIONS_DIR = PREPROCESSING_DIR / "data" / "stations"
STATION_LIST_PATH = PREPROCESSING_DIR / "data" / "station_list.json"
FAILED_PATH = STATIONS_DIR / "failed.txt"

BASE_URL = "http://weather.uwyo.edu/wsgi/sounding" # Иногда https версия отпадает и приходится использовать http


def load_available_years(station_id: str):
    file_path = STATIONS_DIR / station_id / "available_years.txt"

    available_years_list = None

    if file_path.exists():
        with open(file_path) as f:
            available_years_list = list(map(int, f.read().split(",")))
    
    return available_years_list


def get_inventory(station_id: str, year: int, session=None):
    inv_dir = STATIONS_DIR / station_id / "inventories"
    inv_dir.mkdir(parents=True, exist_ok=True)

    file_path = inv_dir / f"{year}.txt.gz"

    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/147.0"
    }

    payload = {
        "datetime": f"{year}-01-01 00:00:00",
        "id": station_id,
        "type": "INVENTORY",
        "src": "UNKNOWN"
    }

    try:
        if session is not None:
            r = session.get(BASE_URL, params=payload, headers=headers)
        else:
            r = requests.get(BASE_URL, params=payload, headers=headers)
    except requests.exceptions.ConnectionError:
        file_path.touch()
        with open(FAILED_PATH, 'a') as f:
            f.write(f"{station_id},{year}\n")
        return
    
    try:
        r.raise_for_status()
    except requests.exceptions.HTTPError:
        file_path.touch()
        with open(FAILED_PATH, 'a') as f:
            f.write(f"{station_id},{year}\n")
        return
    
    soup = BeautifulSoup(r.text, 'html.parser')
    maincolumn = soup.find("div", id="maincolumn")
    m_iter = re.finditer(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", str(maincolumn))
    datetimes = []
    for m in m_iter:
        datetimes.append(m.group())
    
    with gzip.open(file_path, 'wb') as f:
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
    with open(STATION_LIST_PATH, 'r') as st:
        js = json.load(st)

    with requests.Session() as s:
        pbar = tqdm(js['stations'])
        for station in pbar:
            station_id = station['stationid']
            get_inventories_all_years(station_id, s, pbar)


if __name__ == "__main__":
    # station_id = "01001"
    # get_inventories_all_years(station_id)

    get_all_inventories()
