from pathlib import Path
from datetime import datetime
import shutil

PREPROCESSING_DIR = Path(__file__).resolve().parent

ATMRAD_DIR = PREPROCESSING_DIR / "atmrad"
FINAL_DATASET_DIR = PREPROCESSING_DIR / "final_dataset"


def backup_atmrad():
    t = datetime.now()
    backup_name = f"atmrad_{t.isoformat()}"

    shutil.copytree(ATMRAD_DIR, PREPROCESSING_DIR / backup_name)

def backup_final():
    t = datetime.now()
    backup_name = f"final_dataset_{t.isoformat()}"

    shutil.copytree(FINAL_DATASET_DIR, PREPROCESSING_DIR / backup_name)


def prepend_atmrad_dot():
    for fpath in ATMRAD_DIR.rglob("*.py"):
        new_lines = []
        with open(fpath, 'r') as f:
            for line in f:
                newline = line.replace("cpu.", "atmrad.cpu.").replace("gpu.", "atmrad.gpu.")
                new_lines.append(newline)

        with open(fpath, 'w') as f:
            f.writelines(new_lines)


def main():
    backup_final()

if __name__ == "__main__":
    main()