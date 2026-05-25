"""
Dataset Loader — reads directly from data/manifests/full_manifest.csv.
No folder scanning. No file auditing. Just reads the CSV.

CSV columns: image_path, writer_id, genuineness, dataset_source, split
"""

import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader
from PIL import Image
from torchvision import transforms


# ---------------------------------------------------------------------------
# Transforms
# ---------------------------------------------------------------------------

class ResizeWithPadding:
    """Resize maintaining aspect ratio, pad to target size."""
    def __init__(self, size=220, fill=255):
        self.size = (size, size) if isinstance(size, int) else size
        self.fill = fill

    def __call__(self, img):
        w, h = img.size
        ratio = min(self.size[0] / h, self.size[1] / w)
        new_w, new_h = int(w * ratio), int(h * ratio)
        img = transforms.functional.resize(img, (new_h, new_w))
        pad_w = self.size[1] - new_w
        pad_h = self.size[0] - new_h
        padding = (pad_w // 2, pad_h // 2, pad_w - pad_w // 2, pad_h - pad_h // 2)
        return transforms.functional.pad(img, padding, self.fill, 'constant')


def train_transform(size=220):
    return transforms.Compose([
        ResizeWithPadding(size),
        transforms.RandomRotation(10),
        transforms.RandomHorizontalFlip(0.5),
        transforms.ColorJitter(brightness=0.1, contrast=0.1),
        transforms.ToTensor(),
        transforms.Normalize([0.5], [0.5]),
    ])


def eval_transform(size=220):
    return transforms.Compose([
        ResizeWithPadding(size),
        transforms.ToTensor(),
        transforms.Normalize([0.5], [0.5]),
    ])


# ---------------------------------------------------------------------------
# Dataset
# ---------------------------------------------------------------------------

class SignatureDataset(Dataset):
    """
    Reads from a manifest CSV. Returns (image_tensor, label).
    """

    def __init__(self, manifest_path, split='train', transform=None):
        df = pd.read_csv(manifest_path)
        self.data = df[df['split'] == split].reset_index(drop=True)
        self.data = self.data[self.data['genuineness'] != -1].reset_index(drop=True)
        self.transform = transform

        # Class weights for imbalanced data
        counts = self.data['genuineness'].value_counts()
        total = len(self.data)
        self.pos_weight = (counts.get(0, 1) / max(counts.get(1, 1), 1))

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        row = self.data.iloc[idx]
        img_path = row['image_path']
        try:
            img = Image.open(img_path).convert('L')
        except Exception:
            img = Image.new('L', (220, 220), 255)

        if self.transform:
            img = self.transform(img)

        label = torch.tensor(row['genuineness'], dtype=torch.float32)
        return {'image': img, 'genuineness': label, 'image_path': img_path}


# ---------------------------------------------------------------------------
# Create DataLoaders
# ---------------------------------------------------------------------------

def get_loaders(manifest_path, batch_size=16, img_size=220, num_workers=0):
    """
    Returns train_loader, val_loader, test_loader, pos_weight_tensor.
    """
    train_ds = SignatureDataset(manifest_path, 'train', train_transform(img_size))
    val_ds = SignatureDataset(manifest_path, 'val', eval_transform(img_size))
    test_ds = SignatureDataset(manifest_path, 'test', eval_transform(img_size))

    print(f"Train: {len(train_ds)} | Val: {len(val_ds)} | Test: {len(test_ds)}")

    pos_weight = torch.tensor([train_ds.pos_weight], dtype=torch.float32)
    print(f"pos_weight: {pos_weight.item():.4f}")

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                              num_workers=num_workers, pin_memory=True, drop_last=True) if len(train_ds) > 0 else []
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False,
                            num_workers=num_workers, pin_memory=True) if len(val_ds) > 0 else []
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False,
                             num_workers=num_workers, pin_memory=True) if len(test_ds) > 0 else []

    return train_loader, val_loader, test_loader, pos_weight
