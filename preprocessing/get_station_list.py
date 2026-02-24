import requests
from pathlib import Path
import json

STATIONS_URL = "https://weather.uwyo.edu/wsgi/sounding_json"

PREPROCESSING_DIR = Path(__file__).resolve().parent
STATION_LIST_PATH = PREPROCESSING_DIR / "data" / "station_list.json"


def get_station_list():
    r = requests.get(STATIONS_URL)
    data = r.json()

    # with open(PREPROCESSING_DIR / "data" / "station_list_old.json", 'r') as f:
    #     data = json.load(f)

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

    with open(STATION_LIST_PATH, "w", encoding="utf-8") as f:
        f.write(json.dumps(output_data, indent=1))
    
    print(len(unique_stations))



if __name__ == "__main__":
    get_station_list()
