import argparse
import re
import csv
import shutil
import json

from pathlib import Path
from bs4 import BeautifulSoup
import humanize as h
from zipfile import ZipFile
from tqdm import tqdm

IGRA_DIR = Path(__file__).resolve().parent

DATA_DIR = IGRA_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
ZIP_DIR = DATA_DIR / "ZIPs"

METADATA_PATH = DATA_DIR / "station_metadata"
RAW_LIST_PATH = METADATA_PATH / "raw_station_list.txt"
ARCHIVE_PATH = METADATA_PATH / "archive_page.html"
LIST_PATH = METADATA_PATH / "station_list.json"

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

I. FORMAT OF "igrav2.2-station-list.txt"
------------------------------
Variable   Columns   Type
------------------------------
ID            1-11   Character
LATITUDE     13-20   Real
LONGITUDE    22-30   Real
ELEVATION    32-37   Real
STATE        39-40   Character
NAME         42-71   Character
FSTYEAR      73-76   Integer
LSTYEAR      78-81   Integer
NOBS         83-88   Integer
------------------------------
"""
# Все значения могут содержать пробелы в начале или конце
# Индексы в таблице идут с 1, правый индекс включается, так что для slice'ов из левого индекса нужно вычесть 1
# Sounding slices
PRESS_SLICE = slice(9, 15)
HEIGHT_SLICE = slice(16, 21)
TEMP_SLICE = slice(22, 27)
HUMIDITY_SLICE = slice(28, 33)

# Date slices
YEAR_SLICE = slice(13, 17)
MONTH_SLICE = slice(18, 20)
DAY_SLICE = slice(21, 23)
HOUR_SLICE = slice(24, 26)

# Station list slices
LIST_ID_SLICE = slice(0, 11)
LIST_LATITUDE_SLICE = slice(12, 20)
LIST_LONGITUDE_SLICE = slice(21, 30)
LIST_FIRST_YEAR_SLICE = slice(72, 76)
LIST_LAST_YEAR_SLICE = slice(77, 81)
LIST_SOUNDINGS_SLICE = slice(82, 88)


MIN_LINES = 2



def parse_archive_page():
    with open(ARCHIVE_PATH) as f:
        soup = BeautifulSoup(f, 'html.parser')
        body = soup.table.tbody
        rows = body.find_all('tr')

        id_size = {}

        for row in rows:
            tds = row.find_all('td')

            if len(tds) != 4:
                continue

            m_id = re.search(r"(.*)-", tds[0].string)

            if m_id is None:
                continue

            st_id = m_id.group(1)
            size = int(tds[2].string)
            size_h = h.naturalsize(size, binary=True, format='%.2f')

            id_size[st_id] = (str(size), size_h)
        
        return id_size


def parse_station_list():
    id_data = {}

    with open(RAW_LIST_PATH) as f:
        for line in f:
            st_id = line[LIST_ID_SLICE].strip()
            lat = line[LIST_LATITUDE_SLICE].strip()
            lon = line[LIST_LONGITUDE_SLICE].strip()
            fyear = line[LIST_FIRST_YEAR_SLICE].strip()
            lyear = line[LIST_LAST_YEAR_SLICE].strip()
            s_number = line[LIST_SOUNDINGS_SLICE].strip()

            years = int(lyear) - int(fyear) + 1
            if lat == "-98.8888":
                lat = "-"
            if lon == "-998.8888":
                lon = "-"

            if len(st_id) > 0:
                id_data[st_id] = (s_number, lat, lon, lyear, str(years))
    
    return id_data



def parse_station_metadata(overwrite_existing):
    if LIST_PATH.exists():
        if overwrite_existing:
            print(f"Station list already exists, overwriting")
        else:
            print(f"Station list already exists, aborting")
            return
    
    if not ARCHIVE_PATH.exists():
        print("Error: archive_page.html does not exist")
        return
    
    if not RAW_LIST_PATH.exists():
        print("Error: station_list.txt does not exist")
        return
    
    id_size = parse_archive_page()
    id_data = parse_station_list()

    all_ids = set()
    for st_id in id_size.keys():
        all_ids.add(st_id)
    for st_id in id_data.keys():
        all_ids.add(st_id)
    
    data_list = []

    for st_id in all_ids:
        row = ["-"]*8
        row[0] = st_id

        size_t = id_size.get(st_id)
        data_t = id_data.get(st_id)

        if data_t:
            s_number, lat, long, lyear, years = data_t
            row[1] = s_number
            row[4] = lat
            row[5] = long
            row[6] = lyear
            row[7] = years

        if size_t:
            size_b, size_h = size_t
            row[2] = size_b
            row[3] = size_h
        
        data_list.append(row)
    

    data_sorted = sorted(data_list, key=lambda x: int(x[1]) if x[1]!="-" else 0, reverse=True)

    with open(LIST_PATH, 'w') as f:
        json_list = []
        for row in data_sorted:
            row_dict = {
                "station ID": row[0],
                "sounding number": h.intcomma(row[1]),
                "size (bytes)": h.intcomma(row[2]),
                "size": row[3],
                "latitude": row[4],
                "longitude": row[5],
                "last year": row[6],
                "years": row[7]
            }

            json_list.append(row_dict)
        
        json.dump(json_list, f, indent=4)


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
            print(f"Station {station_id} directory already exists, overwriting")
            shutil.rmtree(station_dir)
        else:
            print(f"Station {station_id} directory already exists, aborting")
            return

    station_dir.mkdir(parents=True, exist_ok=False)

    zip_path = ZIP_DIR / f"{station_id}-data.txt.zip"
    if not zip_path.exists():
        print(f"Error: {station_id}-data.txt.zip does not exist!")
        return

    with ZipFile(zip_path, 'r') as myzip:
        filename = f"{station_id}-data.txt"

        with myzip.open(filename, 'r') as myfile:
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
    print("Started parsing all ZIP files")
    for st_zip in ZIP_DIR.rglob("*-data.txt.zip"):
        cur_id = st_zip.stem.split('-')[0]
        parse_station_zip(cur_id, overwrite_existing)
    print("Finished parsing all ZIP files")


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("-m", "--metadata", action="store_true", help="parse station metadata pages")
    group.add_argument("-s", "--station-id", help="parse station ZIP file (pass \"all\" to parse all stations)")
    parser.add_argument("-o", "--overwrite-existing", action="store_true", help="overwrite existing data (default behaviour is to abort parsing)")

    args = parser.parse_args()

    if args.metadata:
        parse_station_metadata(args.overwrite_existing)
    elif args.station_id == "all":
        parse_all_station_zips(args.overwrite_existing)
    else:
        parse_station_zip(args.station_id, args.overwrite_existing)


if __name__ == "__main__":
    main()
