"""Loads data_dev into all three databases (PostgreSQL -> MongoDB -> Qdrant)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

steps = [
    ["etl/load_postgres.py", "--dataset", "dev"],
    # without --create-indexes the 2dsphere index is missing and $nearSphere fails
    ["etl/load_mongo.py", "--dataset", "dev", "--create-indexes"],
    # load_qdrant.py reads the relative path "data_dev", so it has to run from the repo root
    ["etl/load_qdrant.py"],
]

for step in steps:
    print(f"\n>>> python {' '.join(step)}")
    subprocess.run([sys.executable, *step], cwd=ROOT, check=True)

print("\nETL finished.")
