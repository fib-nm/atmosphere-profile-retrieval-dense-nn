import shutil
import json

import humanize as h
from tqdm import tqdm
from pathlib import Path

import numpy as np
from sklearn.preprocessing import OneHotEncoder

PREPROCESSING_DIR = Path(__file__).resolve().parent
THESIS_DIR = PREPROCESSING_DIR.parent

IGRA_DIR = PREPROCESSING_DIR / "Integrated Global Radiosonde Archive"
DATA_DIR = IGRA_DIR / "data"
STATIONS_RAW_DIR = DATA_DIR / "stations_raw"
INPUTS_DIR = THESIS_DIR / "inputs"
MM_PROFILE_DIR = DATA_DIR / "mm_profiles"
STATIONS_INTERP_DIR = DATA_DIR / "stations_interp"
BT_DATASET_DIR = PREPROCESSING_DIR / "BT_dataset"
MINIMAL_DIR = INPUTS_DIR / "minimal"
FULL_DIR = INPUTS_DIR / "full"

STATION_DICT_PATH = DATA_DIR / "station_dict.json"
INTERP_CONF_PATH = IGRA_DIR / "interp_conf.json"

SEED = 42


# Used in multiple ===========================================================================================
def get_BTs(BT_path):
    return np.load(BT_path)

def get_ah(BT_path):
    stid = BT_path.parent.name
    ppath = STATIONS_INTERP_DIR / stid / BT_path.name

    sample = np.load(ppath)
    ah_grid = sample[:, 2]

    return ah_grid

def get_mean_profile(BT_path, station_dict):
    stid = BT_path.parent.name
    cz = station_dict[stid]["climate zone"]

    year, month, day, utc_hour = BT_path.stem.split('-')

    lon = station_dict[stid]["longitude"]
    local_hour = int(utc_hour) + lon/15 if lon is not None else None
    daytime = "day" if 6 <= local_hour < 18 else "night"

    mean_profile_path = MM_PROFILE_DIR / cz / month / f"{daytime}.npy"

    if not mean_profile_path.exists():
        return None
    
    mean_profile = np.load(mean_profile_path)
    mean_ah_profile = mean_profile[:, 2]

    # Индекс первого не NaN'а
    idx = np.argmax(~np.isnan(mean_ah_profile))

    # Заполнение первых NaN'ов
    mean_ah_profile[:idx] = mean_ah_profile[idx]

    return mean_ah_profile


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

def save_to_dir(direc, X_train, Y_train, X_val, Y_val, X_test, Y_test):
    direc.mkdir(parents=True, exist_ok=True)

    np.save(direc / "X_train.npy", X_train)
    np.save(direc / "Y_train.npy", Y_train)
    np.save(direc / "X_val.npy", X_val)
    np.save(direc / "Y_val.npy", Y_val)
    np.save(direc / "X_test.npy", X_test)
    np.save(direc / "Y_test.npy", Y_test)


def generate_minimal_dataset():
    BT_array, ah_array = load_minimal_data()
    BT_array, ah_array = shuffle(SEED, BT_array, ah_array)

    X = BT_array
    Y = ah_array

    X_train, Y_train, X_val, Y_val, X_test, Y_test = train_val_test_split(X, Y, 0.15, 0.15)

    X_train, X_val, X_test = normalize_X(X_train, X_val, X_test)

    save_to_dir(MINIMAL_DIR, X_train, Y_train, X_val, Y_val, X_test, Y_test)


# Full =======================================================================================================
def get_cz(BT_path, station_dict):
    stid = BT_path.parent.name
    
    cz = station_dict[stid]["climate zone"]
    return cz


def get_datetime(BT_path, station_dict):
    year, month, day, utc_hour = BT_path.stem.split('-')
    month_int = int(month) - 1
    day_int = int(day) - 1

    stid = BT_path.parent.name
    lon = station_dict[stid]["longitude"]

    if lon is None:
        return None

    local_hour = int(utc_hour) + lon/15

    datetime_array = np.asarray([month_int, day_int, local_hour], dtype=np.float32)

    return datetime_array


def get_ground_measurements(BT_path):
    stid = BT_path.parent.name
    raw_path = STATIONS_RAW_DIR / stid / BT_path.name

    raw_array = np.load(raw_path)

    with open(INTERP_CONF_PATH) as f: # Предполагается, что при запуске этого файла "interp_conf.json" остался таким же, каким был во время интерполяции
        interp_conf = json.load(f)
    
    source = interp_conf["abs_humidity_source"]

    h0 = raw_array[0, 0]
    p0 = raw_array[0, 1]
    t0 = raw_array[0, 2]

    if source == "relative_humidity":
        raise NotImplementedError
    elif source == "dewpoint_depression":
        dd0 = raw_array[0, 4]
        td0 = t0 - dd0
        e0 = 6.112 * np.exp(17.67 * td0 / (td0 + 243.5))
        ah0 = 216.7 * e0 / (t0 + 273.15)
    else:
        raise Exception("Unknown abs_humidity_source in interp_conf.json")
    
    ground_array = np.asarray([h0, p0, t0, ah0], dtype=np.float32)

    if np.isnan(ground_array).any():
        return None

    return ground_array



