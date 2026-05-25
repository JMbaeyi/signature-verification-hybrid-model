"""
GPU Training Script for Hybrid CNN-RNN Signature Verification.

Requirements fulfilled:
  1. DatasetLoader reads from data/manifests/full_manifest.csv
  2. GPU training with .to(device)
  3. Mixed precision (autocast + GradScaler)
  4. Early stopping with patience=10 on val_loss
  5. Best checkpoint saved to models/best_model.pth

Usage:
  python signature_verification/training/train_gpu.py
"""

import os
import sys
import csv
import json
import time
import argparse
import numpy as np
from pathlib import Path
from datetime import datetime

import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import ReduceLROnPlateau
import torch.backends.cudnn as cudnn
from torch.amp import autocast, GradScaler
from tqdm import tqdm
from sklearn.metrics import roc_curve, auc, confusion_matrix, accuracy_score
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score

# Paths
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'src'))
sys.path.insert(0, str(PROJECT / 'training'))

from models.cnn_backbones import get_resnet18_backbone
from models.hybrid_rnn import HybridCNNRNN
from dataset_loader import get_loaders


# ── Device ─────────────────────────────────────────────────────────────────

def setup_device():
    if torch.cuda.is_available():
        device = torch.device('cuda')
        cudnn.benchmark = True
        name = torch.cuda.get_device_name(0)
        mem = torch.cuda.get_device_properties(0).total_memory / 1024**3
        print(f"GPU: {name} ({mem:.1f} GB) | CUDA {torch.version.cuda}")
    else:
        device = torch.device('cpu')
        print("WARNING: No GPU — training on CPU (will be very slow)")
    return device


# ── Metrics ────────────────────────────────────────────────────────────────

def compute_eer(y_true, y_scores):
    fpr, tpr, thresholds = roc_curve(y_true, y_scores)
    fnr = 1 - tpr
    idx = np.argmin(np.abs(fpr - fnr))
    return float((fpr[idx] + fnr[idx]) / 2), float(thresholds[idx])


# ── Train One Epoch ────────────────────────────────────────────────────────

def train_epoch(model, loader, criterion, optimizer, scaler, device, epoch, total):
    model.train()
    loss_sum, correct, total_n = 0.0, 0, 0

    pbar = tqdm(loader, desc=f"Epoch {epoch}/{total} [TRAIN]", leave=False)
    for images, labels in pbar:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True).unsqueeze(1)

        optimizer.zero_grad(set_to_none=True)

        with autocast('cuda'):
            out = model(images)
            logits = out[0] if isinstance(out, tuple) else out
            loss = criterion(logits, labels)

        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()

        bs = images.size(0)
        loss_sum += loss.item() * bs
        total_n += bs
        with torch.no_grad():
            preds = (torch.sigmoid(logits) > 0.5).float()
            correct += (preds == labels).sum().item()

        pbar.set_postfix(loss=f"{loss_sum/total_n:.4f}", acc=f"{correct/total_n:.4f}")

    return loss_sum / total_n, correct / total_n


# ── Validate ───────────────────────────────────────────────────────────────

@torch.no_grad()
def validate(model, loader, criterion, device, epoch, total):
    model.eval()
    loss_sum, correct, total_n = 0.0, 0, 0
    all_labels, all_scores = [], []

    pbar = tqdm(loader, desc=f"Epoch {epoch}/{total} [VAL]", leave=False)
    for images, labels in pbar:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True).unsqueeze(1)

        with autocast('cuda'):
            out = model(images)
            logits = out[0] if isinstance(out, tuple) else out
            loss = criterion(logits, labels)

        bs = images.size(0)
        loss_sum += loss.item() * bs
        total_n += bs
        probs = torch.sigmoid(logits)
        preds = (probs > 0.5).float()
        correct += (preds == labels).sum().item()

        all_labels.extend(labels.cpu().numpy().flatten())
        all_scores.extend(probs.cpu().numpy().flatten())

    val_loss = loss_sum / total_n
    val_acc = correct / total_n

    try:
        eer, _ = compute_eer(np.array(all_labels), np.array(all_scores))
    except Exception:
        eer = 0.0

    return val_loss, val_acc, eer


