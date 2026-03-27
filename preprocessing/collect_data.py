import shutil
import json

import humanize as h
from tqdm import tqdm
from pathlib import Path

import numpy as np

PREPROCESSING_DIR = Path(__file__).resolve().parent
THESIS_DIR = PREPROCESSING_DIR.parent

IGRA_DIR = PREPROCESSING_DIR / "Integrated Global Radiosonde Archive"
DATA_DIR = IGRA_DIR / "data"
STATIONS_INTERP_DIR = DATA_DIR / "stations_interp_200"
BT_DATASET_DIR = PREPROCESSING_DIR / "BT_dataset_200"
INPUTS_DIR = THESIS_DIR / "inputs"
MINIMAL_DIR = INPUTS_DIR / "minimal_200"
FULL_DIR = INPUTS_DIR / "full"

STATION_DICT_PATH = DATA_DIR / "station_dict.json"

SEED = 42

# Used in both ===============================================================================================
def get_BTs(BT_path):
    return np.load(BT_path)

def get_ah(BT_path):
    stid = BT_path.parent.name
    ppath = STATIONS_INTERP_DIR / stid / BT_path.name

    sample = np.load(ppath)
    ah_grid = sample[:, 2]

    return ah_grid

def shuffle(seed, *arrays):
    rng = np.random.default_rng(seed)
    indices = rng.permutation(len(arrays[0]))

    res = [arr[indices] for arr in arrays]
    return res

def train_val_test_split(X, Y, val_prop, test_prop):
    N = len(X)
    ind1 = int(np.floor((1 - val_prop - test_prop) * N))
    ind2 = int(np.floor((1 - test_prop) * N))

    X_train = X[:ind1, :]
    Y_train = Y[:ind1, :]

    X_val = X[ind1:ind2, :]
    Y_val = Y[ind1:ind2, :]

    X_test = X[ind2:, :]
    Y_test = Y[ind2:, :]

    return X_train, Y_train, X_val, Y_val, X_test, Y_test


class Normalizer:
    def fit(self, X):
        self.mean = np.mean(X, axis=0)
        self.var = np.var(X, axis=0)

    def normalize(self, X):
        X_res = (X - self.mean)/np.sqrt(self.var)
        return X_res
    
    def fit_normalize(self, X):
        self.fit(X)
        X_res = self.normalize(X)
        return X_res

def normalize_X(X_train, X_val, X_test):
    norm = Normalizer()
    X_train = norm.fit_normalize(X_train)
    X_val = norm.normalize(X_val)
    X_test = norm.normalize(X_test)

    return X_train, X_val, X_test
# Minimal ====================================================================================================
def load_minimal_data():
    BT_list = [] # float
    ah_list = [] # float

    with open(STATION_DICT_PATH, 'r') as f:
        station_dict = json.load(f)
    
    for BT_path in tqdm(list(BT_DATASET_DIR.rglob("*.npy"))):
        BT_list.append(get_BTs(BT_path))
        ah_list.append(get_ah(BT_path))

    BT_array = np.vstack(BT_list).astype(np.float32)
    ah_array = np.vstack(ah_list).astype(np.float32)

    arrays = [BT_array, ah_array]

    # Validity check
    dims = [arr.ndim for arr in arrays]
    for dim in dims:
        assert dim == 2
    
    lens = [len(arr) for arr in arrays]
    assert len(set(lens)) == 1

    # Prints
    print(f"BT_array:\nshape: {BT_array.shape}, size: {h.naturalsize(BT_array.nbytes, binary=True, format='%.2f')}, dtype: {BT_array.dtype}\n\n")
    print(f"ah_array:\nshape: {ah_array.shape}, size: {h.naturalsize(ah_array.nbytes, binary=True, format='%.2f')}, dtype: {ah_array.dtype}\n\n")

    return BT_array, ah_array

def save_minimal(X_train, Y_train, X_val, Y_val, X_test, Y_test):
    MINIMAL_DIR.mkdir(parents=True, exist_ok=True)

    np.save(MINIMAL_DIR / "X_train.npy", X_train)
    np.save(MINIMAL_DIR / "Y_train.npy", Y_train)
    np.save(MINIMAL_DIR / "X_val.npy", X_val)
    np.save(MINIMAL_DIR / "Y_val.npy", Y_val)
    np.save(MINIMAL_DIR / "X_test.npy", X_test)
    np.save(MINIMAL_DIR / "Y_test.npy", Y_test)


