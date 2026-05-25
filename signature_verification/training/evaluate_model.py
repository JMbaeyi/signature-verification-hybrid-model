"""
Standalone evaluation script.

Generates visualization plots and Grad-CAM heatmaps from a trained model.

Usage:
    python training/evaluate_model.py --model models/best_model.pth --manifest data/manifests/combined_manifest.csv
"""

import os
import sys
import json
import argparse
import numpy as np
import torch
import torch.nn as nn
from torch.amp import autocast
from pathlib import Path
from tqdm import tqdm

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns

from PIL import Image
import cv2

# Paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / 'src'
sys.path.insert(0, str(SRC_DIR))
sys.path.insert(0, str(PROJECT_ROOT / 'training'))

from models.heads import ClassificationHead
from models.cnn_backbones import SimpleCNN, get_resnet18_backbone

class BaselineModel(nn.Module):
    """Combines a backbone and a head exactly as done in training."""
    def __init__(self, backbone, head):
        super(BaselineModel, self).__init__()
        self.backbone = backbone
        self.head = head

    def forward(self, x):
        features = self.backbone(x)
        output = self.head(features)
        return output
from models.hybrid_rnn import HybridCNNRNN
from dataset_loader import get_loaders

from sklearn.metrics import (roc_curve, auc, confusion_matrix,
                             precision_score, recall_score, f1_score,
                             accuracy_score, roc_auc_score)


# ---------------------------------------------------------------------------
# Plotting Functions
# ---------------------------------------------------------------------------

def plot_training_curves(log_path, output_dir):
    """Plot training/validation loss and accuracy curves from the training log CSV."""
    import pandas as pd
    try:
        df = pd.read_csv(log_path)
    except Exception as e:
        print(f"Cannot read training log: {e}")
        return

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # Loss curves
    axes[0].plot(df['epoch'], df['train_loss'], 'b-', label='Train Loss', linewidth=2)
    axes[0].plot(df['epoch'], df['val_loss'], 'r-', label='Val Loss', linewidth=2)
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('Loss')
    axes[0].set_title('Training & Validation Loss')
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    # Accuracy curves
    axes[1].plot(df['epoch'], df['train_acc'], 'b-', label='Train Accuracy', linewidth=2)
    axes[1].plot(df['epoch'], df['val_acc'], 'r-', label='Val Accuracy', linewidth=2)
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Accuracy')
    axes[1].set_title('Training & Validation Accuracy')
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    save_path = os.path.join(output_dir, 'training_curves.png')
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")


def plot_roc_curve(y_true, y_scores, output_dir):
    """Plot ROC curve with AUC."""
    fpr, tpr, _ = roc_curve(y_true, y_scores)
    roc_auc = auc(fpr, tpr)

    plt.figure(figsize=(8, 6))
    plt.plot(fpr, tpr, color='#2196F3', lw=2.5, label=f'ROC (AUC = {roc_auc:.4f})')
    plt.plot([0, 1], [0, 1], 'k--', lw=1, alpha=0.5, label='Random')
    plt.fill_between(fpr, tpr, alpha=0.1, color='#2196F3')
    plt.xlim([0.0, 1.0])
    plt.ylim([0.0, 1.05])
    plt.xlabel('False Positive Rate', fontsize=12)
    plt.ylabel('True Positive Rate', fontsize=12)
    plt.title('ROC Curve — Hybrid CNN-RNN', fontsize=14)
    plt.legend(loc='lower right', fontsize=11)
    plt.grid(alpha=0.3)

    save_path = os.path.join(output_dir, 'roc_curve.png')
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")


def plot_confusion_matrix(y_true, y_pred, output_dir):
    """Plot confusion matrix heatmap."""
    cm = confusion_matrix(y_true, y_pred)

    plt.figure(figsize=(7, 6))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=['Forged', 'Genuine'],
                yticklabels=['Forged', 'Genuine'],
                annot_kws={'size': 16})
    plt.xlabel('Predicted', fontsize=12)
    plt.ylabel('Actual', fontsize=12)
    plt.title('Confusion Matrix', fontsize=14)

    save_path = os.path.join(output_dir, 'confusion_matrix.png')
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")


