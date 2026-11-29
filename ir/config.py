"""Konstanta proyek: path data dan seed (PRD §4.4, §13)."""

from pathlib import Path

ROOT: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"
RESOURCES_DIR: Path = DATA_DIR / "resources"
INDEX_DIR: Path = DATA_DIR / "index"
EVAL_DIR: Path = DATA_DIR / "eval"
RESULTS_DIR: Path = DATA_DIR / "results"

SEED: int = 42