def generate_minimal_dataset():
    BT_array, ah_array = load_minimal_data()
    BT_array, ah_array = shuffle(SEED, BT_array, ah_array)

    X = BT_array
    Y = ah_array

    X_train, Y_train, X_val, Y_val, X_test, Y_test = train_val_test_split(X, Y, 0.15, 0.15)

    X_train, X_val, X_test = normalize_X(X_train, X_val, X_test)

    save_minimal(X_train, Y_train, X_val, Y_val, X_test, Y_test)


# Full =======================================================================================================
def get_cz(BT_path, station_dict):
    stid = BT_path.parent.name
    
    cz = station_dict[stid]["kg_zone"]
    if cz == "-":
        return np.nan

    return cz

def get_month(BT_path):
    month_str = BT_path.stem.split('-')[1]
    month_int = int(month_str) - 1

    return month_int

def get_day(BT_path):
    day_str = BT_path.stem.split('-')[2]
    day_int = int(day_str) - 1

    return day_int

def get_local_hour(BT_path, station_dict):
    stid = BT_path.parent.name
    hour_str = BT_path.stem.split('-')[3]

    lon = station_dict[stid]["longitude"]
    if lon == "-":
        return np.nan

    local_hour = int(hour_str) + float(lon)/15
    return local_hour

def get_min_height(BT_path):
    stid = BT_path.parent.name
    date_s = "-".join(BT_path.name.split('-')[:-1])
    mpath = STATIONS_INTERP_DIR / stid / f"{date_s}-min_height.npy"

    min_height = np.load(mpath)

    return min_height



def load_full_data(): # Добавить приповерхностные давление, температуру и влажность
    BT_list = [] # float
    ah_list = [] # float
    cz_list = [] # str
    month_list = [] # int
    day_list = [] # int
    local_hour_list = [] # float
    min_height_list = [] # float

    with open(STATION_DICT_PATH, 'r') as f:
        station_dict = json.load(f)
    
    for BT_path in tqdm(list(BT_DATASET_DIR.rglob("*-BTs.npy"))[:10000]):
        BT_list.append(get_BTs(BT_path))
        ah_list.append(get_ah(BT_path))
        cz_list.append(get_cz(BT_path, station_dict))
        month_list.append(get_month(BT_path))
        day_list.append(get_day(BT_path))
        local_hour_list.append(get_local_hour(BT_path, station_dict))
        min_height_list.append(get_min_height(BT_path))

    BT_array = np.vstack(BT_list).astype(np.float32)
    ah_array = np.vstack(ah_list).astype(np.float32)
    cz_array = np.vstack(cz_list)
    month_array = np.vstack(month_list).astype(np.uint8)
    day_array = np.vstack(day_list).astype(np.uint8)
    local_hour_array = np.vstack(local_hour_list).astype(np.float32)
    min_height_array = np.vstack(min_height_list).astype(np.float32)

    print(f"BT_array:\nshape: {BT_array.shape}, size: {h.naturalsize(BT_array.nbytes, binary=True, format='%.2f')}, dtype: {BT_array.dtype}\n\n")
    print(f"ah_array:\nshape: {ah_array.shape}, size: {h.naturalsize(ah_array.nbytes, binary=True, format='%.2f')}, dtype: {ah_array.dtype}\n\n")
    print(f"cz_array:\nshape: {cz_array.shape}, size: {h.naturalsize(cz_array.nbytes, binary=True, format='%.2f')}, dtype: {cz_array.dtype}\n\n")
    print(f"month_array:\nshape: {month_array.shape}, size: {h.naturalsize(month_array.nbytes, binary=True, format='%.2f')}, dtype: {month_array.dtype}\n\n")
    print(f"day_array:\nshape: {day_array.shape}, size: {h.naturalsize(day_array.nbytes, binary=True, format='%.2f')}, dtype: {day_array.dtype}\n\n")
    print(f"local_hour_array:\nshape: {local_hour_array.shape}, size: {h.naturalsize(local_hour_array.nbytes, binary=True, format='%.2f')}, dtype: {local_hour_array.dtype}\n\n")
    print(f"min_height_array:\nshape: {min_height_array.shape}, size: {h.naturalsize(min_height_array.nbytes, binary=True, format='%.2f')}, dtype: {min_height_array.dtype}\n\n")

    return BT_array, ah_array, cz_array, month_array, day_array, local_hour_array, min_height_array


def generate_full_X(BT_array, cz_array, month_array, day_array, local_hour_array, min_height_array):
    pass



def generate_full_dataset():
    pass



def main():
    generate_minimal_dataset()

if __name__ == "__main__":
    main()
