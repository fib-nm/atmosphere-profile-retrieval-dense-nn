import json
import shutil
from pathlib import Path
import numpy as np
from tqdm import tqdm

IGRA_DIR = Path(__file__).resolve().parent
DATA_DIR = IGRA_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
MM_PROFILE_DIR = DATA_DIR / "mm_profiles"

STATION_DICT_PATH = DATA_DIR / "station_dict.json"
CZ_DICT_PATH = DATA_DIR / "cz_dict.json"
MM_DICT_PATH = DATA_DIR / "mm_dict.json"


STATION_DICT = None
MIN_SOUNDINGS = 24 * 15 # по 15 измерений на один средний профиль


def load_station_dict():
    global STATION_DICT
    if STATION_DICT is None:
        with open(STATION_DICT_PATH, 'r') as f:
            STATION_DICT = json.load(f)


def generate_cz_dict():
    load_station_dict()
        
    cz_station = {}
    for fpath in STATIONS_DIR.iterdir():
        station_id = fpath.stem
        station_metadata = STATION_DICT[station_id]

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
    with open(CZ_DICT_PATH, 'r') as f:
        cz_dict = json.load(f)
    
    mm_dict = {}
    for cz, stlist in cz_dict.items():
        soundings = stlist[0]["soundings"]
        if soundings < MIN_SOUNDINGS:
            continue

        mm_dict[cz] = {"station ID": stlist[0]["station ID"], "soundings": stlist[0]["soundings"]}

    with open(MM_DICT_PATH, 'w') as f:
        json.dump(mm_dict, f, indent=4)



def calculate_mm_profiles():
    if MM_PROFILE_DIR.exists():
        shutil.rmtree(MM_PROFILE_DIR)

    load_station_dict()

    with open(MM_DICT_PATH, 'r') as f:
        mm_dict = json.load(f)

    for kg_zone, vals in tqdm(mm_dict.items()):
        dirpath = MM_PROFILE_DIR / kg_zone
        dirpath.mkdir(parents=True, exist_ok=True)

        profiles = [{"day": [], "night": []} for _ in range(12)]

        stid = vals["station ID"]
        lon = float(STATION_DICT[stid]["longitude"])

        stdir = STATIONS_DIR / stid

        for fpath in stdir.iterdir():
            year, month, day, hour = fpath.stem.split('-')

            month_ind = int(month) - 1
            local_hour = int(hour) + lon/15

            daytime = "day" if 6 <= local_hour < 18 else "night"
            profiles[month_ind][daytime].append(np.load(fpath))
        
        # Нужно замаскировать абсолютные нули
        for month_ind in range(12):
            month = f"0{month_ind+1}" if month_ind < 9 else str(month_ind+1)

            day_array = np.asarray(profiles[month_ind]["day"])
            if len(day_array) > 0:
                day_mean = np.mean(day_array, axis=0)
                day_path = MM_PROFILE_DIR / kg_zone / f"{month}-day.npy"
                np.save(day_path, day_mean)

            night_array = np.asarray(profiles[month_ind]["night"])
            if len(night_array) > 0:
                night_mean = np.mean(night_array, axis=0)
                night_path = MM_PROFILE_DIR / kg_zone / f"{month}-night.npy"
                np.save(night_path, night_mean)

        
        
    

    # Сохранить среднемесячные профили в файлы вида "data/monthly_mean_profiles/<climate_zone>_<day/night>.npy"
    # Строить в юпитере вместе с графиками среднемесячные профили
    

def sounding_mm_correlation():
    pass
    # Вычисляет корреляцию между профилями температуры и влажности и всеми среднемесячными профилями
    # Эту функцию нужно написать в юпитере и визуализировать с помощью numpy
    

def main():
    calculate_mm_profiles()

if __name__ == "__main__":
    main()