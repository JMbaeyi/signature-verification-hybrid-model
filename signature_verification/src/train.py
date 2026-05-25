import pandas as pd
import argparse
import os
import json
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torch.optim.lr_scheduler import ReduceLROnPlateau, StepLR
from torch.utils.tensorboard import SummaryWriter
import yaml
from pathlib import Path
from tqdm import tqdm

from datasets import SignatureDataset, SiameseDataset, TripletDataset
from preprocessing import get_preprocessing_pipeline
from models.cnn_backbones import SimpleCNN, get_resnet18_backbone
from models.heads import ClassificationHead, MetricHead
from models.hybrid_rnn import HybridCNNRNN, HybridCNNTransformer
from models.siamese import SiameseNetwork, TripletNetwork, ContrastiveLoss, TripletLoss
from utils import set_seed, create_writer_disjoint_splits
from export_onnx import export_onnx as export_onnx_fn, validate_onnx as validate_onnx_fn

class BaselineModel(nn.Module):
    """Combines a backbone and a head."""
    def __init__(self, backbone, head):
        super(BaselineModel, self).__init__()
        self.backbone = backbone
        self.head = head

    def forward(self, x):
        features = self.backbone(x)
        output = self.head(features)
        return output


class EarlyStopping:
    """Early stopping to prevent overfitting."""
    
    def __init__(self, patience=7, verbose=False, delta=0.0, path='checkpoint.pt'):
        self.patience = patience
        self.verbose = verbose
        self.counter = 0
        self.best_score = None
        self.early_stop = False
        self.delta = delta
        self.path = path
        
    def __call__(self, val_loss, model):
        score = -val_loss
        
        if self.best_score is None:
            self.best_score = score
            self.save_checkpoint(model)
        elif score < self.best_score + self.delta:
            self.counter += 1
            if self.verbose:
                print(f"EarlyStopping counter: {self.counter}/{self.patience}")
            if self.counter >= self.patience:
                self.early_stop = True
        else:
            self.best_score = score
            self.save_checkpoint(model)
            self.counter = 0
            
    def save_checkpoint(self, model):
        """Save model checkpoint."""
        torch.save(model.state_dict(), self.path)


def train_one_epoch(model, dataloader, criterion, optimizer, device, model_type='baseline'):
    """Train for one epoch."""
    model.train()
    running_loss = 0.0
    correct_predictions = 0
    total_samples = 0

    pbar = tqdm(dataloader, desc="Training", leave=False)
    for batch in pbar:
        optimizer.zero_grad()
        
        if model_type == 'siamese':
            inputs1, inputs2, labels = batch['image1'].to(device), batch['image2'].to(device), batch['pair_label'].to(device)
            embeddings1, embeddings2 = model(inputs1, inputs2)
            loss = criterion(embeddings1, embeddings2, labels)
            batch_size = inputs1.size(0)
        
        elif model_type == 'triplet':
            anchor, pos, neg = batch['anchor'].to(device), batch['positive'].to(device), batch['negative'].to(device)
            anchor_emb, pos_emb, neg_emb = model(anchor, pos, neg)
            loss = criterion(anchor_emb, pos_emb, neg_emb)
            batch_size = anchor.size(0)

        else: # Classification models
            inputs, labels = batch['image'].to(device), batch['genuineness'].to(device).unsqueeze(1)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            
            preds = torch.sigmoid(outputs) > 0.5
            correct_predictions += (preds == labels).sum().item()
            batch_size = inputs.size(0)

        loss.backward()
        optimizer.step()
        
        running_loss += loss.item() * batch_size
        total_samples += batch_size
        
        pbar.set_postfix({'loss': running_loss / total_samples})

    epoch_loss = running_loss / total_samples
    epoch_acc = correct_predictions / total_samples if model_type not in ['siamese', 'triplet'] else 0.0
    return epoch_loss, epoch_acc


