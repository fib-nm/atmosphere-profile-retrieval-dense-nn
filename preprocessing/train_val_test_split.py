import shutil

import humanize as h
from tqdm import tqdm
from pathlib import Path

import numpy as np

PREPROCESSING_DIR = Path(__file__).resolve().parent

IGRA_DIR = PREPROCESSING_DIR / "Integrated Global Radiosonde Archive"
DATA_DIR = IGRA_DIR / "data"
FINAL_DATASET_DIR = PREPROCESSING_DIR / "final_dataset"
TRAIN_TEST_VAL_DIR = PREPROCESSING_DIR / "train_test_val"

SEED = 42

def load_data():
    X_list = []
    Y_list = []
    for dpath in tqdm(list(FINAL_DATASET_DIR.iterdir())):
        X = np.load(dpath / "X.npy")
        Y = np.load(dpath / "Y.npy")

        X_list.append(X)
        Y_list.append(Y)

    X_array = np.vstack(X_list)
    Y_array = np.vstack(Y_list)

    print(f"X shape: {X_array.shape}")
    print(f"Y shape: {Y_array.shape}")

    print(f"\nX size: {h.naturalsize(X_array.nbytes, binary=True, format='%.2f')}")
    print(f"Y size: {h.naturalsize(Y_array.nbytes, binary=True, format='%.2f')}")

    return X_array, Y_array


def shuffle(X, Y, seed):
    assert len(X) == len(Y)
    rng = np.random.default_rng(seed)
    indices = rng.permutation(len(X))
    
    X_res = X[indices]
    Y_res = Y[indices]
    return X_res, Y_res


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



def main():
    X, Y = load_data()
    X, Y = shuffle(X, Y, SEED)
    X_train, Y_train, X_val, Y_val, X_test, Y_test = train_val_test_split(X, Y, 0.15, 0.15)

    norm = Normalizer()
    X_train = norm.fit_normalize(X_train)
    X_val = norm.normalize(X_val)
    X_test = norm.normalize(X_test)

    if TRAIN_TEST_VAL_DIR.exists():
        shutil.rmtree(TRAIN_TEST_VAL_DIR)
    
    TRAIN_TEST_VAL_DIR.mkdir(parents=True, exist_ok=True)

    np.save(TRAIN_TEST_VAL_DIR / "X_train.npy", X_train)
    np.save(TRAIN_TEST_VAL_DIR / "X_val.npy", X_val)
    np.save(TRAIN_TEST_VAL_DIR / "X_test.npy", X_test)
    np.save(TRAIN_TEST_VAL_DIR / "Y_train.npy", Y_train)
    np.save(TRAIN_TEST_VAL_DIR / "Y_val.npy", Y_val)
    np.save(TRAIN_TEST_VAL_DIR / "Y_test.npy", Y_test)

if __name__ == "__main__":
    main()
