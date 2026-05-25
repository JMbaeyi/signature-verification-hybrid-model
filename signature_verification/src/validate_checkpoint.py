import torch
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from models.cnn_backbones import SimpleCNN
from models.heads import ClassificationHead

ckpt = Path(__file__).resolve().parents[1] / 'experiments' / 'checkpoints' / 'test' / 'best_model.pt'
print('Checking checkpoint at', ckpt)
data = torch.load(ckpt, map_location='cpu')
print('Loaded type:', type(data))
if isinstance(data, dict):
    print('Keys:', list(data.keys()))
else:
    print('Checkpoint is not a dict; likely a state_dict')

# Build baseline model
backbone = SimpleCNN(input_channels=1)
model = torch.nn.Sequential(backbone, ClassificationHead(in_features=256))

try:
    if isinstance(data, dict) and 'model_state_dict' in data:
        state_dict = data['model_state_dict']
    elif isinstance(data, dict) and all(isinstance(v, torch.Tensor) for v in data.values()):
        state_dict = data
    else:
        state_dict = None

    if state_dict is not None:
        # Remap backbone/head keys to sequential module indices if needed
        remapped = {}
        for k, v in state_dict.items():
            new_k = k
            if k.startswith('backbone.'):
                new_k = '0.' + k[len('backbone.'):]
            elif k.startswith('head.'):
                new_k = '1.' + k[len('head.'):]
            remapped[new_k] = v

        try:
            model.load_state_dict(remapped, strict=False)
            print('Loaded (remapped) state_dict into model (strict=False)')
        except Exception as e:
            print('Failed to load remapped state_dict:', e)
            try:
                model.load_state_dict(state_dict, strict=False)
                print('Loaded original state_dict into model (strict=False)')
            except Exception as e2:
                print('Could not load checkpoint directly:', e2)
    else:
        try:
            model.load_state_dict(data)
            print('Loaded checkpoint as state_dict')
        except Exception as e:
            print('Could not load checkpoint directly:', e)

except Exception as e:
    print('Error while loading:', e)

model.eval()
with torch.no_grad():
    sample = torch.randn(1,1,224,224)
    out = model(sample)
    print('Forward output type:', type(out))
    if isinstance(out, tuple):
        print('Output tuple lengths/shapes:', [o.shape for o in out])
    else:
        try:
            print('Output shape:', out.shape)
            print('Output sample:', out.flatten()[:5])
        except Exception as e:
            print('Could not print output shapes:', e)
