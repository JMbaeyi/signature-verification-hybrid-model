import yaml
from pathlib import Path
from typing import Dict, Any, List

CONFIG_DIR = Path(__file__).parent.parent / 'configs'

def get_config_paths() -> Dict[str, Path]:
    """Returns a dictionary mapping model names to their config file paths."""
    return {
        'Baseline CNN': CONFIG_DIR / 'baseline.yaml',
        'Hybrid RNN': CONFIG_DIR / 'hybrid_rnn.yaml',
    }

def load_config(model_type: str) -> Dict[str, Any]:
    """
    Load the YAML configuration file for a given model type.
    
    Args:
        model_type: Name of the model
    
    Returns:
        Configuration dictionary
    """
    config_paths = get_config_paths()
    path = config_paths.get(model_type)
    
    if path and path.exists():
        with open(path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    else:
        return {}

def get_all_model_configs() -> Dict[str, Dict[str, Any]]:
    """Load all model configurations."""
    configs = {}
    for model_name, path in get_config_paths().items():
        if path.exists():
            with open(path, 'r') as f:
                configs[model_name] = yaml.safe_load(f)
    return configs

def get_model_info(model_type: str) -> Dict[str, Any]:
    """
    Get detailed information about a model for the API.
    
    Args:
        model_type: Name of the model
    
    Returns:
        Model information dictionary
    """
    config = load_config(model_type)
    if not config:
        return {}
    
    inference_config = config.get('inference', {})
    
    descriptions = {
        'Baseline CNN': 'Simple CNN baseline model for signature verification',
        'Hybrid RNN': 'Hybrid CNN-RNN model combining spatial and temporal features'
    }
    
    architectures = {
        'Baseline CNN': 'SimpleCNN + ClassificationHead',
        'Hybrid RNN': 'ResNet18 + RNN'
    }
    
    return {
        'name': model_type,
        'description': descriptions.get(model_type, ''),
        'input_size': inference_config.get('image_size', [224, 224]),
        'architecture': architectures.get(model_type, ''),
        'default_threshold': float(inference_config.get('default_threshold', 0.75)),
        'supported_formats': ['png', 'jpg', 'jpeg', 'bmp']
    }

def get_inference_settings(model_type: str) -> Dict[str, Any]:
    """
    Load just the 'inference' section of a model's configuration.
    
    Args:
        model_type: Name of the model
    
    Returns:
        Inference settings dictionary
    """
    config = load_config(model_type)
    return config.get('inference', {})
