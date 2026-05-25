import torch
import torch.nn as nn
from torchvision import models

class SimpleCNN(nn.Module):
    """
    A simple custom CNN for feature extraction.
    """
    def __init__(self, input_channels=1):
        super(SimpleCNN, self).__init__()
        self.block1 = self._create_block(input_channels, 32)
        self.block2 = self._create_block(32, 64)
        self.block3 = self._create_block(64, 128)
        self.block4 = self._create_block(128, 256)

    def _create_block(self, in_channels, out_channels):
        return nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2)
        )

    def forward(self, x):
        x = self.block1(x)
        x = self.block2(x)
        x = self.block3(x)
        x = self.block4(x)
        return x # Output is a feature map, e.g., (batch, 256, 14, 14) for a 224x224 input

def get_resnet18_backbone(pretrained=True):
    """
    Returns a ResNet-18 backbone, modified for single-channel (grayscale) input.
    """
    resnet = models.resnet18(pretrained=pretrained)
    
    # Modify the first convolutional layer to accept 1 channel instead of 3
    # We average the weights of the original 3 channels
    original_weights = resnet.conv1.weight.data
    new_weights = original_weights.mean(dim=1, keepdim=True)
    resnet.conv1 = nn.Conv2d(1, 64, kernel_size=7, stride=2, padding=3, bias=False)
    resnet.conv1.weight.data = new_weights
    
    # Remove the final fully connected layer and avgpool
    return nn.Sequential(*list(resnet.children())[:-2])
