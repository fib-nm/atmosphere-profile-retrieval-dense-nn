import json
import shutil
import random
import argparse

from pathlib import Path
import numpy as np
from tqdm import tqdm

IGRA_DIR = Path(__file__).resolve().parent
DATA_DIR = IGRA_DIR / "data"
STATIONS_INTERP_DIR = DATA_DIR / "stations_interp"
MM_PROFILE_DIR = DATA_DIR / "mm_profiles"

STATION_DICT_PATH = DATA_DIR / "station_dict.json"
CZ_DICT_PATH = DATA_DIR / "cz_dict.json"
MM_DICT_PATH = DATA_DIR / "mm_dict.json"


MAX_MM_SOUNDINGS = 50 # нужно не больше 30 измерений для среднего профиля
MIN_MM_SOUNDINGS = 30 # нужно не меньше 10 измерений для среднего профиля


def generate_cz_dict():
    with open(STATION_DICT_PATH, 'r') as f:
        station_dict = json.load(f)
        
    cz_station = {}
    for fpath in STATIONS_INTERP_DIR.iterdir():
        if fpath.name == "h_grid.npy":
            continue

        station_id = fpath.stem
        station_metadata = station_dict[station_id]

        cz = station_metadata["kg_zone"]
        soundings = len(list(fpath.iterdir()))

        entry_dict = {"station ID": station_id, "soundings": soundings}
        if cz_station.get(cz) is None:
            cz_station[cz] = [entry_dict]
        else:
            cz_station[cz].append(entry_dict)
    

    cz_dict_sorted = {}
    for cz, stlist in cz_station.items():
        list_sorted = sorted(stlist, key=lambda x: x["soundings"], reverse=True)
        cz_dict_sorted[cz] = list_sorted
        

    with open(CZ_DICT_PATH, 'w') as f:
        json.dump(cz_dict_sorted, f, indent=4)



def generate_mm_dict(): # mm = monthly mean
    with open(STATION_DICT_PATH, 'r') as f:
        station_dict = json.load(f)
    
    if not CZ_DICT_PATH.exists():
        generate_cz_dict()
    with open(CZ_DICT_PATH, 'r') as f:
        cz_dict = json.load(f)
    

    cz_list = list(cz_dict.keys())

    # {cz1: {"01": {"day": [<station1>/<filename1>, <station2>/<filename2>, ...], "night": [...]}, "02": {...}, ...}, cz2: {...}, ...}
    mm_dict = {
        cz: {
            f"{month:02d}": {
                "day": [],
                "night": []
            }
            for month in range(1, 13)
        }
        for cz in cz_list
    }

    path_list = list(STATIONS_INTERP_DIR.rglob("*-profile.npy"))
    random.shuffle(path_list)

    for fpath in tqdm(path_list):

        stdir = fpath.parent
        stid = stdir.name

        kg_zone = station_dict[stid]["kg_zone"]

        lon = station_dict[stid]["longitude"]
        if lon == '-':
            continue

        year, month, day, hour = fpath.stem.split('-')[:-1]
        local_hour = int(hour) + float(lon)/15
        daytime = "day" if 6 <= local_hour < 18 else "night"

        if len(mm_dict[kg_zone][month][daytime]) < MAX_MM_SOUNDINGS:
            mm_dict[kg_zone][month][daytime].append(f"{stid}/{fpath.name}")


    for cz, month_dict in mm_dict.items():
        for month, daytime_dict in month_dict.items():
            for daytime, path_list in daytime_dict.items():
                if len(path_list) < MIN_MM_SOUNDINGS:
                    mm_dict[cz][month][daytime].clear()


    with open(MM_DICT_PATH, 'w') as f:
        json.dump(mm_dict, f, indent=4)



def calculate_mm_profiles():
    with open(MM_DICT_PATH, 'r') as f:
        mm_dict = json.load(f)
    
    for cz, month_dict in tqdm(list(mm_dict.items())):
        for month, daytime_dict in month_dict.items():
            for daytime, path_list in daytime_dict.items():
                if len(path_list) == 0:
                    continue

                if len(path_list) < MIN_MM_SOUNDINGS:
                    raise Exception(f"Too little paths in mm_dict[{cz}][{month}][{daytime}]")
                
                if MAX_MM_SOUNDINGS < len(path_list):
                    raise Exception(f"Too many paths in mm_dict[{cz}][{month}][{daytime}]")

                data_list = [np.load(STATIONS_INTERP_DIR / path) for path in path_list]
                data_array = np.asarray(data_list)


                numerator = np.nansum(data_array, axis=0)
                denomenator = np.sum(~np.isnan(data_array), axis=0)

                mean_profile = np.full_like(numerator, np.nan)
                valid = denomenator > 0
                mean_profile[valid] = numerator[valid] / denomenator[valid]


                prof_dir = MM_PROFILE_DIR / cz / month
                prof_dir.mkdir(parents=True, exist_ok=True)

                prof_path = prof_dir / f"{daytime}.npy"
                np.save(prof_path, mean_profile)



def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["generate_cz_dict", "generate_mm_dict", "calculate_mm_profiles"], help="what to do")

    args = parser.parse_args()

    if args.action == "generate_cz_dict":
        generate_cz_dict()
    elif args.action == "generate_mm_dict":
        generate_mm_dict()
    elif args.action == "calculate_mm_profiles":
        calculate_mm_profiles()

if __name__ == "__main__":
    main()