def plot_eer_curve(y_true, y_scores, output_dir):
    """Plot FAR vs FRR vs threshold to show EER."""
    thresholds = np.linspace(0, 1, 200)
    fars = []
    frrs = []

    for t in thresholds:
        y_pred = (y_scores >= t).astype(int)
        forged_mask = y_true == 0
        genuine_mask = y_true == 1
        far = np.sum(y_pred[forged_mask] == 1) / max(forged_mask.sum(), 1)
        frr = np.sum(y_pred[genuine_mask] == 0) / max(genuine_mask.sum(), 1)
        fars.append(far)
        frrs.append(frr)

    fars = np.array(fars)
    frrs = np.array(frrs)

    # Find EER
    eer_idx = np.argmin(np.abs(fars - frrs))
    eer = (fars[eer_idx] + frrs[eer_idx]) / 2
    eer_threshold = thresholds[eer_idx]

    plt.figure(figsize=(8, 6))
    plt.plot(thresholds, fars, 'r-', lw=2, label='FAR')
    plt.plot(thresholds, frrs, 'b-', lw=2, label='FRR')
    plt.axvline(x=eer_threshold, color='green', linestyle='--', lw=1.5,
                label=f'EER = {eer:.4f} (t={eer_threshold:.3f})')
    plt.plot(eer_threshold, eer, 'go', markersize=10)
    plt.xlabel('Threshold', fontsize=12)
    plt.ylabel('Error Rate', fontsize=12)
    plt.title('FAR vs FRR — Equal Error Rate', fontsize=14)
    plt.legend(fontsize=11)
    plt.grid(alpha=0.3)

    save_path = os.path.join(output_dir, 'eer_curve.png')
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {save_path}")


# ---------------------------------------------------------------------------
# Grad-CAM
# ---------------------------------------------------------------------------

class GradCAMHybrid:
    """Grad-CAM for HybridCNNRNN model, targeting the CNN backbone."""

    def __init__(self, model):
        self.model = model
        self.activations = None
        self.gradients = None

        # Hook into the last conv layer of the backbone
        # ResNet18 backbone: the last layer before avgpool
        self._register_hooks()

    def _register_hooks(self):
        target_layer = None
        # Support both Baseline (ResNet) and Hybrid models
        module_to_search = self.model.backbone if hasattr(self.model, 'backbone') else self.model
        for name, module in module_to_search.named_modules():
            target_layer = module  # Keep updating to get last one

        if target_layer is not None:
            target_layer.register_forward_hook(self._forward_hook)
            target_layer.register_full_backward_hook(self._backward_hook)

    def _forward_hook(self, module, input, output):
        self.activations = output.clone().detach()

    def _backward_hook(self, module, grad_input, grad_output):
        # Gradients are a tuple, we clone the first element
        self.gradients = grad_output[0].clone().detach()

    def generate(self, input_tensor):
        """Generate Grad-CAM heatmap for the input."""
        self.model.eval()
        input_tensor.requires_grad_(True)

        output = self.model(input_tensor)
        if isinstance(output, tuple):
            logits = output[0]
        else:
            logits = output

        # Backward on the prediction
        self.model.zero_grad()
        logits.sum().backward()

        if self.activations is None or self.gradients is None:
            return np.zeros((input_tensor.shape[2], input_tensor.shape[3]))

        weights = self.gradients[0].mean(dim=(1, 2))  # (C,)
        heatmap = (weights.view(-1, 1, 1) * self.activations[0]).sum(dim=0)
        heatmap = torch.relu(heatmap)

        hmin, hmax = heatmap.min(), heatmap.max()
        if hmax - hmin > 0:
            heatmap = (heatmap - hmin) / (hmax - hmin)

        return heatmap.cpu().numpy()


