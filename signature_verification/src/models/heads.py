import torch
import torch.nn as nn
import torch.nn.functional as F

class ClassificationHead(nn.Module):
    """
    A head for binary classification.
    Takes a feature map, pools it, and applies a linear layer.
    """
    def __init__(self, in_features, hidden_dim=512):
        super(ClassificationHead, self).__init__()
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.flatten = nn.Flatten()
        self.fc1 = nn.Linear(in_features, hidden_dim)
        self.dropout = nn.Dropout(0.5)
        self.fc2 = nn.Linear(hidden_dim, 1)

    def forward(self, x):
        x = self.pool(x)
        x = self.flatten(x)
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.fc2(x)
        return x

class MetricHead(nn.Module):
    """
    A head for metric learning.
    Takes a feature map and projects it into an embedding space.
    """
    def __init__(self, in_features, embedding_dim=256, normalize=True):
        super(MetricHead, self).__init__()
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.flatten = nn.Flatten()
        self.fc = nn.Linear(in_features, embedding_dim)
        self.normalize = normalize

    def forward(self, x):
        x = self.pool(x)
        x = self.flatten(x)
        embedding = self.fc(x)
        
        if self.normalize:
            embedding = F.normalize(embedding, p=2, dim=1)
            
        return embedding
