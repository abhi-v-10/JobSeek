"""Run explicit release commands with an ignored production environment file."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

root = Path(__file__).resolve().parents[1]
if len(sys.argv) < 3:
    raise SystemExit('Usage: python scripts/manage_production.py ENV_FILE DJANGO_COMMAND [ARGS]')
env_file = Path(sys.argv[1]).resolve()
if not env_file.is_file():
    raise SystemExit('Environment file does not exist')
load_dotenv(env_file, override=True)
os.environ['DJANGO_SETTINGS_MODULE'] = 'config.production'
sys.path.insert(0, str(root / 'backend'))
from django.core.management import execute_from_command_line

execute_from_command_line([sys.argv[0], *sys.argv[2:]])
