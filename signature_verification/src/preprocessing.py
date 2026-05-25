import numpy as np
import cv2
import torch
from torchvision import transforms

def denoise_image(image: np.ndarray):
    """Applies Gaussian blur for denoising."""
    return cv2.GaussianBlur(image, (5, 5), 0)

def binarize_image(image: np.ndarray):
    """Applies adaptive thresholding to binarize the image."""
    return cv2.adaptiveThreshold(
        image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )

class ResizeWithPadding:
    """
    A transform to resize an image to a target size while maintaining aspect ratio by padding.
    """
    def __init__(self, output_size, fill=0):
        assert isinstance(output_size, (int, tuple))
        if isinstance(output_size, int):
            self.output_size = (output_size, output_size)
        else:
            assert len(output_size) == 2
            self.output_size = output_size
        self.fill = fill

    def __call__(self, img):
        h, w = img.height, img.width
        th, tw = self.output_size
        ratio = min(tw / w, th / h)
        new_w, new_h = int(w * ratio), int(h * ratio)
        
        img = transforms.functional.resize(img, (new_h, new_w))

        pad_w = tw - new_w
        pad_h = th - new_h
        
        padding = (pad_w // 2, pad_h // 2, pad_w - (pad_w // 2), pad_h - (pad_h // 2))
        return transforms.functional.pad(img, padding, self.fill, 'constant')

def skeletonize_image(image: np.ndarray):
    """
    Applies morphological skeletonization.
    Note: This can be slow and might need careful tuning.
    """
    # Skeletonization requires a binary image (0 or 255)
    _, img = cv2.threshold(image, 127, 255, cv2.THRESH_BINARY)
    skeleton = np.zeros(img.shape, np.uint8)
    element = cv2.getStructuringElement(cv2.MORPH_CROSS, (3,3))
    
    while True:
        eroded = cv2.erode(img, element)
        temp = cv2.dilate(eroded, element)
        temp = cv2.subtract(img, temp)
        skeleton = cv2.bitwise_or(skeleton, temp)
        img = eroded.copy()
        if cv2.countNonZero(img) == 0:
            break
            
    return skeleton

# Example of a preprocessing pipeline
def get_preprocessing_pipeline(output_size=(224, 224), use_skeleton=False):
    """
    Create preprocessing pipeline for signature images.
    
    Args:
        output_size: Target output size (height, width)
        use_skeleton: Whether to apply skeletonization
        
    Returns:
        Composed transforms pipeline
    """
    pipeline_steps = []
    
    # Resize with padding
    pipeline_steps.append(ResizeWithPadding(output_size))
    
    if use_skeleton:
        # Apply skeletonization (PIL to numpy to PIL)
        def apply_skeleton(img):
            img_np = np.array(img)
            return transforms.ToPILImage()(skeletonize_image(img_np))
        pipeline_steps.append(transforms.Lambda(apply_skeleton))
    
    # Standard preprocessing
    pipeline_steps.extend([
        transforms.ToTensor(),  # Converts to [C, H, W] and scales to [0, 1]
        transforms.Normalize(mean=[0.5], std=[0.5])  # Normalize for grayscale
    ])
    
    return transforms.Compose(pipeline_steps)


# Example of an augmentation pipeline to be applied during training
def get_augmentation_pipeline(output_size=(224, 224)):
    """
    Create augmentation pipeline for training.
    
    Args:
        output_size: Target output size
        
    Returns:
        Composed transforms pipeline
    """
    return transforms.Compose([
        ResizeWithPadding(output_size),
        transforms.RandomAffine(degrees=10, translate=(0.1, 0.1), scale=(0.9, 1.1)),
        transforms.RandomRotation(degrees=5),
        transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 2.0)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5], std=[0.5]),
    ])
