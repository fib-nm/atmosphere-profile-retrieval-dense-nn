import argparse
from pathlib import Path
import numpy as np
from tqdm import tqdm
import tensorflow as tf

from atmrad_gpu.atmosphere import Atmosphere

PREPROCESSING_DIR = Path(__file__).resolve().parent

IGRA_DIR = PREPROCESSING_DIR / "Integrated Global Radiosonde Archive"
DATA_DIR = IGRA_DIR / "data"
STATIONS_INTERP_DIR = DATA_DIR / "stations_interp"

H_GRID_PATH = STATIONS_INTERP_DIR / "h_grid.npy"


def calculate_BTs():
    h_grid = tf.convert_to_tensor(np.load(H_GRID_PATH) / 1000) # км

    f0 = np.round(np.arange(18., 40.1, 0.2), decimals=1)
    f1 = np.round(np.arange(50., 55.1, 0.2), decimals=1)
    f2 = np.round(np.arange(65., 70.1, 0.2), decimals=1)
    f3 = np.round(np.arange(183.3 - 5, 183.3 + 5.1, 0.2), decimals=1)
    frequencies = np.hstack((f0, f1, f2, f3))
    freq_tensor = tf.convert_to_tensor(frequencies)

    # for fpath in tqdm(list(STATIONS_INTERP_DIR.rglob("*.npy"))):
    # Игнорировать пути, используемые для средних профилей
    for fpath in STATIONS_INTERP_DIR.rglob("*.npy"):
        if fpath.name == "h_grid.npy":
            continue

        sample = np.load(fpath)

        tensor = tf.convert_to_tensor(sample)

        p_grid = tensor[:, 0] / 100 #гПа
        t_grid = tensor[:, 1] # C
        ah_grid = tensor[:, 2] # г/м^3

        valid = ~np.isnan(p_grid)

        h_valid = h_grid[valid]
        p_valid = p_grid[valid]
        t_valid = t_grid[valid]
        ah_valid = ah_grid[valid]

        atmosphere = Atmosphere(h_valid, p_valid, AbsoluteHumidity=ah_valid, altitudes=h_valid)
        atmosphere.angle = 0.
        
        BTs = []
        for freq in tqdm(freq_tensor):
            brt_tensor = atmosphere.downward.brightness_temperature(frequency=freq, background=True)
            BTs.append(brt_tensor)
        
        BT_array = np.asarray(BTs, dtype=np.float32)
        print(BT_array)
        break

if __name__ == "__main__":
    calculate_BTs()
    
    