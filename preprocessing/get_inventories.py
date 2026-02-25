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
import threading


PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"

LOG_PATH = DATA_DIR / "inv_log.txt"
STATIONS_DIR = DATA_DIR / "stations"
STATION_LIST_PATH = DATA_DIR / "station_list.json"

BASE_URL = "http://weather.uwyo.edu/wsgi/sounding" # Иногда https версия отпадает и приходится использовать http


SLEEP_LOCK = threading.Lock()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/147.0"
}

THREAD_LOCAL = threading.local()


def load_all_av_years():
    station_year = []

    for av_years in STATIONS_DIR.rglob("available_years.txt"):
        station_id = av_years.parent.name
    
        with open(av_years) as f:
            available_years_list = list(map(int, f.read().split(",")))
            for av_year in available_years_list:
                filepath = STATIONS_DIR / station_id / "inventories" / f"{av_year}.txt.gz"
                if not filepath.exists():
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


def get_session():
    s = getattr(THREAD_LOCAL, "session", None)
    if s is None:
        s = requests.Session()
        THREAD_LOCAL.session = s
    return s


def get_inventory(station_id: str, year: int, timeout: float, sleep_time: float, st_to_src=None):
    inv_dir = STATIONS_DIR / station_id / "inventories"

    src = "UNKNOWN" if st_to_src is None else st_to_src[station_id]

    payload = {
        "datetime": f"{year}-01-01 00:00:00",
        "id": station_id,
        "type": "INVENTORY",
        "src": src
    }

    s = get_session()

    try:
        with SLEEP_LOCK:
            time.sleep(sleep_time)
        r = s.get(BASE_URL, params=payload, headers=HEADERS, timeout=timeout)

    except requests.exceptions.ConnectionError:
        return "connection error", station_id, year, None

    except requests.exceptions.ReadTimeout:
        return "timeout", station_id, year, None
    
    try:
        r.raise_for_status()
    except requests.exceptions.HTTPError:
        return "http error", station_id, year, None
    
    soup = BeautifulSoup(r.text, 'html.parser')
    maincolumn = soup.find("div", id="maincolumn")
    m_iter = re.finditer(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", str(maincolumn))
    datetimes = []
    for m in m_iter:
        datetimes.append(m.group())

    return "ok", station_id, year, datetimes


def get_all_inventories(threads: int, timeout: float, sleep_time: float):
    station_year = load_all_av_years()

    st_to_src = generate_station_to_src()

    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        futures = [executor.submit(get_inventory, st, year, timeout, sleep_time, st_to_src) for st, year in station_year]

        pbar = tqdm(concurrent.futures.as_completed(futures), total=len(station_year))

        for fut in pbar:
            status, station_id, year, datetimes = fut.result()
            pbar.set_postfix(id=station_id, year=year, status=status)

            inv_dir = STATIONS_DIR / station_id / "inventories"
            inv_dir.mkdir(parents=True, exist_ok=True)
            file_path = inv_dir / f"{year}.txt.gz"

            with open(LOG_PATH, 'a') as f:
                t = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                f.write(f"time={t} station_id={station_id} inv_year={year} result={status}\n")

            if status == "ok":
                with gzip.open(file_path, 'wt', encoding="utf-8") as f:
                    cur_str = "\n".join(datetimes)
                    f.write(cur_str)
            else:
                file_path.touch()




if __name__ == "__main__":
    # station_id = "01001"
    # get_inventories_all_years(station_id)

    get_all_inventories(20, 40, 0.5)
