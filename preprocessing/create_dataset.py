import json
import concurrent.futures as cf

from pathlib import Path
import numpy as np
from tqdm import tqdm

from atmrad.cpu.atmosphere import Atmosphere

PREPROCESSING_DIR = Path(__file__).resolve().parent

IGRA_DIR = PREPROCESSING_DIR / "Integrated Global Radiosonde Archive"
DATA_DIR = IGRA_DIR / "data"
STATIONS_INTERP_DIR = DATA_DIR / "stations_interp"
MM_PROFILE_DIR = DATA_DIR / "mm_profiles"

H_GRID_PATH = STATIONS_INTERP_DIR / "h_grid.npy"
MM_DICT_PATH = DATA_DIR / "mm_dict.json"

FINAL_DATASET_DIR = PREPROCESSING_DIR / "final_dataset"


def create_dataset():
    FINAL_DATASET_DIR.mkdir(parents=True, exist_ok=True)

    with open(MM_DICT_PATH, 'r') as f:
        mm_dict = json.load(f)

    mm_paths = set()
    for _, month_dict in mm_dict.items():
        for _, daytime_dict in month_dict.items():
            for _, path_list in daytime_dict.items():
                mm_paths.update(path_list)

    h_grid = np.load(H_GRID_PATH) / 1000 # км

    f0 = np.round(np.arange(18., 40.1, 0.2), decimals=1)
    f1 = np.round(np.arange(50., 55.1, 0.2), decimals=1)
    f2 = np.round(np.arange(65., 70.1, 0.2), decimals=1)
    f3 = np.round(np.arange(183.3 - 5, 183.3 + 5.1, 0.2), decimals=1)
    frequencies = np.hstack((f0, f1, f2, f3))


    # Игнорировать пути, используемые для средних профилей
    for fpath in tqdm(list(STATIONS_INTERP_DIR.rglob("*-profile.npy"))):
        if f"{fpath.parent.name}/{fpath.name}" in mm_paths:
            continue

        date_s = "-".join(fpath.name.split('-')[:-1])
        X_path = FINAL_DATASET_DIR / f"{fpath.parent.name}-{date_s}-X.npy"
        Y_path = FINAL_DATASET_DIR / f"{fpath.parent.name}-{date_s}-Y.npy"
        if X_path.exists():
            continue


        sample = np.load(fpath)

        p_grid = sample[:, 0] / 100 #гПа
        t_grid = sample[:, 1] # C
        ah_grid = sample[:, 2] # г/м^3

        valid = ~np.isnan(p_grid)

        h_valid = h_grid[valid]
        p_valid = p_grid[valid]
        t_valid = t_grid[valid]
        ah_valid = ah_grid[valid]

        atmosphere = Atmosphere(t_valid, p_valid, AbsoluteHumidity=ah_valid, altitudes=h_valid)
        atmosphere.angle = 0.
        
        BTs = []
        for freq in frequencies:
            BT = atmosphere.downward.brightness_temperature(frequency=freq, background=True)
            BTs.append(BT)
        
        BT_array = np.asarray(BTs, dtype=np.float32)


        min_height_path = fpath.parent / f"{date_s}-min_height.npy"
        min_height = np.load(min_height_path)
        

        X = np.hstack((min_height, BT_array))
        Y = ah_grid

        np.save(X_path, X)
        np.save(Y_path, Y)


# Параллелизм ==========================================================
def process_path(ppath):
    h_grid = np.load(H_GRID_PATH) / 1000 # км

    f0 = np.round(np.arange(18., 40.1, 0.2), decimals=1)
    f1 = np.round(np.arange(50., 55.1, 0.2), decimals=1)
    f2 = np.round(np.arange(65., 70.1, 0.2), decimals=1)
    f3 = np.round(np.arange(183.3 - 5, 183.3 + 5.1, 0.2), decimals=1)
    frequencies = np.hstack((f0, f1, f2, f3))

    sample = np.load(ppath)

    p_grid = sample[:, 0] / 100 #гПа
    t_grid = sample[:, 1] # C
    ah_grid = sample[:, 2] # г/м^3

    valid = ~np.isnan(p_grid)

    h_valid = h_grid[valid]
    p_valid = p_grid[valid]
    t_valid = t_grid[valid]
    ah_valid = ah_grid[valid]

    if h_valid[0] == 0:
        h_valid = h_valid[1:]
        p_valid = p_valid[1:]
        t_valid = t_valid[1:]
        ah_valid = ah_valid[1:]

    atmosphere = Atmosphere(t_valid, p_valid, AbsoluteHumidity=ah_valid, altitudes=h_valid)
    atmosphere.angle = 0.
    
    BTs = []
    for freq in frequencies:
        BT = atmosphere.downward.brightness_temperature(frequency=freq, background=True)
        BTs.append(BT)
    
    BT_array = np.asarray(BTs, dtype=np.float32)


    date_s = "-".join(ppath.name.split('-')[:-1])
    min_height_path = ppath.parent / f"{date_s}-min_height.npy"
    min_height = np.load(min_height_path)
    

    X = np.hstack((min_height, BT_array))
    Y = ah_grid

    return X, Y, ppath


def create_dataset_parallel():
    FINAL_DATASET_DIR.mkdir(parents=True, exist_ok=True)
    
    with open(MM_DICT_PATH, 'r') as f:
        mm_dict = json.load(f)

    mm_paths = set()
    for _, month_dict in mm_dict.items():
        for _, daytime_dict in month_dict.items():
            for _, path_list in daytime_dict.items():
                mm_paths.update(path_list)

    needed_profile_list = []
    for ppath in tqdm(list(STATIONS_INTERP_DIR.rglob("*-profile.npy"))):
        if f"{ppath.parent.name}/{ppath.name}" in mm_paths:
            continue

        date_s = "-".join(ppath.name.split('-')[:-1])
        entry_dir = FINAL_DATASET_DIR / f"{ppath.parent.name}-{date_s}"
        if entry_dir.exists():
            continue

        needed_profile_list.append(ppath)
    
    with cf.ProcessPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(process_path, ppath) for ppath in tqdm(needed_profile_list)]
        for fut in tqdm(cf.as_completed(futures), total=len(futures)):
            X, Y, ppath = fut.result()

            date_s = "-".join(ppath.name.split('-')[:-1])
            entry_dir = FINAL_DATASET_DIR / f"{ppath.parent.name}-{date_s}"
            X_path = entry_dir / "X.npy"
            Y_path = entry_dir / "Y.npy"

            entry_dir.mkdir(parents=True, exist_ok=False)

            np.save(X_path, X)
            np.save(Y_path, Y)


def main():
    create_dataset_parallel()

if __name__ == "__main__":
    main()
