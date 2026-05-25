"""
Model Loader with singleton pattern.

Loads the trained HybridCNNRNN model once at startup and keeps it in memory.
Uses GPU if available. Supports loading the new best_model.pth format.
"""

import torch
import torch.nn as nn
from pathlib import Path
import sys
import glob
import warnings
from typing import Optional, Any

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from models.cnn_backbones import SimpleCNN, get_resnet18_backbone
from models.heads import ClassificationHead
from models.hybrid_rnn import HybridCNNRNN, HybridCNNTransformer
from models.siamese import SiameseNetwork

# ---------------------------------------------------------------------------
# Singleton Model Cache
# ---------------------------------------------------------------------------

_model_cache = {}
_device = None


def get_device():
    """Get the inference device (cached)."""
    global _device
    if _device is None:
        if torch.cuda.is_available():
            _device = torch.device('cuda')
            print(f"[ModelLoader] Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            _device = torch.device('cpu')
            warnings.warn("[ModelLoader] CUDA not available — using CPU for inference")
    return _device


def _find_checkpoint(model_key: str) -> Optional[str]:
    """
    Search for the best checkpoint for a model type.

    Priority:
    1. models/best_model.pth (new trained model)
    2. models/best_model_<key>.pth
    3. experiments/checkpoints/<key>/best_model.pt
    4. experiments/checkpoints/<key>/checkpoint_epoch_*.pt (latest)
    """
    project_root = Path(__file__).parent.parent

    # Priority 1: New trained best model
    new_best = project_root / 'models' / 'best_model.pth'
    if new_best.exists():
        return str(new_best)

    # Priority 2: Kaggle checkpoints inside models folder
    kaggle_dir = project_root / 'models' / 'checkpoints' / model_key
    if kaggle_dir.exists():
        best_pt = kaggle_dir / 'best_model.pt'
        if best_pt.exists():
            return str(best_pt)
        # Check latest epoch if best_model doesn't exist
        matches = sorted(glob.glob(str(kaggle_dir / 'checkpoint_epoch_*.pt')))
        if matches:
            return matches[-1]

    # Priority 3: Run-specific best model
    run_best = project_root / 'models' / f'best_model_{model_key}.pth'
    if run_best.exists():
        return str(run_best)

    # Priority 3: Legacy checkpoint location
    ckpt_dir = project_root / 'experiments' / 'checkpoints' / model_key
    if ckpt_dir.exists():
        best_pt = ckpt_dir / 'best_model.pt'
        if best_pt.exists():
            return str(best_pt)

        # Priority 4: Latest epoch checkpoint
        matches = sorted(glob.glob(str(ckpt_dir / 'checkpoint_epoch_*.pt')))
        if matches:
            return matches[-1]

    return None


def load_model_by_type(model_type: str, device: Any = None) -> Optional[nn.Module]:
    """
    Load model with singleton caching.

    Args:
        model_type: Type of model to load
        device: Device string (if None, auto-detected)

    Returns:
        Loaded model in eval mode, or None if loading fails
    """
    # Use cached model if available
    if model_type in _model_cache:
        return _model_cache[model_type]

    if device is None:
        device = get_device()
    elif isinstance(device, str):
        device = torch.device(device)

    mapping = {
        'Baseline CNN': 'baseline',
        'Hybrid RNN': 'hybrid_rnn',
    }

    selected = mapping.get(model_type, 'baseline')

    try:
        if selected == 'baseline':
            backbone = SimpleCNN(input_channels=1)
            model = nn.Sequential(backbone, ClassificationHead(in_features=256))
        elif selected == 'hybrid_rnn':
            backbone = get_resnet18_backbone(pretrained=False)
            model = HybridCNNRNN(backbone)
        elif selected == 'hybrid_transformer':
            backbone = get_resnet18_backbone(pretrained=False)
            model = HybridCNNTransformer(backbone)
        elif selected == 'siamese':
            backbone = get_resnet18_backbone(pretrained=False)
            model = SiameseNetwork(backbone, embedding_dim=256)
        else:
            backbone = SimpleCNN(input_channels=1)
            model = nn.Sequential(backbone, ClassificationHead(in_features=256))

        model = model.to(device)

        # Load checkpoint
        ckpt_path = _find_checkpoint(selected)

        if ckpt_path:
            print(f"[ModelLoader] Loading checkpoint: {ckpt_path}")
            try:
                checkpoint = torch.load(ckpt_path, map_location=device)
                state_dict = None

                if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
                    state_dict = checkpoint['model_state_dict']
                elif isinstance(checkpoint, dict) and all(isinstance(v, torch.Tensor) for v in checkpoint.values()):
                    state_dict = checkpoint

                if state_dict is not None:
                    # Key remapping for baseline model
                    new_state = {}
                    for k, v in state_dict.items():
                        new_k = k
                        if k.startswith('backbone.'):
                            if selected == 'baseline':
                                new_k = '0.' + k[len('backbone.'):]
                        elif k.startswith('head.'):
                            if selected == 'baseline':
                                new_k = '1.' + k[len('head.'):]
                        new_state[new_k] = v

                    model.load_state_dict(new_state, strict=False)
                    print(f"[ModelLoader] Checkpoint loaded successfully")
            except Exception as e:
                print(f"[ModelLoader] Warning: Error loading checkpoint: {e}")
        else:
            print(f"[ModelLoader] No checkpoint found for {model_type} — using random weights")

        model.eval()

        # Cache the model
        _model_cache[model_type] = model
        print(f"[ModelLoader] Model '{model_type}' cached in memory")

        return model
    except Exception as e:
        print(f"[ModelLoader] Error loading model {model_type}: {e}")
        return None


def preload_default_model():
    """Preload the default model at startup for fast first inference."""
    print("[ModelLoader] Preloading Hybrid RNN model...")
    model = load_model_by_type('Hybrid RNN')
    if model is not None:
        print("[ModelLoader] Hybrid RNN model ready for inference")
    return model
