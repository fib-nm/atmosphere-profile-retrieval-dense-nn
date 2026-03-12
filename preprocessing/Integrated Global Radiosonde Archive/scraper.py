import argparse
import requests
import time

from pathlib import Path
from datetime import datetime

IGRA_DIR = Path(__file__).resolve().parent

DATA_DIR = IGRA_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
ZIP_DIR = DATA_DIR / "ZIPs"

METADATA_PATH = DATA_DIR / "station_metadata"
RAW_LIST_PATH = METADATA_PATH / "raw_station_list.txt"
ARCHIVE_PATH = METADATA_PATH / "archive_page.html"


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


PRESS_SLICE = slice(9, 15)
HEIGHT_SLICE = slice(16, 21)
TEMP_SLICE = slice(22, 27)
HUMIDITY_SLICE = slice(28, 33)

YEAR_SLICE = slice(13, 17)
MONTH_SLICE = slice(18, 20)
DAY_SLICE = slice(21, 23)
HOUR_SLICE = slice(24, 26)


MIN_LINES = 2


def download_metadata_pages(overwrite_existing):
    METADATA_PATH.mkdir(parents=True, exist_ok=True)

    download_list = True
    download_archive = True

    # Скачиваем список станций
    if RAW_LIST_PATH.exists():
        if overwrite_existing:
            print(f"Station list HTML already exists, overwriting")
        else:
            print(f"Station list HTML already exists, skipping")
            download_list = False

    if download_list:
        with requests.get(LIST_URL, headers=HEADERS) as r:
            r.raise_for_status()

            with open(RAW_LIST_PATH, 'wb') as f:
                for chunk in r.iter_content(chunk_size=128):
                    f.write(chunk)
    
    # Скачиваем страницу архива данных
    if ARCHIVE_PATH.exists():
        if overwrite_existing:
            print(f"Archive page already exists, overwriting")
        else:
            print(f"Archive page already exists, skipping")
            download_archive = False

    if download_archive:
        time.sleep(3)

        with requests.get(DATA_URL, headers=HEADERS) as r:
            r.raise_for_status()

            with open(ARCHIVE_PATH, 'wb') as f:
                for chunk in r.iter_content(chunk_size=128):
                    f.write(chunk)


def download_station_zip(station_id, overwrite_existing):
    ZIP_DIR.mkdir(parents=True, exist_ok=True)
    station_file = ZIP_DIR / f"{station_id}-data.txt.zip"

    if station_file.exists():
        if overwrite_existing:
            print(f"Station {station_id} ZIP already exists, overwriting")
        else:
            print(f"Station {station_id} ZIP already exists, aborting")
            return

    url = f"{DATA_URL}{station_id}-data.txt.zip"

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
    group.add_argument("-m", "--metadata", action="store_true", help="download all station metadata pages")
    group.add_argument("-s", "--station-id", help="download data for a specific station")
    parser.add_argument("-o", "--overwrite-existing", action="store_true", help="overwrite existing data (default behaviour is to abort scrapping)")

    args = parser.parse_args()

    if args.metadata:
        download_metadata_pages(args.overwrite_existing)
    elif args.station_id:
        download_station_zip(args.station_id, args.overwrite_existing)


if __name__ == "__main__":
    main()