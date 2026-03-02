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

def get_database_size():
    total_bytes =  sum(
        p.stat().st_size
        for p in STATIONS_DIR.rglob("*")
        if p.is_file()
    )

    return h.naturalsize(total_bytes, binary=True, format='%.2f')

def sounding_log_stats():
    c = Counter()
    with open(SOUNDING_LOG_PATH, 'r') as f:
        for line in f:
            j = json.loads(line)
            c.update([j['response_status']])
    return c


def get_stats():
    size = get_database_size()
    c = sounding_log_stats()
    print(f"Database size: {size}.")
    print(f"Request status breakdown: {c}.")

if __name__ == "__main__":
    get_stats()