"""Доступ к файлам данных (audio, csv) без обхода всего дерева проекта."""

import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
AUDIO_DIR = os.path.join(DATA_DIR, 'eng_audio_files_mp3')
DATABASE_CSV_PATH = os.path.join(DATA_DIR, 'database_csv', 'database.csv')


def get_audio_dir() -> str:
    """Абсолютный путь к папке с mp3-файлами произношений."""
    return AUDIO_DIR


def get_database_csv_path() -> str:
    """Абсолютный путь к CSV-файлу словаря database.csv."""
    return DATABASE_CSV_PATH
