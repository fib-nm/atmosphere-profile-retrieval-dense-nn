# thesis
Проект по предсказанию профилей влажности атмосферы по яркостным температурам нисходящего излучения.

Модели находятся в папке models.

Чтобы запустить их, нужно создать папку 'inputs' и поместить в нее датасет 'dataset_t5r10_ts0.1.bin'.
## Requirements
Training:
```
ipykernel
ipympl
jupyterlab-widgets
numpy
matplotlib
dill
torch
tqdm
humanize
scipy
```

Scraping:
```
ipykernel
ipympl
jupyterlab-widgets
requests
beautifulsoup4
tqdm
humanize
```
## Preprocessing
Данные взяты из датасета ['Integrated Global Radiosonde Archive'](https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive). Чтобы скачать, распарсить и проанализировать данные оттуда, нужно
1. Получить список станций список станций: `python scraper.py -lp`
2. Выбрать станции для скачивания данных из сгенерированного `station_list.csv` (рекоммендуется выбирать самые большие)
3. Скачать архив данных для выбранных станций: `python scraper.py -s <station_id>`
4. Распарсить скачанные ZIP архивы: `python parser.py`
5. Запустить ячейки из `igra_database_stats.ipynb`
## Benchmarks
### Лоссы
#### Mean log error
Лучшие средние "mean log error" лоссы моделей на датасете val:

1 - 0.23121974918131644

1.1 - 0.2786391181871295

6 - 0.3500501408886451

6.1 - 0.3114135538299496

6.2 - 0.302128214102525 (самая простая архитектура из моделей 6.* и при этом не уступает остальным в качестве)

6.3 - 0.31143188641334957

6.4 - 0.28253806260629344

6.5 - 0.9267045864118979

7 (num_decoder_layers=1) - 0.3119917113620501

7 (num_decoder_layers=6) - 0.3012050843725984

8 - 0.3128133981417005
#### Mean square error
Лучшие средние "mean square error" лоссы моделей на датасете val:

1.dense_model - 0.06864670185873714

1.1.dense_model_v2 - 0.08545054755030343

1.2.linear_layer - 0.1262421655970124

1.3.dense_model_no_softplus - 0.06073614684506678

1.4.dense_nosoftplus_217 - 0.04247963652372933

3.linear_embeddings_transformer - "0.025555730833170507"

6.encoder_only - 0.164999542113107

6.6.encoder_only_v2n_217_nosoftplus - 0.08890410758053455

8.ensemble100 - 0.11757971156531802
### Время обучения
Длительность одной эпохи обучения:

6.3 - {3:21, 3:39, 3:41, 3:50, 3:54}

6.4 - {3:12, 3:49, 4:00, 4:08, 3:53}

8 - {11:45, 11:49, 11:53, 11:32, 11:26}
