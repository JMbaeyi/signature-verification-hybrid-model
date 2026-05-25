import argparse
import torch
import os
import numpy as np

from pathlib import Path

from models.cnn_backbones import SimpleCNN, get_resnet18_backbone
from models.heads import ClassificationHead
from models.hybrid_rnn import HybridCNNRNN, HybridCNNTransformer
from models.siamese import SiameseNetwork


def build_model(model_type: str, device: str = 'cpu'):
    if model_type == 'baseline':
        backbone = SimpleCNN(input_channels=1)
        model = torch.nn.Sequential(backbone, ClassificationHead(in_features=256))

    elif model_type == 'hybrid_rnn':
        backbone = get_resnet18_backbone(pretrained=False)
        model = HybridCNNRNN(backbone)

    elif model_type == 'hybrid_transformer':
        backbone = get_resnet18_backbone(pretrained=False)
        model = HybridCNNTransformer(backbone)

    elif model_type == 'siamese':
        backbone = get_resnet18_backbone(pretrained=False)
        model = SiameseNetwork(backbone, embedding_dim=256)

    else:
        raise ValueError(f"Unknown model_type: {model_type}")

    return model.to(device)


def try_load_checkpoint(model, ckpt_path: str, device: str = 'cpu'):
    if not ckpt_path:
        return model
    if not os.path.exists(ckpt_path):
        print(f"Checkpoint {ckpt_path} not found — exporting untrained model.")
        return model

    checkpoint = torch.load(ckpt_path, map_location=device)
    try:
        if isinstance(checkpoint, dict) and 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
        elif isinstance(checkpoint, dict) and all(isinstance(v, torch.Tensor) for v in checkpoint.values()):
            model.load_state_dict(checkpoint)
        else:
            model.load_state_dict(checkpoint)
        print(f"Loaded checkpoint from {ckpt_path}")
    except Exception as e:
        print(f"Warning: failed to load checkpoint cleanly: {e}\nExporting model as-is.")

    return model


def export_onnx(model, out_path: str, input_size=(1, 1, 224, 224), opset=12):
    model.eval()
    dummy = torch.randn(*input_size, device=next(model.parameters()).device)

    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    torch.onnx.export(
        model,
        dummy,
        out_path,
        export_params=True,
        opset_version=opset,
        do_constant_folding=True,
        input_names=['input'],
        output_names=['output'],
        dynamic_axes={
            'input': {0: 'batch', 2: 'height', 3: 'width'},
            'output': {0: 'batch'}
        }
    )
    print(f"Exported ONNX model to {out_path}")


def validate_onnx(out_path: str):
    try:
        import onnxruntime as ort
    except Exception:
        print("onnxruntime is not installed — skipping ONNX validation.")
        return

    sess = ort.InferenceSession(out_path)
    input_name = sess.get_inputs()[0].name
    shape = sess.get_inputs()[0].shape
    # Create a dummy numpy input, replacing dynamic dims with 1
    sample = np.random.randn(*(dim if isinstance(dim, int) else 1 for dim in shape)).astype(np.float32)
    outputs = sess.run(None, {input_name: sample})
    print(f"ONNX Runtime inference successful. Output shapes: {[o.shape for o in outputs]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model_type', type=str, default='baseline', choices=['baseline', 'hybrid_rnn', 'hybrid_transformer', 'siamese'])
    parser.add_argument('--checkpoint', type=str, default=None, help='Path to a checkpoint (optional)')
    parser.add_argument('--out', type=str, default='experiments/onnx/model.onnx')
    parser.add_argument('--device', type=str, default='cpu')
    parser.add_argument('--opset', type=int, default=12)
    args = parser.parse_args()

    device = args.device
    model = build_model(args.model_type, device=device)
    model = try_load_checkpoint(model, args.checkpoint, device=device)

    export_onnx(model, args.out, input_size=(1, 1, 224, 224), opset=args.opset)
    validate_onnx(args.out)


if __name__ == '__main__':
    main()
