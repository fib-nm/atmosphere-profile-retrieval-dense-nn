import argparse
import requests
import re
import csv
import io
import shutil

from pathlib import Path
from bs4 import BeautifulSoup
import humanize as h
from datetime import datetime
from zipfile import ZipFile
from tqdm import tqdm

PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
ZIP_DIR = DATA_DIR / "ZIPs"

STATION_LIST = DATA_DIR / "station_list.csv"


BASE_URL = "https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/access/data-por/"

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


PRESS_SLICE = slice(9, 15)
HEIGHT_SLICE = slice(16, 21)
TEMP_SLICE = slice(22, 27)
HUMIDITY_SLICE = slice(28, 33)

YEAR_SLICE = slice(13, 17)
MONTH_SLICE = slice(18, 20)
DAY_SLICE = slice(21, 23)
HOUR_SLICE = slice(24, 26)


MIN_LINES = 2


def parse_station_list(html):
    soup = BeautifulSoup(html, 'html.parser')
    body = soup.table.tbody
    rows = body.find_all('tr')

    id_size = []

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

        id_size.append((st_id, size, size_h))
    
    st_list_sorted = sorted(id_size, key=lambda x: x[1], reverse=True)
    return st_list_sorted

def download_station_list(overwrite_existing, parse):
    filepath = DATA_DIR / "station_list.csv" if parse else DATA_DIR / "station_list.html"

    if filepath.exists():
        if overwrite_existing:
            print(f"Station list already exists, overwriting.")
        else:
            print(f"Station list already exists, aborting.")
            return

    r = requests.get(BASE_URL, headers=HEADERS)
    r.raise_for_status()

    if parse:
        st_list_sorted = parse_station_list(html)

        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["station_id", "data_size_bytes", "data_size"])
            for st_id, size, h_size in st_list_sorted:
                writer.writerow([st_id, size, h_size])
    else:
        with open(filepath, 'wb') as f:
            for chunk in r.iter_content(chunk_size=128):
                f.write(chunk)




def parse_station_data_stream(stream, station_id):
    print(f"Started parsing {station_id}-data.txt.zip")
    station_dir = STATIONS_DIR / station_id

    with ZipFile(stream, 'r') as myzip:
        filename = f"{station_id}-data.txt"

        with myzip.open(filename, 'r') as myfile:
            p_parsed = STATIONS_DIR / f"{station_id}-parsed.txt"

            cur_date = None
            cur_rows = []

            for line_b in tqdm(myfile):
                line = line_b.decode('utf-8')
                if line[0] == "#":
                    if len(cur_rows) >= MIN_LINES:
                        filepath = station_dir / f"{cur_date}.csv"
                        with open(filepath, 'w', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow(["pressure", "height", "temperature", "humidity"])
                            for row in cur_rows:
                                writer.writerow(row)
                    cur_rows.clear()
            
                    year = line[YEAR_SLICE].strip()
                    month = line[MONTH_SLICE].strip()
                    day = line[DAY_SLICE].strip()
                    hour = line[HOUR_SLICE].strip()

                    cur_date = f"{year}-{month}-{day}-{hour}"
                else:
                    pressure = line[PRESS_SLICE].strip()
                    height = line[HEIGHT_SLICE].strip()
                    temperature = line[TEMP_SLICE].strip()
                    humidity = line[HUMIDITY_SLICE].strip()

                    row = [pressure, height, temperature, humidity]

                    no_nans = True
                    for i in row:
                        if i=="-9999" or i=="-8888":
                            no_nans = False
                    
                    if no_nans:
                        cur_rows.append(row)

            if len(cur_rows) >= MIN_LINES:
                filepath = station_dir / f"{cur_date}.csv"
                with open(filepath, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(["pressure", "height", "temperature", "humidity"])
                    for row in cur_rows:
                        writer.writerow(row)
    print(f"Finished parsing {station_id}-data.txt.zip")


def download_and_parse_station_data(station_id, overwrite_existing):
    STATIONS_DIR.mkdir(parents=True, exist_ok=True)
    station_dir = STATIONS_DIR / station_id

    if station_dir.exists():
        if overwrite_existing:
            print(f"Station {station_id} directory already exists, overwriting.")
            shutil.rmtree(station_dir)
        else:
            print(f"Station {station_id} directory already exists, aborting.")
            return
    
    station_dir.mkdir(parents=True, exist_ok=False)

    url = f"{BASE_URL}{station_id}-data.txt.zip"

    timestamp1 = datetime.now().strftime("%Y-%m-%d, %H:%M:%S")
    print(f"Sent request ({timestamp1})")
    with requests.get(url, headers=HEADERS) as r:
        timestamp2 = datetime.now().strftime("%Y-%m-%d, %H:%M:%S")
        print(f"Recieved response ({timestamp2})")

        r.raise_for_status()

        stream = io.BytesIO(r.content)
        parse_station_data_stream(stream, station_id)




def download_station_data(station_id, overwrite_existing):
    STATIONS_DIR.mkdir(parents=True, exist_ok=True)
    station_file = STATIONS_DIR / f"{station_id}-data.txt.zip"

    if station_file.exists():
        if overwrite_existing:
            print(f"Station {station_id} ZIP already exists, overwriting.")
        else:
            print(f"Station {station_id} ZIP already exists, aborting.")
            return

    url = f"{BASE_URL}{station_id}-data.txt.zip"

    timestamp1 = datetime.now().strftime("%Y-%m-%d, %H:%M:%S")
    print(f"Sent request for station {station_id} ({timestamp1})")
    with requests.get(url, headers=HEADERS) as r:
        timestamp2 = datetime.now().strftime("%Y-%m-%d, %H:%M:%S")
        print(f"Recieved response for station {station_id} ({timestamp2})")

        r.raise_for_status()
        with open(station_file, 'wb') as f:
            for chunk in r.iter_content(chunk_size=128):
                f.write(chunk)

        



def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-l", "--list", action="store_true", help="download station list as CSV file")
    group.add_argument("-s", "--station-id", help="download data for a specific station")
    parser.add_argument("-o", "--overwrite-existing", action="store_true", help="overwrite existing data (default behaviour is to abort scrapping)")
    parser.add_argument("-p", "--parse", action="store_true", help="if used, scraper parses downloaded data in memory and writes parsed data to disk")


    args = parser.parse_args()

    if args.list:
        download_station_list(args.overwrite_existing, args.parse)
    elif args.station_id:
        if args.parse:
            download_and_parse_station_data(args.station_id, args.overwrite_existing)
        else:
            download_station_data(args.station_id, args.overwrite_existing)


if __name__ == "__main__":
    main()