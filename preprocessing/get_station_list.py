import requests
from pathlib import Path

STATIONS_URL = "https://weather.uwyo.edu/wsgi/sounding_json"

PREPROCESSING_DIR = Path(__file__).resolve().parent
STATION_LIST_PATH = PREPROCESSING_DIR / "data" / "station_list.json"


def main():
    r = requests.get(STATIONS_URL)

    with open(STATION_LIST_PATH, 'wb') as fd:
        for chunk in r.iter_content(chunk_size=128):
            fd.write(chunk)

if __name__ == "__main__":
    main()
