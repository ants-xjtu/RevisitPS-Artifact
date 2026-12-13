"""Atomically reserve numeric output directories for concurrent simulations."""
from pathlib import Path
import secrets


def reserve_config_directory(output_root):
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)
    while True:
        config_id = str(secrets.randbelow(1000000000))
        try:
            (root / config_id).mkdir()
        except FileExistsError:
            continue
        return config_id
