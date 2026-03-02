import requests
from pathlib import Path
import json
import shutil
from datetime import datetime

STATIONS_URL = "https://weather.uwyo.edu/wsgi/sounding_json"

PREPROCESSING_DIR = Path(__file__).resolve().parent
DATA_DIR = PREPROCESSING_DIR / "data"
STATION_LIST_PATH = PREPROCESSING_DIR / "data" / "station_list.json"


def get_station_list():
    r = requests.get(STATIONS_URL)
    data = r.json()

    seen_ids = set()
    unique_stations = []

    for station in data['stations']:
        sid = station.get("stationid")
        if sid not in seen_ids:
            seen_ids.add(sid)
            unique_stations.append(station)

    output_data = {
        "datetime": data.get("datetime"),
        "stations": unique_stations
    }

    t = datetime.now()
    file_path = DATA_DIR / f"station_list_{t.isoformat()}.json"

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(output_data, indent=1))
    
    shutil.copyfile(file_path, STATION_LIST_PATH)
    

if __name__ == "__main__":
    get_station_list()
