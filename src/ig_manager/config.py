from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
PROFILES_DIR = DATA_DIR / "profiles"
DB_PATH = DATA_DIR / "manager.db"
MAX_ACCOUNTS = 20
INSTAGRAM_HOME = "https://www.instagram.com/"
