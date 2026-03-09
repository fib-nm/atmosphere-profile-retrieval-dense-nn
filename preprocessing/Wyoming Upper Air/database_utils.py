import humanize as h
from pathlib import Path
from tqdm import tqdm
from datetime import datetime
from compression import zstd
from collections import Counter
import shutil
import json

PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"

SOUNDING_LOG_PATH = DATA_DIR / "sounding_log.jsonl"


def backup_station_list():
    t = datetime.now()
    backup_name = f"station_list_{t.isoformat()}.json"

    shutil.copyfile(STATION_LIST_PATH, DATA_DIR / backup_name)

def backup_database():
    t = datetime.now()
    backup_name = f"data_{t.isoformat()}"

    shutil.copytree(DATA_DIR, PREPROCESSING_DIR / backup_name)


if __name__ == "__main__":
    unzip_all()
