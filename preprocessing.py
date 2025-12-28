import pandas as pd
import numpy as np
import torch

# Оставляет только столбцы яркостных температур
def temps_only(X):
    return X[:, 7:]

# Оставляет только строки с нулевым водозапасом
def wi0(X, y):
    mask = y[:, 0]==0.
        
    y_res = y[mask, :]
    y_res = y_res[:, 1:]

    X_res = X[mask, :]
    return X_res, y_res

# test уже дан, так что его перемешивать не нужно.
# target действительный, так что стратификация не нужна
def shuffle(X, y, rand_seed):
    rng = np.random.default_rng(rand_seed)
    indices = rng.permutation(len(X))
    
    X_res = X[indices]
    y_res = y[indices]
    return X_res, y_res

def train_val_split(X_train, y_train, val_size=0.2):
    n = len(X_train)
    split_ind = int(np.floor((1-val_size)*n))
    
    X_train_res = X_train[:split_ind, :]
    y_train_res = y_train[:split_ind, :]
    
    X_val_res = X_train[split_ind:, :]
    y_val_res = y_train[split_ind:, :]

    return X_train_res, y_train_res, X_val_res, y_val_res


class Normalizer():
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
