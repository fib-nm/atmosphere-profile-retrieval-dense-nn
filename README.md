# thesis
Модели находятся в папке models.

Чтобы запустить их, нужно создать папку 'inputs' и поместить в нее датасет 'dataset_t5r10_ts0.1.bin'.
## Requirements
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
## Результаты
Лучшие средние mean_log лоссы моделей на датасете val:
1 - 0.2831842480227351
1.1 - 0.2786391181871295
6 - 0.3500501408886451
6.1 - 0.3114135538299496
6.2 - 0.302128214102525
7 (num_decoder_layers=1) - 0.3119917113620501
7 (num_decoder_layers=6) - 0.3012050843725984