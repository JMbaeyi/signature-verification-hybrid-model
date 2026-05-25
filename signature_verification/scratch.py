import torch
import numpy as np
from PIL import Image
from pathlib import Path
import sys

# Setup path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from models.hybrid_rnn import HybridCNNRNN
from models.cnn_backbones import get_resnet18_backbone
from gradcam import generate_gradcam_base64

try:
    print("Testing HybridCNNRNN...")
    backbone = get_resnet18_backbone()
    model = HybridCNNRNN(backbone)
    model.eval()
    
    input_tensor = torch.randn(1, 1, 220, 220)
    original_image_np = np.zeros((220, 220), dtype=np.uint8)
    
    res = generate_gradcam_base64(model, input_tensor, original_image_np)
    if res:
        print("Success: Generated base64 string of length", len(res))
    else:
        print("Failed to generate Grad-CAM (returned empty string)")
except Exception as e:
    import traceback
    traceback.print_exc()
