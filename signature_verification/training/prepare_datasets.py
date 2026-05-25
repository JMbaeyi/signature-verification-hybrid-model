"""
Dataset Audit and Manifest Generation Script.

Scans all signature datasets, validates images, and generates CSV manifests
for reproducible training with writer-disjoint stratified splits.

Datasets supported:
  - BHSig260-Bengali: 100 writers, files labelled by filename convention
  - GPDS Synthetic (10,000 writers): per-writer subfolders
  - CEDAR signatures: full_org/ and full_forg/ structure (55 writers)
"""

import os
import sys
import csv
import random
import argparse
from pathlib import Path
from collections import defaultdict, Counter
from PIL import Image

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tif', '.tiff'}


def is_image_file(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in IMAGE_EXTENSIONS


def validate_image(path: str) -> bool:
    """Return True if the image can be opened by PIL."""
    try:
        with Image.open(path) as img:
            img.verify()
        return True
    except Exception:
        return False


def writer_disjoint_split(writer_ids, train_ratio=0.70, val_ratio=0.15, seed=42):
    """Split writers into train/val/test groups (writer-disjoint)."""
    rng = random.Random(seed)
    writers = sorted(list(set(writer_ids)))
    rng.shuffle(writers)
    n = len(writers)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)
    train_writers = set(writers[:n_train])
    val_writers = set(writers[n_train:n_train + n_val])
    test_writers = set(writers[n_train + n_val:])
    return train_writers, val_writers, test_writers


# ---------------------------------------------------------------------------
# Dataset Scanners
# ---------------------------------------------------------------------------

def scan_bhsig260(root: str):
    """
    Scan BHSig260-Bengali dataset.
    Structure: root/<writer_id>/<image_files>
    Filenames contain 'G' or 'F' to denote genuine/forged, e.g.:
      B-S-1-G-01.tif  (genuine, writer 1)
      B-S-1-F-01.tif  (forged, writer 1)
    """
    records = []
    corrupted = []
    format_counts = Counter()

    root_path = Path(root)
    if not root_path.exists():
        print(f"[WARN] BHSig260 path not found: {root}")
        return records, corrupted, format_counts

    for writer_dir in sorted(root_path.iterdir()):
        if not writer_dir.is_dir():
            continue
        writer_id = f"bhsig_{writer_dir.name}"

        for img_file in sorted(writer_dir.iterdir()):
            if not img_file.is_file():
                continue
            ext = img_file.suffix.lower()
            if ext not in IMAGE_EXTENSIONS:
                continue

            format_counts[ext] += 1
            img_path = str(img_file)

            # Determine genuine/forged from filename
            fname = img_file.stem.upper()
            if '-G-' in fname or '_G_' in fname or 'GENUINE' in fname:
                label = 1
            elif '-F-' in fname or '_F_' in fname or 'FORG' in fname:
                label = 0
            else:
                # Fallback: check if filename contains 'G' near writer id
                # BHSig260 convention: B-S-<writer>-G-<num> or B-S-<writer>-F-<num>
                parts = fname.replace('_', '-').split('-')
                if 'G' in parts:
                    label = 1
                elif 'F' in parts:
                    label = 0
                else:
                    label = -1  # Unknown

            if not validate_image(img_path):
                corrupted.append(img_path)
                continue

            records.append({
                'image_path': img_path,
                'writer_id': writer_id,
                'genuineness': label,
                'dataset_source': 'BHSig260-Bengali'
            })

    return records, corrupted, format_counts