def validate(model, dataloader, criterion, device, model_type='baseline'):
    """Validate model."""
    model.eval()
    running_loss = 0.0
    correct_predictions = 0
    total_samples = 0

    with torch.no_grad():
        pbar = tqdm(dataloader, desc="Validating", leave=False)
        for batch in pbar:
            if model_type == 'siamese':
                inputs1, inputs2, labels = batch['image1'].to(device), batch['image2'].to(device), batch['pair_label'].to(device)
                embeddings1, embeddings2 = model(inputs1, inputs2)
                loss = criterion(embeddings1, embeddings2, labels)
                batch_size = inputs1.size(0)

            elif model_type == 'triplet':
                anchor, pos, neg = batch['anchor'].to(device), batch['positive'].to(device), batch['negative'].to(device)
                anchor_emb, pos_emb, neg_emb = model(anchor, pos, neg)
                loss = criterion(anchor_emb, pos_emb, neg_emb)
                batch_size = anchor.size(0)

            else: # Classification models
                inputs, labels = batch['image'].to(device), batch['genuineness'].to(device).unsqueeze(1)
                outputs = model(inputs)
                loss = criterion(outputs, labels)
                
                preds = torch.sigmoid(outputs) > 0.5
                correct_predictions += (preds == labels).sum().item()
                batch_size = inputs.size(0)
            
            running_loss += loss.item() * batch_size
            total_samples += batch_size
            pbar.set_postfix({'loss': running_loss / total_samples})

    epoch_loss = running_loss / total_samples
    epoch_acc = correct_predictions / total_samples if model_type not in ['siamese', 'triplet'] else 0.0
    return epoch_loss, epoch_acc


def load_config(config_path):
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def save_checkpoint(model, optimizer, epoch, path):
    """Save model checkpoint."""
    checkpoint = {
        'epoch': epoch,
        'model_state_dict': model.state_dict(),
        'optimizer_state_dict': optimizer.state_dict(),
    }
    torch.save(checkpoint, path)


def load_checkpoint(model, optimizer, path, device):
    """Load model checkpoint."""
    checkpoint = torch.load(path, map_location=device)
    model.load_state_dict(checkpoint['model_state_dict'])
    optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
    epoch = checkpoint['epoch']
    return epoch