def load_full_data(): # Добавить приповерхностные давление, температуру и влажность
    BT_list = [] # float
    ah_list = [] # float
    cz_list = [] # str
    datetime_list = [] # float
    ground_measurements_list = [] # float
    mean_profile_list = [] #float

    with open(STATION_DICT_PATH, 'r') as f:
        station_dict = json.load(f)
    
    for BT_path in tqdm(list(BT_DATASET_DIR.rglob("*.npy"))):
        BT = get_BTs(BT_path)
        ah = get_ah(BT_path)
        
        cz = get_cz(BT_path, station_dict)
        if cz is None or cz == "Ocean":
            continue

        datetime = get_datetime(BT_path, station_dict)
        if datetime is None:
            continue

        ground = get_ground_measurements(BT_path)
        if ground is None:
            continue

        mean_profile = get_mean_profile(BT_path, station_dict)
        if mean_profile is None:
            continue

        # All checks passed
        BT_list.append(BT)
        ah_list.append(ah)
        cz_list.append(cz)
        datetime_list.append(datetime)
        ground_measurements_list.append(ground)
        mean_profile_list.append(mean_profile)


    BT_array = np.stack(BT_list)
    ah_array = np.stack(ah_list)
    cz_array = np.stack(cz_list)
    datetime_array = np.stack(datetime_list)
    ground_measurements_array = np.stack(ground_measurements_list)
    mean_profile_array = np.stack(mean_profile_list)


    print(f"BT_array:\nshape: {BT_array.shape}, size: {h.naturalsize(BT_array.nbytes, binary=True, format='%.2f')}, dtype: {BT_array.dtype}\n\n")
    print(f"ah_array:\nshape: {ah_array.shape}, size: {h.naturalsize(ah_array.nbytes, binary=True, format='%.2f')}, dtype: {ah_array.dtype}\n\n")
    print(f"cz_array:\nshape: {cz_array.shape}, size: {h.naturalsize(cz_array.nbytes, binary=True, format='%.2f')}, dtype: {cz_array.dtype}\n\n")
    print(f"datetime_array:\nshape: {datetime_array.shape}, size: {h.naturalsize(datetime_array.nbytes, binary=True, format='%.2f')}, dtype: {datetime_array.dtype}\n\n")
    print(f"ground_measurements_array:\nshape: {ground_measurements_array.shape}, size: {h.naturalsize(ground_measurements_array.nbytes, binary=True, format='%.2f')}, dtype: {ground_measurements_array.dtype}\n\n")
    print(f"mean_profile_array:\nshape: {mean_profile_array.shape}, size: {h.naturalsize(mean_profile_array.nbytes, binary=True, format='%.2f')}, dtype: {mean_profile_array.dtype}\n\n")

    return BT_array, ah_array, cz_array, datetime_array, ground_measurements_array, mean_profile_array


def encode_cz(cz_array):
    enc = OneHotEncoder(sparse_output=False, drop="first", dtype=np.float32)
    one_hot = enc.fit_transform(cz_array.reshape(-1, 1))

    print(f"One hot:\nshape: {one_hot.shape}, size: {h.naturalsize(one_hot.nbytes, binary=True, format='%.2f')}, dtype: {one_hot.dtype}\n\n")

    return one_hot


def generate_full_X(BT_array, datetime_array, ground_measurements_array, mean_profile_array, one_hot):
    X = np.concatenate((BT_array, datetime_array, ground_measurements_array, mean_profile_array, one_hot), axis=1)

    print(f"X:\nshape: {X.shape}, size: {h.naturalsize(X.nbytes, binary=True, format='%.2f')}, dtype: {X.dtype}\n\n")

    return X



def generate_full_dataset():
    print("Loading data")
    BT_array, ah_array, cz_array, datetime_array, ground_measurements_array, mean_profile_array = load_full_data()

    print("Encoding climate zone")
    one_hot = encode_cz(cz_array)

    X = generate_full_X(BT_array, datetime_array, ground_measurements_array, mean_profile_array, one_hot)
    Y = ah_array

    print("Shuffling data")
    X, Y = shuffle(SEED, X, Y)

    X_train, Y_train, X_val, Y_val, X_test, Y_test = train_val_test_split(X, Y, 0.15, 0.15)

    print("Normalizing data")
    X_train, X_val, X_test = normalize_X(X_train, X_val, X_test)

    print("Saving data")
    save_to_dir(FULL_DIR, X_train, Y_train, X_val, Y_val, X_test, Y_test)


# Main =======================================================================================================
def main():
    # load_minimal_data()
    generate_full_dataset()

if __name__ == "__main__":
    main()
