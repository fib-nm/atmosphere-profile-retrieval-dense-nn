from pathlib import Path
import gzip
import shutil

PREPROCESSING_DIR = Path(__file__).resolve().parent
STATIONS_DIR = PREPROCESSING_DIR / "data" / "stations"

for station in STATIONS_DIR.iterdir():
    inv_dir = station / "inventories"

    if not inv_dir.exists():
        continue

    for path in inv_dir.iterdir():
        if path.suffix == ".gz":
            continue
        gz_path = path.with_suffix(path.suffix + ".gz")

        with path.open("rb") as f_in, gzip.open(gz_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

        path.unlink()
