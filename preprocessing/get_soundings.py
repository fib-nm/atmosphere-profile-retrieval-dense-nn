import aiohttp
import asyncio

from bs4 import BeautifulSoup

import re
import json
import csv
import time

from tqdm import tqdm
from pathlib import Path
from datetime import datetime
from compression import zstd
from io import StringIO

import concurrent.futures


PREPROCESSING_DIR = Path(__file__).resolve().parent

DATA_DIR = PREPROCESSING_DIR / "data"
STATIONS_DIR = DATA_DIR / "stations"
STATION_LIST_PATH = DATA_DIR / "station_list.json"

LOG_PATH = DATA_DIR / "sounding_log.jsonl"

BASE_URL = "http://weather.uwyo.edu/wsgi/sounding"


class Scraper:
    def generate_station_to_src(self):
        with open(STATION_LIST_PATH, 'r') as st:
            station_list_json = json.load(st)
        
        for station_json in station_list_json['stations']:
            station_id = station_json['stationid']
            station_src = station_json['src']
            self.st_to_src[station_id] = station_src

    @staticmethod
    def delete_broken_inventories():
        for inv in STATIONS_DIR.rglob("[0-9][0-9][0-9][0-9].txt.zst"):
            try:
                with zstd.open(inv, 'rt', encoding="utf-8") as f:
                    f.read(1)
                    delete = False
            except EOFError:
                delete = True

            if delete:
                inv.unlink()
    
    @staticmethod
    def station_t_to_filepath(station_id: str, timestamp: str):
        return STATIONS_DIR / station_id / "soundings" / f"{timestamp.strip()}.csv.zst"

    def load_all_inventories(self, batch):
        station_timestamp = []
        
        with tqdm(total=batch) as pbar:
            for inv in STATIONS_DIR.rglob("[0-9][0-9][0-9][0-9].txt.zst"):
                station_id = inv.parent.parent.name

                with zstd.open(inv, 'rt', encoding="utf-8") as f:
                    for timestamp in f:
                        timestamp = timestamp.strip()
                        if not self.station_t_to_filepath(station_id, timestamp).exists():
                            station_timestamp.append((station_id, timestamp))
                            pbar.update(1)

                            if len(station_timestamp) == batch:
                                return station_timestamp
        
        return station_timestamp
    

    # batch is the number of timestamps that will be loaded. batch=-1 means that all timestamps (several million) will be loaded
    def __init__(self, batch=-1, delete_broken_files=False):
        # Creating station_id to src dict
        self.st_to_src = {}
        self.generate_station_to_src()
        
        # Deleting broken files
        if delete_broken_files:
            self.delete_broken_inventories() # 0.933 с
        
        # Loading inventories
        print("Started loading timestamps.")
        self.station_timestamp = self.load_all_inventories(batch)
        print("Finished loading timestamps.")

        self.headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/147.0"
        }

        self.sleep_lock = asyncio.Lock()


    @staticmethod
    def write_log(station_id, timestamp, status):
        t = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_dict = {"timestamp": t, "station_id": station_id, "sounding_timestamp": timestamp, "response_status": status}
        log = json.dumps(log_dict)
        with open(LOG_PATH, 'a') as f:
            f.write(log + "\n")
    

    def write_csv_file(self, station_id, timestamp, csv_str):
        path = self.station_t_to_filepath(station_id, timestamp)
        path.parent.mkdir(parents=True, exist_ok=True)

        csv_io = StringIO(csv_str)
        reader = csv.reader(csv_io)
        
        needed_columns = ["geopotential height_m", "pressure_hPa", "temperature_C", "relative humidity_%"]
        column_index = {}

        for l in reader:
            first_line = l
            break
        
        for i in range(len(first_line)):
            if first_line[i] in needed_columns:
                column_index[first_line[i]] = i

        with zstd.open(path, 'wt', newline='', encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(needed_columns)

            for l in reader:
                row = []
                for needed_col in needed_columns:
                    row.append(l[column_index[needed_col]].strip())
                writer.writerow(row)


    async def fetch(self, client, station_id, timestamp, sleep_time):
        async with self.sleep_lock:
            await asyncio.sleep(sleep_time)
        
        params = {
            "datetime": timestamp,
            "id": station_id,
            "type": "TEXT:CSV",
            "src": self.st_to_src.get(station_id, "UNKNOWN")
        }
        try:
            async with client.get(BASE_URL, params=params, headers=self.headers) as resp:
                try:
                    resp.raise_for_status()
                except aiohttp.ClientResponseError as e:
                    return station_id, timestamp, f"http_{e.status}", None
                
                csv = await resp.text()
                return station_id, timestamp, "ok", csv
        except asyncio.TimeoutError:
            return station_id, timestamp, "timeout", None
        except aiohttp.ClientConnectorError:
            return station_id, timestamp, "connection error", None
        except aiohttp.client_exceptions.ServerDisconnectedError:
            return station_id, timestamp, "server disconnected", None

    async def main(self, timeout, sleep_time):
        encountered_429 = False

        timeout = aiohttp.ClientTimeout(total=timeout)
        connector = aiohttp.TCPConnector(resolver=aiohttp.resolver.ThreadedResolver())

        print("Started loading soundings.")
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as client:
            tasks = [asyncio.create_task(self.fetch(client, station_id, timestamp, sleep_time)) for station_id, timestamp in self.station_timestamp]
            pbar = tqdm(asyncio.as_completed(tasks), total=len(self.station_timestamp))
            
            for completed in pbar:
                station_id, timestamp, status, data = await completed
                pbar.set_postfix(id=station_id, timestamp=timestamp, status=status)

                self.write_log(station_id, timestamp, status)

                if status == "ok":
                    self.write_csv_file(station_id, timestamp, data)
                
                if status == "http_400":
                    path = self.station_t_to_filepath(station_id, timestamp)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with zstd.open(path, 'wt', newline='', encoding="utf-8") as f:
                        f.write("HTTP error 400")
                
                if status == "http_429":
                    encountered_429 = True
                    break
            
        if encountered_429:
            for t in tasks:
                if not t.done():
                    t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            print("Got HTTP 429 error.")
        
        print("Finished loading soundings.")


if __name__ == "__main__":
    scraper = Scraper(50_000)
    asyncio.run(scraper.main(30, 0.3))
    # http_429 через 1420 запросов при задержке 0.1
    # При получении http_429 сайт блокирует меня примерно на 1-1.5 часов
