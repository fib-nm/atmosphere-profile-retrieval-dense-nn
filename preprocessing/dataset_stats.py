import humanize as h
from pathlib import Path

PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"


def get_dataset_size():
    total_bytes =  sum(
        p.stat().st_size
        for p in STATIONS_DIR.rglob("*")
        if p.is_file()
    )

    return h.naturalsize(total_bytes, binary=True, format='%.2f')


if __name__ == "__main__":
    print(get_dataset_size())