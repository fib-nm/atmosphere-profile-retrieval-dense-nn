# Генерируте station_dict.json из station_list.json

import json
from pathlib import Path

IGRA_DIR = Path(__file__).resolve().parent
DATA_DIR = IGRA_DIR / "data"
LIST_PATH = DATA_DIR / "station_list.json"
STATION_DICT_PATH = DATA_DIR / "station_dict.json"

def main():
    station_dict = {}

    with open(LIST_PATH, 'r') as f:
        station_list = json.load(f)

        for entry in station_list:
            station_ID = entry["station ID"]
            entry.pop("station ID")
            entry_dict = entry
            station_dict[station_ID] = entry_dict
    
    with open(STATION_DICT_PATH, 'w') as f:
        json.dump(station_dict, f, indent=4)
            

if __name__ == "__main__":
    main()
