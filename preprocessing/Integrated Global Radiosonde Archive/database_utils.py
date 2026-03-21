from pathlib import Path
from datetime import datetime
import shutil
from tqdm import tqdm
import numpy as np


PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
STATION_LIST_PATH = DATA_DIR / "station_list.csv"

ABS_ZERO = -273.15


def backup_station_list():
    t = datetime.now()
    backup_name = f"station_list_{t.isoformat()}.csv"

    shutil.copyfile(STATION_LIST_PATH, DATA_DIR / backup_name)

def backup_database():
    t = datetime.now()
    backup_name = f"data_{t.isoformat()}"

    shutil.copytree(DATA_DIR, PREPROCESSING_DIR / backup_name)

def backup_stations():
    t = datetime.now()
    backup_name = f"stations_{t.isoformat()}"

    shutil.copytree(STATIONS_DIR, DATA_DIR / backup_name)

def float_64_to_32():
    for fpath in tqdm(list(STATIONS_DIR.rglob("*.npy"))):
        arr = np.load(fpath)
        np.save(fpath, arr.astype(np.float32))

def zero_celc_to_k():
    for fpath in tqdm(list(STATIONS_DIR.rglob("*.npy"))):
        arr = np.load(fpath)

        i = 0
        while np.abs(arr[i, 2]) < 1e-4:
            arr[i, 2] = ABS_ZERO
            i += 1

        np.save(fpath, arr)

def remove_heights():
    for fpath in tqdm(list(STATIONS_DIR.rglob("*.npy"))):
        arr = np.load(fpath)

        # arr_new = 

        np.save(fpath, arr)

if __name__ == "__main__":
    # backup_stations()
    pass