def main(args):
    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # Load config if provided
    if args.config:
        print(f"Loading config from {args.config}")
        with open(args.config, 'r') as f:
            config = yaml.safe_load(f)
        # Override command-line args with config
        for key, value in config.items():
            setattr(args, key, value)

    # Create output directory
    Path(args.checkpoint_dir).mkdir(parents=True, exist_ok=True)
    writer = SummaryWriter(args.tensorboard_dir)

    # --- Data Loading ---
    full_manifest = pd.read_csv(args.manifest_path)
    if 'split' not in full_manifest.columns:
        print("Creating writer-disjoint splits...")
        full_manifest = create_writer_disjoint_splits(full_manifest)

    train_df = full_manifest[full_manifest['split'] == 'train']
    val_df = full_manifest[full_manifest['split'] == 'val']
    
    preprocess_pipeline = get_preprocessing_pipeline()
    
    model_type = args.model_type
    
    # Select dataset based on model type
    if model_type == 'siamese':
        DatasetClass = SiameseDataset
    elif model_type == 'triplet':
        DatasetClass = TripletDataset
    else:
        DatasetClass = SignatureDataset

    train_dataset = DatasetClass(csv_file=args.manifest_path, root_dir=args.image_dir, 
                                 transform=preprocess_pipeline, manifest_df=train_df)
    val_dataset = DatasetClass(csv_file=args.manifest_path, root_dir=args.image_dir, 
                               transform=preprocess_pipeline, manifest_df=val_df)

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, 
                             num_workers=args.num_workers, pin_memory=True)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False, 
                           num_workers=args.num_workers, pin_memory=True)

    print(f"Train samples: {len(train_dataset)}, Val samples: {len(val_dataset)}")

    # --- Model Selection ---
    if model_type == 'baseline':
        backbone = SimpleCNN(input_channels=1)
        model = BaselineModel(backbone, ClassificationHead(in_features=256)).to(device)
        criterion = nn.BCEWithLogitsLoss()
    
    elif model_type == 'resnet':
        backbone = get_resnet18_backbone(pretrained=True)
        model = BaselineModel(backbone, ClassificationHead(in_features=512)).to(device)
        criterion = nn.BCEWithLogitsLoss()
    
    elif model_type == 'hybrid_rnn':
        backbone = get_resnet18_backbone(pretrained=True)
        model = HybridCNNRNN(backbone).to(device)
        criterion = nn.BCEWithLogitsLoss()
    
    elif model_type == 'hybrid_transformer':
        backbone = get_resnet18_backbone(pretrained=True)
        model = HybridCNNTransformer(backbone).to(device)
        criterion = nn.BCEWithLogitsLoss()
    
    elif model_type == 'siamese':
        backbone = get_resnet18_backbone(pretrained=True)
        model = SiameseNetwork(backbone, embedding_dim=256).to(device)
        criterion = ContrastiveLoss(margin=1.0)
    
    elif model_type == 'triplet':
        backbone = get_resnet18_backbone(pretrained=True)
        model = TripletNetwork(backbone, embedding_dim=256).to(device)
        criterion = TripletLoss(margin=1.0)
    
    else:
        raise ValueError(f"Unknown model type: {model_type}")

    # --- Optimizer, Scheduler, and Early Stopping ---
    optimizer = optim.Adam(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    
    if args.scheduler == 'step':
        scheduler = StepLR(optimizer, step_size=args.step_size, gamma=0.1)
    elif args.scheduler == 'plateau':
        scheduler = ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=5)
    else:
        scheduler = None
    
    early_stopping = EarlyStopping(patience=args.early_stopping_patience, verbose=True, 
                                   path=os.path.join(args.checkpoint_dir, 'best_model.pt'))
    
    print(f"--- Starting Training: {model_type} ---")
    print(f"Total parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    start_epoch = 0
    if args.resume and os.path.exists(args.resume):
        print(f"Resuming from checkpoint: {args.resume}")
        start_epoch = load_checkpoint(model, optimizer, args.resume, device)
    
    for epoch in range(start_epoch, args.epochs):
        train_loss, train_acc = train_one_epoch(model, train_loader, criterion, optimizer, device, model_type)
        val_loss, val_acc = validate(model, val_loader, criterion, device, model_type)

        print(f"Epoch {epoch+1}/{args.epochs} | Train Loss: {train_loss:.4f}, Train Acc: {train_acc:.4f} | Val Loss: {val_loss:.4f}, Val Acc: {val_acc:.4f}")
        
        writer.add_scalar('Loss/train', train_loss, epoch)
        writer.add_scalar('Loss/val', val_loss, epoch)
        if model_type not in ['siamese', 'triplet']:
            writer.add_scalar('Accuracy/train', train_acc, epoch)
            writer.add_scalar('Accuracy/val', val_acc, epoch)
        
        if scheduler:
            if isinstance(scheduler, ReduceLROnPlateau):
                scheduler.step(val_loss)
            else:
                scheduler.step()
        
        early_stopping(val_loss, model)
        if args.checkpoint_dir:
            save_checkpoint(model, optimizer, epoch+1, os.path.join(args.checkpoint_dir, f'checkpoint_epoch_{epoch+1}.pt'))
        
        if early_stopping.early_stop:
            print(f"Early stopping at epoch {epoch+1}")
            break
              
    print("--- Training Finished ---")
    # Optional: export trained model to ONNX for deployment/serving
    if getattr(args, 'export_onnx', False):
        out_path = getattr(args, 'onnx_out', os.path.join('experiments', 'onnx', f"{args.model_type}.onnx"))
        opset = getattr(args, 'onnx_opset', 12)
        try:
            print(f"Exporting trained model to ONNX: {out_path} (opset={opset})")
            export_onnx_fn(model, out_path, input_size=(1, 1, 224, 224), opset=opset)
            # Validate with onnxruntime if available
            validate_onnx_fn(out_path)
        except Exception as e:
            print(f"ONNX export/validation failed: {e}")
    writer.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Train signature verification model.")
    parser.add_argument('--config', type=str, default=None, help='Path to a YAML config file to override args.')
    
    # Arguments that can be overridden by config
    parser.add_argument('--manifest_path', type=str, default='data/manifests/synthetic_manifest.csv')
    parser.add_argument('--image_dir', type=str, default='data/raw/synthetic_dataset')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch_size', type=int, default=32)
    parser.add_argument('--lr', type=float, default=1e-4)
    parser.add_argument('--weight_decay', type=float, default=1e-5)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--num_workers', type=int, default=0)
    parser.add_argument('--model_type', type=str, default='baseline', 
                       choices=['baseline', 'resnet', 'hybrid_rnn', 'hybrid_transformer', 'siamese', 'triplet'])
    parser.add_argument('--checkpoint_dir', type=str, default='experiments/checkpoints/default')
    parser.add_argument('--tensorboard_dir', type=str, default='experiments/runs/default')
    parser.add_argument('--scheduler', type=str, default='plateau', choices=['step', 'plateau', 'none'])
    parser.add_argument('--step_size', type=int, default=10)
    parser.add_argument('--early_stopping_patience', type=int, default=10)
    parser.add_argument('--resume', type=str, default=None, help='Path to checkpoint to resume training.')
    parser.add_argument('--export_onnx', action='store_true', help='If set, export the trained model to ONNX after training.')
    parser.add_argument('--onnx_out', type=str, default=None, help='Output path for ONNX export (default: experiments/onnx/<model_type>.onnx)')
    parser.add_argument('--onnx_opset', type=int, default=12, help='ONNX opset version to use when exporting.')
    
    args = parser.parse_args()
    main(args)