def generate_gradcam_heatmaps(model, test_loader, device, output_dir, num_samples=10):
    """Generate and save Grad-CAM heatmaps for sample test images."""
    os.makedirs(output_dir, exist_ok=True)
    gradcam = GradCAMHybrid(model)

    genuine_samples = []
    forged_samples = []

    for batch in test_loader:
        images = batch['image']
        labels = batch['genuineness'].numpy().flatten()
        paths = batch['image_path']

        for i in range(len(images)):
            if labels[i] == 1 and len(genuine_samples) < 5:
                genuine_samples.append((images[i], paths[i]))
            elif labels[i] == 0 and len(forged_samples) < 5:
                forged_samples.append((images[i], paths[i]))

        if len(genuine_samples) >= 5 and len(forged_samples) >= 5:
            break

    samples = genuine_samples + forged_samples
    labels_text = ['genuine'] * len(genuine_samples) + ['forged'] * len(forged_samples)

    for i, ((img_tensor, img_path), label_text) in enumerate(zip(samples, labels_text)):
        input_tensor = img_tensor.unsqueeze(0).to(device)

        try:
            heatmap = gradcam.generate(input_tensor)
        except Exception as e:
            print(f"  Grad-CAM failed for {img_path}: {e}")
            continue

        # Get original image
        try:
            orig_img = np.array(Image.open(img_path).convert('L').resize((220, 220)))
        except Exception:
            orig_img = (img_tensor[0].cpu().numpy() * 0.5 + 0.5) * 255
            orig_img = orig_img.astype(np.uint8)

        # Resize heatmap to match image
        heatmap_resized = cv2.resize(heatmap, (220, 220))
        heatmap_colored = cv2.applyColorMap((heatmap_resized * 255).astype(np.uint8), cv2.COLORMAP_JET)

        if len(orig_img.shape) == 2:
            orig_img_bgr = cv2.cvtColor(orig_img, cv2.COLOR_GRAY2BGR)
        else:
            orig_img_bgr = orig_img

        overlay = cv2.addWeighted(orig_img_bgr, 0.6, heatmap_colored, 0.4, 0)

        # Save
        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        axes[0].imshow(orig_img, cmap='gray')
        axes[0].set_title(f'Original ({label_text})')
        axes[0].axis('off')

        axes[1].imshow(heatmap_resized, cmap='jet')
        axes[1].set_title('Grad-CAM Heatmap')
        axes[1].axis('off')

        axes[2].imshow(cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB))
        axes[2].set_title('Overlay')
        axes[2].axis('off')

        plt.suptitle(f'Sample {i + 1} — {label_text.upper()}', fontsize=13)
        plt.tight_layout()

        save_path = os.path.join(output_dir, f'gradcam_{label_text}_{i + 1}.png')
        plt.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close()
        print(f"  Saved: {save_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Evaluate trained model and generate visualizations.")
    parser.add_argument('--model', type=str, required=True, help="Path to .pt file")
    parser.add_argument('--model_type', type=str, choices=['baseline', 'hybrid_rnn'], required=True)
    parser.add_argument('--manifest', type=str, required=True)
    parser.add_argument('--batch_size', type=int, default=16)
    parser.add_argument('--img_size', type=int, default=220)
    parser.add_argument('--num_workers', type=int, default=0)
    parser.add_argument('--run_name', type=str, default='eval')
    args = parser.parse_args()

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Device: {device}")

    plots_dir = str(PROJECT_ROOT / 'results' / 'plots')
    gradcam_dir = str(PROJECT_ROOT / 'results' / 'gradcam')
    os.makedirs(plots_dir, exist_ok=True)
    os.makedirs(gradcam_dir, exist_ok=True)

    # Load model
    print(f"Loading {args.model_type} model...")
    if args.model_type == 'baseline':
        backbone = SimpleCNN(input_channels=1)
        model = BaselineModel(backbone, ClassificationHead(in_features=256)).to(device)
    else:
        backbone = get_resnet18_backbone(pretrained=False)
        model = HybridCNNRNN(backbone=backbone, rnn_type='lstm').to(device)

    checkpoint = torch.load(args.model, map_location=device)
    if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
        model.load_state_dict(checkpoint['model_state_dict'], strict=False)
    else:
        model.load_state_dict(checkpoint, strict=False)
    model.eval()

    # Load data
    _, _, test_loader, _ = get_loaders(
        args.manifest, batch_size=args.batch_size,
        img_size=args.img_size, num_workers=args.num_workers)

    # Collect predictions
    print("Running test evaluation...")
    all_labels = []
    all_scores = []

    with torch.no_grad():
        for batch in tqdm(test_loader, desc="Evaluating"):
            images = batch['image'].to(device)
            labels = batch['genuineness'].numpy().flatten()

            with autocast(device_type='cuda' if torch.cuda.is_available() else 'cpu'):
                outputs = model(images)
                logits = outputs[0] if isinstance(outputs, tuple) else outputs

            probs = torch.sigmoid(logits).cpu().numpy().flatten()
            all_labels.extend(labels)
            all_scores.extend(probs)

    all_labels = np.array(all_labels)
    all_scores = np.array(all_scores)
    all_preds = (all_scores >= 0.5).astype(int)

    # Generate plots
    print("\nGenerating visualization plots...")

    # Training curves
    log_path = str(PROJECT_ROOT / 'logs' / f'training_log_{args.run_name}.csv')
    if os.path.exists(log_path):
        plot_training_curves(log_path, plots_dir)
    else:
        print(f"  Training log not found: {log_path}")

    plot_roc_curve(all_labels, all_scores, plots_dir)
    plot_confusion_matrix(all_labels, all_preds, plots_dir)
    plot_eer_curve(all_labels, all_scores, plots_dir)

    # Grad-CAM
    print("\nGenerating Grad-CAM heatmaps...")
    generate_gradcam_heatmaps(model, test_loader, device, gradcam_dir, num_samples=10)

    print("\n✅ All visualizations generated!")
    print(f"   Plots: {plots_dir}")
    print(f"   Grad-CAM: {gradcam_dir}")


if __name__ == '__main__':
    main()