# ── Main ───────────────────────────────────────────────────────────────────

def main(args):
    print("=" * 60)
    print("HYBRID CNN-RNN SIGNATURE VERIFICATION — GPU TRAINING")
    print("=" * 60)

    device = setup_device()

    # Directories
    models_dir = PROJECT / 'models'
    logs_dir = PROJECT / 'logs'
    results_dir = PROJECT / 'results'
    for d in [models_dir, logs_dir, results_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # ── 1. Load data from CSV manifest ──
    manifest = PROJECT / 'data' / 'manifests' / args.manifest
    print(f"\nManifest: {manifest}")
    train_loader, val_loader, test_loader, pos_weight = get_loaders(
        str(manifest), batch_size=args.batch_size, img_size=args.img_size)

    # ── 2. Build model and move to GPU ──
    print(f"\nBuilding HybridCNNRNN (rnn={args.rnn_type})...")
    backbone = get_resnet18_backbone(pretrained=True)
    model = HybridCNNRNN(
        backbone=backbone, sequence_length=196, hidden_dim=256,
        num_layers=2, rnn_type=args.rnn_type, use_attention=True,
        dropout=0.5, num_classes=1
    ).to(device)

    params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Trainable params: {params:,}")

    # Fix for lazy initialization: perform a dummy forward pass to create self.rnn
    # before attempting to load state_dict, which otherwise fails with "Unexpected key(s)".
    dummy_input = torch.randn(2, 1, args.img_size, args.img_size).to(device)
    with torch.no_grad():
        _ = model(dummy_input)

    # Loss with class weights
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight.to(device))

    # ── 3. Mixed precision ──
    scaler = GradScaler('cuda')
    print("Mixed precision: ENABLED")

    # ── 4. Early stopping & Resuming setup ──
    best_val_loss = float('inf')
    patience_counter = 0
    best_path = str(models_dir / 'best_model.pth')
    start_epoch = 1

    if args.resume:
        resume_path = args.resume
        if os.path.isfile(resume_path):
            print(f"\n=> Loading checkpoint '{resume_path}'")
            ckpt = torch.load(resume_path, map_location=device)
            start_epoch = ckpt['epoch'] + 1
            model.load_state_dict(ckpt['model_state_dict'])
            best_val_loss = ckpt.get('val_loss', float('inf'))
            print(f"=> Loaded checkpoint (epoch {ckpt['epoch']}, best_val_loss: {best_val_loss:.4f})")
        else:
            print(f"=> No checkpoint found at '{resume_path}'")

    # Create optimizer AFTER model is fully initialized (including lazy RNN)
    # and after checkpoint model weights are loaded.
    optimizer = optim.Adam(model.parameters(), lr=args.lr, weight_decay=1e-4)
    if args.resume and os.path.isfile(args.resume):
        try:
            optimizer.load_state_dict(ckpt['optimizer_state_dict'])
            print(f"=> Restored optimizer state")
        except (ValueError, KeyError) as e:
            print(f"=> Could not restore optimizer state (param mismatch), using fresh optimizer. ({e})")
    scheduler = ReduceLROnPlateau(optimizer, 'min', factor=0.5, patience=5)

    # Logging
    log_path = str(logs_dir / f'training_log_{args.run_name}.csv')
    log_file = open(log_path, 'w', newline='')
    log_writer = csv.writer(log_file)
    log_writer.writerow(['epoch', 'train_loss', 'val_loss', 'train_acc', 'val_acc', 'val_eer', 'lr'])

    print(f"\nTraining: {args.epochs} epochs, batch={args.batch_size}, patience={args.patience}")
    print(f"Checkpoint: {best_path}")
    print("-" * 60)

    start = time.time()

    for epoch in range(start_epoch, args.epochs + 1):
        t0 = time.time()

        train_loss, train_acc = train_epoch(
            model, train_loader, criterion, optimizer, scaler, device, epoch, args.epochs)

        val_loss, val_acc, val_eer = validate(
            model, val_loader, criterion, device, epoch, args.epochs)

        scheduler.step(val_loss)
        lr = optimizer.param_groups[0]['lr']
        elapsed = time.time() - t0

        print(f"Epoch {epoch:3d}/{args.epochs} | "
              f"Train {train_loss:.4f}/{train_acc:.4f} | "
              f"Val {val_loss:.4f}/{val_acc:.4f} | "
              f"EER {val_eer:.4f} | LR {lr:.6f} | {elapsed:.0f}s")

        log_writer.writerow([epoch, train_loss, val_loss, train_acc, val_acc, val_eer, lr])
        log_file.flush()

        # ── 5. Save best checkpoint ──
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            patience_counter = 0
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss, 'val_acc': val_acc, 'val_eer': val_eer,
            }, best_path)
            print(f"  ✅ Saved best model (val_loss={val_loss:.4f})")
        else:
            patience_counter += 1
            if patience_counter >= args.patience:
                print(f"\n⏹ Early stopping at epoch {epoch}")
                break

        # GPU memory
        if device.type == 'cuda':
            used = torch.cuda.max_memory_allocated() / 1024**3
            total_mem = torch.cuda.get_device_properties(0).total_memory / 1024**3
            print(f"  VRAM: {used:.2f}/{total_mem:.2f} GB")

    log_file.close()
    total_time = time.time() - start
    print(f"\nTraining complete: {total_time/60:.1f} min, best val_loss={best_val_loss:.4f}")

    # ── Test Evaluation ──
    print("\n" + "=" * 60)
    print("TEST SET EVALUATION")
    print("=" * 60)

    ckpt = torch.load(best_path, map_location=device)
    model.load_state_dict(ckpt['model_state_dict'])
    model.eval()

    all_labels, all_scores = [], []
    with torch.no_grad():
        for images, labels in tqdm(test_loader, desc="Testing"):
            images = images.to(device, non_blocking=True)
            with autocast('cuda'):
                out = model(images)
                logits = out[0] if isinstance(out, tuple) else out
            probs = torch.sigmoid(logits).cpu().numpy().flatten()
            all_labels.extend(labels.numpy().flatten())
            all_scores.extend(probs)

    y_true = np.array(all_labels)
    y_scores = np.array(all_scores)
    y_pred = (y_scores >= 0.5).astype(int)

    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    try:
        auc_val = roc_auc_score(y_true, y_scores)
        eer, eer_t = compute_eer(y_true, y_scores)
    except Exception:
        auc_val, eer, eer_t = 0, 0, 0.5

    print(f"Accuracy:  {acc:.4f}")
    print(f"Precision: {prec:.4f}")
    print(f"Recall:    {rec:.4f}")
    print(f"F1:        {f1:.4f}")
    print(f"AUC:       {auc_val:.4f}")
    print(f"EER:       {eer:.4f} (t={eer_t:.3f})")

    report = {
        'run_name': args.run_name,
        'timestamp': datetime.now().isoformat(),
        'training': {
            'epochs_trained': epoch, 'best_val_loss': round(best_val_loss, 4),
            'total_time_min': round(total_time / 60, 1),
            'batch_size': args.batch_size, 'lr': args.lr, 'img_size': args.img_size,
        },
        'test_metrics': {
            'accuracy': round(acc, 4), 'precision': round(prec, 4),
            'recall': round(rec, 4), 'f1_score': round(f1, 4),
            'auc': round(auc_val, 4), 'eer': round(eer, 4),
        },
        'confusion_matrix': confusion_matrix(y_true, y_pred).tolist(),
    }

    report_path = str(results_dir / 'evaluation_report.json')
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"\nReport saved: {report_path}")


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--manifest', default='full_manifest.csv')
    p.add_argument('--run_name', default='combined')
    p.add_argument('--batch_size', type=int, default=16)
    p.add_argument('--epochs', type=int, default=50)
    p.add_argument('--lr', type=float, default=1e-4)
    p.add_argument('--img_size', type=int, default=220)
    p.add_argument('--rnn_type', default='lstm', choices=['lstm', 'gru'])
    p.add_argument('--patience', type=int, default=10)
    p.add_argument('--resume', type=str, default='', help='Path to checkpoint to resume from')
    args = p.parse_args()

    torch.manual_seed(42)
    np.random.seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    main(args)
