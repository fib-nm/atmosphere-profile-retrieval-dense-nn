from pathlib import Path
from datetime import datetime
import shutil
from tqdm import tqdm
import numpy as np


IGRA_DIR = Path(__file__).resolve().parent

DATA_DIR = IGRA_DIR  / "data"
STATIONS_DIR = DATA_DIR / "stations"
STATION_LIST_PATH = DATA_DIR / "station_list.csv"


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

def to_float32():
    for fpath in tqdm(list(STATIONS_DIR.rglob("*.npy"))):
        arr = np.load(fpath)
        np.save(fpath, arr.astype(np.float32))





if __name__ == "__main__":
    # backup_stations()
    pass