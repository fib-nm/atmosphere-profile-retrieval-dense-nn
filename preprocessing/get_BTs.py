import argparse
from pathlib import Path
import numpy as np

from atmrad_gpu.atmosphere import Atmosphere

PREPROCESSING_DIR = Path(__file__).resolve().parent

IGRA_DIR = PREPROCESSING_DIR / "Integrated Global Radiosonde Archive"
DATA_DIR = IGRA_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
ZIP_DIR = DATA_DIR / "ZIPs"


def calculate_BTs(station_id, yyyy_mm_dd_hh):
    filepath = STATIONS_DIR / station_id / f"{yyyy_mm_dd_hh}.csv"
    with open(filepath) as f:
        f.readline()
        lines_list = f.readlines()
        sample = np.empty((len(lines_list), 4), dtype=np.int64)

        for i in range(len(lines_list)):
            line = lines_list[i].strip()
            sounding = list(map(int, line.split(',')))

            for j in range(4):
                sample[i, j] = sounding[j]

    pressure_array = sample[:, 0]
    height_array = sample[:, 1]
    temperature_array = sample[:, 2] / 10
    humidity_array = sample[:, 3] / 10

    atmosphere = Atmosphere(temperature_array, pressure_array, RelativeHumidity=humidity_array, altitudes=height_array)
    atmosphere.angle = 0.
    print("s1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("station_id", help="Station id")
    parser.add_argument("timestamp", help="Sounding datetime in yyyy-mm-dd-hh format")

    args = parser.parse_args()

    calculate_BTs(args.station_id, args.timestamp)
    
    