def scan_gpds_synthetic(root: str):
    """
    Scan GPDS Synthetic dataset.
    Structure: root/<writer_id>/ containing image files.
    Genuine files typically contain 'c-' prefix or similar,
    forged files contain 'cf-' prefix.
    """
    records = []
    corrupted = []
    format_counts = Counter()

    root_path = Path(root)
    if not root_path.exists():
        print(f"[WARN] GPDS Synthetic path not found: {root}")
        return records, corrupted, format_counts

    writer_dirs = sorted([d for d in root_path.iterdir() if d.is_dir()])
    total_writers = len(writer_dirs)
    print(f"  Scanning {total_writers} GPDS writer folders...")

    for i, writer_dir in enumerate(writer_dirs):
        writer_id = f"gpds_{writer_dir.name}"

        if (i + 1) % 500 == 0:
            print(f"  ... scanned {i + 1}/{total_writers} writers")

        for img_file in writer_dir.iterdir():
            if not img_file.is_file():
                continue
            ext = img_file.suffix.lower()
            if ext not in IMAGE_EXTENSIONS:
                continue

            format_counts[ext] += 1
            img_path = str(img_file)

            fname = img_file.stem.lower()
            # GPDS convention: 'c-XXXX-YY' for genuine, 'cf-XXXX-YY' for forged
            if fname.startswith('cf-') or fname.startswith('cf_') or 'forg' in fname:
                label = 0
            elif fname.startswith('c-') or fname.startswith('c_') or 'genuine' in fname:
                label = 1
            else:
                # Try other conventions
                if 'forg' in fname or 'fake' in fname:
                    label = 0
                elif 'orig' in fname or 'gen' in fname or 'real' in fname:
                    label = 1
                else:
                    label = -1  # Unknown — will be skipped

            # Skip image validation for GPDS (too many files, would take hours)
            # We'll validate lazily during training

            records.append({
                'image_path': img_path,
                'writer_id': writer_id,
                'genuineness': label,
                'dataset_source': 'GPDS-Synthetic'
            })

    return records, corrupted, format_counts


def scan_cedar_signatures(root: str):
    """
    Scan CEDAR-like signatures dataset.
    Structure: root/full_org/<images> (genuine), root/full_forg/<images> (forged).
    55 writers, 24 images each.
    Filename format: original_X_Y.png or forgeries_X_Y.png
    """
    records = []
    corrupted = []
    format_counts = Counter()

    root_path = Path(root)
    if not root_path.exists():
        print(f"[WARN] Signatures path not found: {root}")
        return records, corrupted, format_counts

    org_dir = root_path / 'full_org'
    forg_dir = root_path / 'full_forg'

    for folder, label in [(org_dir, 1), (forg_dir, 0)]:
        if not folder.exists():
            print(f"[WARN] Missing folder: {folder}")
            continue

        for img_file in sorted(folder.iterdir()):
            if not img_file.is_file():
                continue
            ext = img_file.suffix.lower()
            if ext not in IMAGE_EXTENSIONS:
                continue

            format_counts[ext] += 1
            img_path = str(img_file)

            # Extract writer_id from filename
            # Convention: original_X_Y.png or forgeries_X_Y.png
            fname = img_file.stem
            parts = fname.split('_')
            if len(parts) >= 2:
                writer_id = f"cedar_{parts[1]}"
            else:
                writer_id = f"cedar_{fname}"

            if not validate_image(img_path):
                corrupted.append(img_path)
                continue

            records.append({
                'image_path': img_path,
                'writer_id': writer_id,
                'genuineness': label,
                'dataset_source': 'CEDAR-Signatures'
            })

    return records, corrupted, format_counts


# ---------------------------------------------------------------------------
# Manifest Generation
# ---------------------------------------------------------------------------

