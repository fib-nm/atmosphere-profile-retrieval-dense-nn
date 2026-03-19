import argparse
import requests
import time
import re
import json

from pathlib import Path
from kgcpy import lookupCZ
from bs4 import BeautifulSoup
import humanize as h

IGRA_DIR = Path(__file__).resolve().parent

DATA_DIR = IGRA_DIR / "data"

RAW_LIST_PATH = DATA_DIR / "raw_station_list.txt"
STATION_SIZES_LIST = DATA_DIR / "archive_page.html"
LIST_PATH = DATA_DIR / "station_list.json"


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
LIST_FIRST_YEAR_SLICE = slice(72, 76)
LIST_LAST_YEAR_SLICE = slice(77, 81)
LIST_SOUNDINGS_SLICE = slice(82, 88)


def download_raw_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    download_list = True
    download_archive = True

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

        with open(STATION_SIZES_LIST, 'wb') as f:
            for chunk in r.iter_content(chunk_size=128):
                f.write(chunk)


def parse_sizes():
    with open(STATION_SIZES_LIST) as f:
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
            size_h = h.naturalsize(size, binary=True, format='%.2f')

            id_size[st_id] = (str(size), size_h)
        
        return id_size


def parse_station_list():
    id_data = {}

    with open(RAW_LIST_PATH) as f:
        for line in f:
            st_id = line[LIST_ID_SLICE].strip()
            lat = line[LIST_LATITUDE_SLICE].strip()
            lon = line[LIST_LONGITUDE_SLICE].strip()
            fyear = line[LIST_FIRST_YEAR_SLICE].strip()
            lyear = line[LIST_LAST_YEAR_SLICE].strip()
            s_number = line[LIST_SOUNDINGS_SLICE].strip()

            years = int(lyear) - int(fyear) + 1
            if lat == "-98.8888":
                lat = "-"
            if lon == "-998.8888":
                lon = "-"
            
            if lon == '-' or lat == '-' or lon == '' or lat == '':
                kg_zone = '-'
            else:
                lat_f = max(float(lat), -89.999)
                kg_zone = lookupCZ(lat_f, float(lon))

            if len(st_id) > 0:
                id_data[st_id] = (s_number, lat, lon, lyear, str(years), kg_zone)
    
    return id_data


def parse_station_metadata():
    print("Started parsing station metadata")

    if not STATION_SIZES_LIST.exists():
        raise Exception("archive_page.html does not exist")
    
    if not RAW_LIST_PATH.exists():
        raise Exception("station_list.txt does not exist")
    
    id_size = parse_sizes()
    id_data = parse_station_list()

    all_ids = set()
    for st_id in id_size.keys():
        all_ids.add(st_id)
    for st_id in id_data.keys():
        all_ids.add(st_id)
    
    data_list = []

    for st_id in all_ids:
        size_t = id_size.get(st_id)
        data_t = id_data.get(st_id)

        row = ["-"]*9
        row[0] = st_id

        if data_t:
            s_number, lat, long, lyear, years, kg_zone = data_t
            row[1] = s_number
            row[4] = lat
            row[5] = long
            row[6] = lyear
            row[7] = years
            row[8] = kg_zone

        if size_t:
            size_b, size_h = size_t
            row[2] = size_b
            row[3] = size_h
        
        data_list.append(row)
    

    data_sorted = sorted(data_list, key=lambda x: int(x[2]) if x[2]!="-" else 0, reverse=True)

    with open(LIST_PATH, 'w') as f:
        json_list = []
        for i in range(len(data_sorted)):
            row = data_sorted[i]
            row_dict = {
                "number": i+1,
                "station ID": row[0],
                "sounding number": h.intcomma(row[1]),
                "size (bytes)": h.intcomma(row[2]),
                "size": row[3],
                "latitude": row[4],
                "longitude": row[5],
                "last year": row[6],
                "years": row[7],
                "kg_zone": row[8]
            }

            json_list.append(row_dict)
        
        json.dump(json_list, f, indent=4)

    print("Finished parsing station metadata")


def delete_raw():
    print("Started deleting raw files")

    if STATION_SIZES_LIST.exists():
        STATION_SIZES_LIST.unlink()

    if RAW_LIST_PATH.exists():
        RAW_LIST_PATH.unlink()
    
    print("Finished deleting raw files")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--fetch", action="store_true", help="fetch station metadata files")
    parser.add_argument("-p", "--parse", action="store_true", help="parse station metadata into station list")
    parser.add_argument("-d", "--delete-raw", action="store_true", help="delete raw files after doing everything else")

    args = parser.parse_args()

    if args.fetch:
        download_raw_data()
    
    if args.parse:
        parse_station_metadata()
    
    if args.delete_raw:
        delete_raw()

if __name__ == "__main__":
    main()