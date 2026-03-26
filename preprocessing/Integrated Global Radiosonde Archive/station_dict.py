import argparse
import requests
import time
import re
import json
import shutil

from pathlib import Path
from kgcpy import lookupCZ
from bs4 import BeautifulSoup
import humanize as h

IGRA_DIR = Path(__file__).resolve().parent

DATA_DIR = IGRA_DIR / "data"
TEMP_DIR = IGRA_DIR / "temp"

RAW_LIST_PATH = TEMP_DIR / "raw_station_list.txt"
DATASET_PAGE_PATH = TEMP_DIR / "dataset_page.html"
STATION_DICT_PATH = DATA_DIR / "station_dict.json"


DATA_URL = "https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/access/data-por/"
LIST_URL = "https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/doc/igra2-station-list.txt"


HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
    "Host": "www.ncei.noaa.gov",
    "Priority": "u=0, i",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-GPC": "1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:148.0) Gecko/20100101 Firefox/148.0"
}

"""
I. FORMAT OF "igrav2.2-station-list.txt"
------------------------------
Variable   Columns   Type
------------------------------
ID            1-11   Character
LATITUDE     13-20   Real
LONGITUDE    22-30   Real
ELEVATION    32-37   Real
STATE        39-40   Character
NAME         42-71   Character
FSTYEAR      73-76   Integer
LSTYEAR      78-81   Integer
NOBS         83-88   Integer
------------------------------
"""

# Station list slices
LIST_ID_SLICE = slice(0, 11)
LIST_LATITUDE_SLICE = slice(12, 20)
LIST_LONGITUDE_SLICE = slice(21, 30)
ELEVATION_SLICE = slice(31, 37)
LIST_SOUNDINGS_SLICE = slice(82, 88)


def download_raw_data():
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    # Скачиваем список станций
    print("Started downloading raw station list")
    with requests.get(LIST_URL, headers=HEADERS) as r:
        r.raise_for_status()

        print("Finished downloading raw station list")

        with open(RAW_LIST_PATH, 'wb') as f:
            for chunk in r.iter_content(chunk_size=128):
                f.write(chunk)
    
    # Скачиваем страницу архива данных
    time.sleep(3)

    print("Started downloading raw station sizes")
    with requests.get(DATA_URL, headers=HEADERS) as r:
        r.raise_for_status()

        print("Finished downloading raw station sizes")

        with open(DATASET_PAGE_PATH, 'wb') as f:
            for chunk in r.iter_content(chunk_size=128):
                f.write(chunk)



def parse_dataset_page():
    with open(DATASET_PAGE_PATH) as f:
        soup = BeautifulSoup(f, 'html.parser')
        body = soup.table.tbody
        rows = body.find_all('tr')

        id_size = {}

        for row in rows:
            tds = row.find_all('td')

            if len(tds) != 4:
                continue

            m_id = re.search(r"(.*)-", tds[0].string)

            if m_id is None:
                continue

            st_id = m_id.group(1)
            size = int(tds[2].string)

            id_size[st_id] = size
        
        return id_size

def parse_station_list():
    id_data = {}

    with open(RAW_LIST_PATH) as f:
        for line in f:

            stid = line[LIST_ID_SLICE].strip()
            lat = line[LIST_LATITUDE_SLICE].strip()
            lon = line[LIST_LONGITUDE_SLICE].strip()
            elevation = line[ELEVATION_SLICE].strip()
            s_number = line[LIST_SOUNDINGS_SLICE].strip()

            if len(stid) == 0:
                continue

            if elevation == "-999.9":
                continue

            lat_f = None if lat=="-98.8888" else max(float(lat), -89.999)
            lon_f = None if lon=="-998.8888" else min(float(lon), 179.999)
            elevation_f = None if elevation=="-998.8" else float(elevation)

            kg_zone = None if lat_f is None or lon_f is None else lookupCZ(lat_f, lon_f)

            s_number_int = int(s_number)

            if len(stid) > 0:
                id_data[stid] = (s_number_int, lat_f, lon_f, kg_zone, elevation_f)
    
    return id_data

def parse_station_metadata():
    if not DATASET_PAGE_PATH.exists():
        raise Exception("archive_page.html does not exist")
    
    if not RAW_LIST_PATH.exists():
        raise Exception("station_list.txt does not exist")
    
    id_size = parse_dataset_page()
    id_data = parse_station_list()

    data_list = []
    for stid, stdata in id_data.items():
        if id_size.get(stid) is None:
            continue

        data_list.append((stid, id_size[stid], *stdata))

    data_sorted = sorted(data_list, key=lambda x: x[1], reverse=True)


    data_dict = {data_sorted[i][0]: {
        "entry number": i+1,
        "size": h.naturalsize(data_sorted[i][1], binary=True, format='%.2f'),
        "size (bytes)": data_sorted[i][1],
        "soundings": data_sorted[i][2],
        "soundings (readable)": h.intcomma(data_sorted[i][2]),
        "latitude": data_sorted[i][3],
        "longitude": data_sorted[i][4],
        "climate zone": data_sorted[i][5],
        "elevation": data_sorted[i][6]
    } for i in range(len(data_sorted))}


    with open(STATION_DICT_PATH, 'w') as f:
        json.dump(data_dict, f, indent=4)



def delete_temp():
    if TEMP_DIR.exists():
        shutil.rmtree(TEMP_DIR)


def main():
    download_raw_data()
    parse_station_metadata()
    delete_raw()

if __name__ == "__main__":
    main()