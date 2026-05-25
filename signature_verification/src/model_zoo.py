"""Simple model zoo downloader and restore utilities.

This module provides a tiny registry and CLI for downloading pretrained
checkpoints to `experiments/checkpoints/<model_name>/` and for finding
local checkpoint paths for demo consumption.

Features:
- registry: mapping from logical names to URLs (user-editable)
- `download_model(name)` downloads and writes to experiments/checkpoints/<name>/checkpoint.pt
- `get_checkpoint_path(name)` returns a local path if present
"""
from __future__ import annotations
import os
import hashlib
import json
from pathlib import Path
import shutil

try:
    import requests
except Exception:
    requests = None

ROOT = Path(__file__).resolve().parents[1]
ZOO_DIR = ROOT / 'experiments' / 'checkpoints'
REGISTRY_PATH = ROOT / 'configs' / 'model_zoo_registry.json'

# Minimal default registry. Users can extend `configs/model_zoo_registry.json`.
DEFAULT_REGISTRY = {
    "example_baseline": {
        "url": "https://example.com/path/to/baseline_checkpoint.pt",
        "sha256": null,
        "notes": "Replace with real URL"
    }
}


def load_registry():
    if REGISTRY_PATH.exists():
        try:
            with open(REGISTRY_PATH, 'r') as f:
                return json.load(f)
        except Exception:
            return DEFAULT_REGISTRY
    return DEFAULT_REGISTRY


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


def sha256_of_file(path: Path, chunk_size=8192):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(chunk_size), b''):
            h.update(chunk)
    return h.hexdigest()


def download_url(url: str, out_path: Path, chunk_size=8192):
    if requests is None:
        # fallback to urllib
        from urllib.request import urlopen
        with urlopen(url) as r, open(out_path, 'wb') as f:
            shutil.copyfileobj(r, f)
        return out_path

    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        with open(out_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=chunk_size):
                if chunk:
                    f.write(chunk)
    return out_path


def download_model(name: str) -> Path:
    registry = load_registry()
    if name not in registry:
        raise KeyError(f"Model '{name}' not found in registry. Update {REGISTRY_PATH}.")

    entry = registry[name]
    url = entry.get('url')
    if not url:
        raise ValueError(f"No url configured for model {name}")

    out_dir = ZOO_DIR / name
    ensure_dir(out_dir)
    out_path = out_dir / 'checkpoint.pt'

    print(f"Downloading {name} -> {out_path} ...")
    download_url(url, out_path)

    sha256_expected = entry.get('sha256')
    if sha256_expected:
        actual = sha256_of_file(out_path)
        if actual != sha256_expected:
            raise ValueError(f"Checksum mismatch for {name}: expected {sha256_expected}, got {actual}")

    print(f"Downloaded {name} to {out_path}")
    return out_path


def get_checkpoint_path(name: str) -> Path | None:
    p = ZOO_DIR / name / 'checkpoint.pt'
    return p if p.exists() else None


def list_available() -> dict:
    registry = load_registry()
    local = {k: bool(get_checkpoint_path(k)) for k in registry.keys()}
    return {k: {'registered': True, 'downloaded': local[k], **registry[k]} for k in registry}


if __name__ == '__main__':
    import argparse

    p = argparse.ArgumentParser(description='Model zoo downloader')
    p.add_argument('action', choices=['list', 'download', 'path'])
    p.add_argument('--name', type=str, help='Model name')
    args = p.parse_args()

    if args.action == 'list':
        info = list_available()
        for k, v in info.items():
            print(f"{k}: downloaded={v['downloaded']} url={v.get('url')}")

    elif args.action == 'download':
        if not args.name:
            raise SystemExit('Provide --name')
        download_model(args.name)

    elif args.action == 'path':
        if not args.name:
            raise SystemExit('Provide --name')
        p = get_checkpoint_path(args.name)
        if p:
            print(p)
        else:
            print('')
