"""Install backed-up clinical MSc comparison and ownership hooks."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root))

from app.scraping.uk.brunel import import_clinical_msc_connector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()
folder = root / "logs/brunel" / ("clinical-msc-connector-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
print(json.dumps(import_clinical_msc_connector.install(root, folder, args.apply), indent=2))
