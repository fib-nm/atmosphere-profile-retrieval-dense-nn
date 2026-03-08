import argparse
import re
import csv
import shutil

from pathlib import Path
from bs4 import BeautifulSoup
import humanize as h
from zipfile import ZipFile
from tqdm import tqdm

PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
ZIP_DIR = DATA_DIR / "ZIPs"

"""
Header Record Format:
---------------------------------
Variable   Columns  Type
---------------------------------
HEADREC       1-  1  Character
ID            2- 12  Character
YEAR         14- 17  Integer
MONTH        19- 20  Integer
DAY          22- 23  Integer
HOUR         25- 26  Integer
RELTIME      28- 31  Integer
NUMLEV       33- 36  Integer
P_SRC        38- 45  Character
NP_SRC       47- 54  Character
LAT          56- 62  Integer
LON          64- 71  Integer
---------------------------------

Data Record Format:
-------------------------------
Variable        Columns Type  
-------------------------------
LVLTYP1         1-  1   Integer
LVLTYP2         2-  2   Integer
ETIME           4-  8   Integer
PRESS          10- 15   Integer
PFLAG          16- 16   Character
GPH            17- 21   Integer
ZFLAG          22- 22   Character
TEMP           23- 27   Integer
TFLAG          28- 28   Character
RH             29- 33   Integer
DPDP           35- 39   Integer
WDIR           41- 45   Integer
WSPD           47- 51   Integer
-------------------------------
"""
# Все значения могут содержать пробелы в начале или конце
# Индексы в таблице идут с 1, правый индекс включается, так что для slice'ов из левого индекса нужно вычесть 1
PRESS_SLICE = slice(9, 15)
HEIGHT_SLICE = slice(16, 21)
TEMP_SLICE = slice(22, 27)
HUMIDITY_SLICE = slice(28, 33)

YEAR_SLICE = slice(13, 17)
MONTH_SLICE = slice(18, 20)
DAY_SLICE = slice(21, 23)
HOUR_SLICE = slice(24, 26)


MIN_LINES = 2


# Критерии отбора данных (еще не реализовано):
# 1. Среди давления, высоты, температуры и влажности нет NaN'ов
# 2. Давление, температура (в кельвинах) и влажность положительные, влажность меньше 100% (вывести если будет нарушено)
# 3. Высота в пределах сампла строго растет (вывести если будет нарушено)
# 4. Минимум 2 не NaN значения
# 5. Высоты начинаются ниже 100 м, заканчиваются выше 15 км
# 6. Медианный шаг по высоте меньше 200 м


def parse_station_zip(station_id, overwrite_existing):
    print(f"Started parsing {station_id}-data.txt.zip")
    station_dir = STATIONS_DIR / station_id
    
    if station_dir.exists():
        if overwrite_existing:
            print(f"Station {station_id} directory already exists, overwriting.")
            shutil.rmtree(station_dir)
        else:
            print(f"Station {station_id} directory already exists, aborting.")
            return

    station_dir.mkdir(parents=True, exist_ok=False)

    zip_path = ZIP_DIR / f"{station_id}-data.txt.zip"
    if not zip_path.exists():
        print(f"Error: {station_id}-data.txt.zip does not exist!")
        return

    with ZipFile(zip_path, 'r') as myzip:
        filename = f"{station_id}-data.txt"

        with myzip.open(filename, 'r') as myfile:
            p_parsed = STATIONS_DIR / f"{station_id}-parsed.txt"

            cur_date = None
            cur_rows = []

            for line_b in tqdm(myfile):
                line = line_b.decode('utf-8')
                if line[0] == "#":
                    if len(cur_rows) >= MIN_LINES:
                        filepath = station_dir / f"{cur_date}.csv"
                        with open(filepath, 'w', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow(["pressure", "height", "temperature", "humidity"])
                            for row in cur_rows:
                                writer.writerow(row)

                    cur_rows.clear()
            
                    year = line[YEAR_SLICE].strip()
                    month = line[MONTH_SLICE].strip()
                    day = line[DAY_SLICE].strip()
                    hour = line[HOUR_SLICE].strip()

                    cur_date = f"{year}-{month}-{day}-{hour}"
                else:
                    pressure = line[PRESS_SLICE].strip()
                    height = line[HEIGHT_SLICE].strip()
                    temperature = line[TEMP_SLICE].strip()
                    humidity = line[HUMIDITY_SLICE].strip()

                    row = [pressure, height, temperature, humidity]

                    no_nans = True
                    for i in row:
                        if i=="-9999" or i=="-8888":
                            no_nans = False
                    
                    if no_nans:
                        cur_rows.append(row)

            if len(cur_rows) >= MIN_LINES:
                filepath = station_dir / f"{cur_date}.csv"
                with open(filepath, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(["pressure", "height", "temperature", "humidity"])
                    for row in cur_rows:
                        writer.writerow(row)
    print(f"Finished parsing {station_id}-data.txt.zip")


def parse_all_station_zips(overwrite_existing):
    print("Started parsing all ZIP files.")
    for st_zip in ZIP_DIR.rglob("*-data.txt.zip"):
        cur_id = st_zip.stem.split('-')[0]
        parse_station_zip(cur_id, overwrite_existing)
    print("Finished parsing all ZIP files.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-s", "--station-id", help="parse station ZIP file (if not given, parses all ZIP files)")
    parser.add_argument("-o", "--overwrite-existing", action="store_true", help="overwrite existing data (default behaviour is to abort parsing)")

    args = parser.parse_args()
        
    if args.station_id:
        parse_station_zip(args.station_id, args.overwrite_existing)
    else:
        parse_all_station_zips(args.overwrite_existing)


if __name__ == "__main__":
    main()