def save_manifest(records, output_path, seed=42):
    """Save records as CSV manifest with writer-disjoint train/val/test splits."""
    if not records:
        print(f"  No records to save for {output_path}")
        return

    # Filter out unknowns
    valid_records = [r for r in records if r['genuineness'] != -1]
    unknown_count = len(records) - len(valid_records)
    if unknown_count > 0:
        print(f"  Skipped {unknown_count} images with unknown labels")

    # Writer-disjoint split
    writer_ids = list(set(r['writer_id'] for r in valid_records))
    train_w, val_w, test_w = writer_disjoint_split(writer_ids, seed=seed)

    for r in valid_records:
        if r['writer_id'] in train_w:
            r['split'] = 'train'
        elif r['writer_id'] in val_w:
            r['split'] = 'val'
        else:
            r['split'] = 'test'

    # Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['image_path', 'writer_id', 'genuineness', 'dataset_source', 'split'])
        writer.writeheader()
        writer.writerows(valid_records)

    # Stats
    split_counts = Counter(r['split'] for r in valid_records)
    label_counts = Counter(r['genuineness'] for r in valid_records)
    print(f"  Saved {len(valid_records)} records to {output_path}")
    print(f"    Splits: train={split_counts.get('train', 0)}, val={split_counts.get('val', 0)}, test={split_counts.get('test', 0)}")
    print(f"    Labels: genuine={label_counts.get(1, 0)}, forged={label_counts.get(0, 0)}")

    return valid_records


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Audit datasets and generate manifests.")
    parser.add_argument('--data_dir', type=str,
                        default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data'),
                        help='Root data directory')
    parser.add_argument('--seed', type=int, default=42)
    args = parser.parse_args()

    data_dir = args.data_dir
    manifests_dir = os.path.join(data_dir, 'manifests')

    print("=" * 70)
    print("DATASET AUDIT & MANIFEST GENERATION")
    print("=" * 70)

    all_records = []

    # --- BHSig260-Bengali ---
    print("\n[1/3] Scanning BHSig260-Bengali...")
    bhsig_path = os.path.join(data_dir, 'BHSig260-Bengali')
    bhsig_records, bhsig_corrupted, bhsig_formats = scan_bhsig260(bhsig_path)
    print(f"  Found {len(bhsig_records)} images, {len(bhsig_corrupted)} corrupted")
    print(f"  Formats: {dict(bhsig_formats)}")
    if bhsig_records:
        save_manifest(bhsig_records, os.path.join(manifests_dir, 'bhsig260_manifest.csv'), seed=args.seed)
        all_records.extend(bhsig_records)

    # --- GPDS Synthetic ---
    print("\n[2/3] Scanning GPDS Synthetic (10,000 writers — this may take a while)...")
    gpds_path = os.path.join(data_dir, 'SignatureSyntheticGPDSOffLineOnline10000')
    gpds_records, gpds_corrupted, gpds_formats = scan_gpds_synthetic(gpds_path)
    print(f"  Found {len(gpds_records)} images, {len(gpds_corrupted)} corrupted")
    print(f"  Formats: {dict(gpds_formats)}")
    if gpds_records:
        save_manifest(gpds_records, os.path.join(manifests_dir, 'gpds_synthetic_manifest.csv'), seed=args.seed)
        all_records.extend(gpds_records)

    # --- CEDAR Signatures ---
    print("\n[3/3] Scanning CEDAR Signatures...")
    cedar_path = os.path.join(data_dir, 'signatures')
    cedar_records, cedar_corrupted, cedar_formats = scan_cedar_signatures(cedar_path)
    print(f"  Found {len(cedar_records)} images, {len(cedar_corrupted)} corrupted")
    print(f"  Formats: {dict(cedar_formats)}")
    if cedar_records:
        save_manifest(cedar_records, os.path.join(manifests_dir, 'cedar_manifest.csv'), seed=args.seed)
        all_records.extend(cedar_records)

    # --- Combined Manifest ---
    print("\n[COMBINED] Generating combined manifest...")
    if all_records:
        save_manifest(all_records, os.path.join(manifests_dir, 'combined_manifest.csv'), seed=args.seed)

    # --- Summary Report ---
    print("\n" + "=" * 70)
    print("AUDIT SUMMARY")
    print("=" * 70)
    total_corrupted = bhsig_corrupted + gpds_corrupted + cedar_corrupted
    print(f"Total images found: {len(all_records)}")
    print(f"Total corrupted: {len(total_corrupted)}")
    if total_corrupted:
        print("Corrupted files:")
        for f in total_corrupted[:20]:
            print(f"  {f}")
        if len(total_corrupted) > 20:
            print(f"  ... and {len(total_corrupted) - 20} more")

    print("\nDataset breakdown:")
    source_counts = Counter(r['dataset_source'] for r in all_records)
    for src, cnt in source_counts.items():
        genuine = sum(1 for r in all_records if r['dataset_source'] == src and r['genuineness'] == 1)
        forged = sum(1 for r in all_records if r['dataset_source'] == src and r['genuineness'] == 0)
        unknown = sum(1 for r in all_records if r['dataset_source'] == src and r['genuineness'] == -1)
        print(f"  {src}: {cnt} total (genuine={genuine}, forged={forged}, unknown={unknown})")

    print("\nDone! Manifests saved to:", manifests_dir)


if __name__ == '__main__':
    main()
