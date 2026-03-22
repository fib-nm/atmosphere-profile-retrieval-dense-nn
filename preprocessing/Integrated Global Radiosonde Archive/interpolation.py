import json
import shutil

from pathlib import Path
from tqdm import tqdm
import numpy as np

IGRA_DIR = Path(__file__).resolve().parent

DATA_DIR = IGRA_DIR / "data"
STATIONS_RAW_DIR = DATA_DIR / "stations_raw"
STATIONS_INTERP_DIR = DATA_DIR / "stations_interp"

H_GRID_PATH = STATIONS_INTERP_DIR / "h_grid.npy"
CRITERIA_PATH = IGRA_DIR / "criteria.json"
INTERP_CONF_PATH = IGRA_DIR / "interp_conf.json"

ABS_ZERO = -273.15


def load_criteria():
    with open(CRITERIA_PATH) as f:
        crit = json.load(f)
    
        return crit

def load_interp_conf():
    with open(INTERP_CONF_PATH) as f:
        interp_conf = json.load(f)
    
        return interp_conf



def interp_relative_humidity(raw_array, interp_conf, crits, h_grid):
    min_points = crits["min_points"]
    max_hstep = crits["max_hstep"]

    interp_points = interp_conf["grid_points"]


    heights = raw_array[:, 0]
    pressures = raw_array[:, 1]
    temps = raw_array[:, 2]
    relative_humidity = raw_array[:, 3]

    nonan_mask = ~np.isnan(relative_humidity)

    rh_nonan = relative_humidity[nonan_mask]

    if rh_nonan.size < min_points:
        return

    h_nonan = heights[nonan_mask]
    p_nonan = pressures[nonan_mask]
    t_nonan = temps[nonan_mask]

    hsteps = np.diff(h_nonan)
    max_hstep = np.max(hsteps)
    if max_hstep > max_hstep:
        return


    e_s = 6.112 * np.exp(17.67 * t_nonan / (t_nonan + 243.5))
    e = rh_nonan * e_s
    ah_nonan = 216.7 * e / (t_nonan - ABS_ZERO)

    first_real = np.searchsorted(h_grid, h_nonan[0], side="left")

    p_grid = np.full(interp_points, np.nan)
    t_grid = np.full(interp_points, np.nan)
    ah_grid = np.full(interp_points, np.nan)


    p_grid[first_real:] = np.interp(h_grid[first_real:], h_nonan[first_real:], p_nonan[first_real:])
    t_grid[first_real:] = np.interp(h_grid[first_real:], h_nonan[first_real:], t_nonan[first_real:])
    ah_grid[first_real:] = np.interp(h_grid[first_real:], h_nonan[first_real:], ah_nonan[first_real:])


    final_array = np.hstack((p_grid.reshape(-1, 1), t_grid.reshape(-1, 1), ah_grid.reshape(-1, 1)), dtype=np.float32)

    return final_array, h_nonan[0].astype(np.float32)


def interp_dewpoint_depression(raw_array, interp_conf, crits, h_grid):
    min_points = crits["min_points"]
    max_hstep = crits["max_hstep"]

    interp_points = interp_conf["grid_points"]


    heights = raw_array[:, 0]
    pressures = raw_array[:, 1]
    temps = raw_array[:, 2]
    dewpoint_depression = raw_array[:, 4]

    nonan_mask = ~np.isnan(dewpoint_depression)

    dd_nonan = dewpoint_depression[nonan_mask]

    if dd_nonan.size < min_points:
        return

    h_nonan = heights[nonan_mask]
    p_nonan = pressures[nonan_mask]
    t_nonan = temps[nonan_mask]

    hsteps = np.diff(h_nonan)
    max_hstep = np.max(hsteps)
    if max_hstep > max_hstep:
        return


    T_d = t_nonan - dd_nonan
    e = 6.112 * np.exp(17.67 * T_d / (T_d + 243.5))
    ah_nonan = 216.7 * e / (t_nonan - ABS_ZERO)

    first_real = np.searchsorted(h_grid, h_nonan[0], side="left")

    p_grid = np.full(interp_points, np.nan)
    t_grid = np.full(interp_points, np.nan)
    ah_grid = np.full(interp_points, np.nan)


    p_grid[first_real:] = np.interp(h_grid[first_real:], h_nonan[first_real:], p_nonan[first_real:])
    t_grid[first_real:] = np.interp(h_grid[first_real:], h_nonan[first_real:], t_nonan[first_real:])
    ah_grid[first_real:] = np.interp(h_grid[first_real:], h_nonan[first_real:], ah_nonan[first_real:])


    final_array = np.hstack((p_grid.reshape(-1, 1), t_grid.reshape(-1, 1), ah_grid.reshape(-1, 1)), dtype=np.float32)

    return final_array, h_nonan[0].astype(np.float32)



def interpolate_data():
    crits = load_criteria()
    interp_conf = load_interp_conf()

    STATIONS_INTERP_DIR.mkdir(parents=True, exist_ok=True)

    interp_points = interp_conf["grid_points"]
    abs_humidity_source = interp_conf["abs_humidity_source"]

    upper_bound = crits["upper_bound"]


    h_grid = np.linspace(0, upper_bound, interp_points, dtype=np.float32)
    np.save(H_GRID_PATH, h_grid)


    for stdir in tqdm(list(STATIONS_RAW_DIR.iterdir())):
        stid = stdir.name

        st_interp_dir = STATIONS_INTERP_DIR / stid

        if st_interp_dir.exists():
            shutil.rmtree(st_interp_dir)

        st_interp_dir.mkdir(parents=True, exist_ok=False)


        for fpath in stdir.iterdir():
            raw_array = np.load(fpath)

            if abs_humidity_source == "relative_humidity":
                resp = interp_relative_humidity(raw_array, interp_conf, crits, h_grid)

                if resp is None:
                    continue

                final_array, min_height = resp

                interp_path = st_interp_dir / f"{fpath.stem}-profile.npy"
                np.save(interp_path, final_array)

                min_height_path = st_interp_dir / f"{fpath.stem}-min_height.npy"
                np.save(min_height_path, min_height)

            elif abs_humidity_source == "dewpoint_depression":
                resp = interp_dewpoint_depression(raw_array, interp_conf, crits, h_grid)

                if resp is None:
                    continue

                final_array, min_height = resp

                interp_path = st_interp_dir / f"{fpath.stem}-profile.npy"
                np.save(interp_path, final_array)

                min_height_path = st_interp_dir / f"{fpath.stem}-min_height.npy"
                np.save(min_height_path, min_height)

            else:
                raise Exception("\"abs_humidity_source\" key of interp_conf.json can only take values \"dewpoint_depression\" and \"relative_humidity\"")



def main():
    interpolate_data()

if __name__ == "__main__":
    main()
