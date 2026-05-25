import torch
import torch.nn as nn
import torch.nn.functional as F

class SiameseNetwork(nn.Module):
    """
    Siamese Network for signature verification using metric learning.
    
    The network takes pairs of signature images and learns embeddings such that
    genuine pairs are close and forged pairs are far apart.
    
    Args:
        backbone: CNN backbone model for feature extraction
        embedding_dim: Dimension of the embedding space (default: 256)
        dropout: Dropout rate (default: 0.3)
    """
    def __init__(self, backbone, embedding_dim=256, dropout=0.3):
        super(SiameseNetwork, self).__init__()
        self.backbone = backbone
        self.embedding_dim = embedding_dim
        
        # Adaptive pooling to get fixed feature map size
        self.adaptive_pool = nn.AdaptiveAvgPool2d((1, 1))
        
        # Embedding head
        # We do not know backbone output channels reliably here (ResNet uses 512,
        # SimpleCNN uses 256). Create embedding_head lazily on first forward
        # when we can inspect the backbone output channels.
        self.embedding_head = None
        self._embedding_dropout = dropout
        self._embedding_dim = embedding_dim
        
        # L2 normalization layer
        self.norm = nn.functional.normalize
        
    def forward_one(self, x):
        """
        Forward pass through one signature image.
        
        Args:
            x: Input tensor of shape (batch_size, channels, height, width)
            
        Returns:
            embedding: Normalized embedding of shape (batch_size, embedding_dim)
        """
        features = self.backbone(x)
        pooled = self.adaptive_pool(features)

        # Build embedding head lazily if not present
        channels = pooled.size(1)
        if self.embedding_head is None:
            # pooled shape: (batch, channels, 1, 1)
            self.embedding_head = nn.Sequential(
                nn.Flatten(),
                nn.Linear(channels, 512),
                nn.ReLU(inplace=True),
                nn.Dropout(self._embedding_dropout),
                nn.Linear(512, self._embedding_dim),
                nn.ReLU(inplace=True)
            ).to(features.device)
        else:
            # Defensive: if an existing embedding_head expects a different
            # input size (channels) than current backbone, rebuild it so
            # shapes align (this can happen when loading checkpoints from
            # a backbone with different number of output channels).
            try:
                first_linear = None
                # embedding_head is a Sequential: find the first Linear
                for module in self.embedding_head:
                    if isinstance(module, nn.Linear):
                        first_linear = module
                        break
                if first_linear is not None and first_linear.in_features != channels:
                    self.embedding_head = nn.Sequential(
                        nn.Flatten(),
                        nn.Linear(channels, 512),
                        nn.ReLU(inplace=True),
                        nn.Dropout(self._embedding_dropout),
                        nn.Linear(512, self._embedding_dim),
                        nn.ReLU(inplace=True)
                    ).to(features.device)
            except Exception:
                # If anything goes wrong, recreate embedding_head conservatively
                self.embedding_head = nn.Sequential(
                    nn.Flatten(),
                    nn.Linear(channels, 512),
                    nn.ReLU(inplace=True),
                    nn.Dropout(self._embedding_dropout),
                    nn.Linear(512, self._embedding_dim),
                    nn.ReLU(inplace=True)
                ).to(features.device)

        embedding = self.embedding_head(pooled)
        # L2 normalization
        embedding = F.normalize(embedding, p=2, dim=1)
        return embedding
    
    def forward(self, x1, x2=None):
        """
        Forward pass through the Siamese network.
        
        Args:
            x1: First signature image or pair of signatures
            x2: Second signature image (optional, for separate forward passes)
            
        Returns:
            If x2 is None: embedding of x1
            If x2 is provided: tuple of (embedding1, embedding2)
        """
        embedding1 = self.forward_one(x1)
        
        if x2 is not None:
            embedding2 = self.forward_one(x2)
            return embedding1, embedding2
        
        return embedding1


class TripletNetwork(nn.Module):
    """
    Triplet Network for signature verification using metric learning.
    
    Takes triplets of images (anchor, positive, negative) and learns embeddings
    to minimize distance between anchor-positive and maximize distance between
    anchor-negative.
    
    Args:
        backbone: CNN backbone model
        embedding_dim: Dimension of embedding space
        dropout: Dropout rate
    """
    def __init__(self, backbone, embedding_dim=256, dropout=0.3):
        super(TripletNetwork, self).__init__()
        self.backbone = backbone
        self.embedding_dim = embedding_dim
        
        # Adaptive pooling
        self.adaptive_pool = nn.AdaptiveAvgPool2d((1, 1))
        
        # Embedding head
        self.embedding_head = None
        self._embedding_dropout = dropout
        self._embedding_dim = embedding_dim
        
    def forward_one(self, x):
        """Forward pass for a single image."""
        features = self.backbone(x)
        pooled = self.adaptive_pool(features)
        # Lazily construct embedding head to match backbone channels
        if self.embedding_head is None:
            channels = pooled.size(1)
            self.embedding_head = nn.Sequential(
                nn.Flatten(),
                nn.Linear(channels, 512),
                nn.ReLU(inplace=True),
                nn.Dropout(self._embedding_dropout),
                nn.Linear(512, self._embedding_dim),
                nn.ReLU(inplace=True)
            ).to(features.device)

        embedding = self.embedding_head(pooled)
        embedding = F.normalize(embedding, p=2, dim=1)
        return embedding
    
    def forward(self, anchor, positive, negative):
        """
        Forward pass for triplet network.
        
        Args:
            anchor: Anchor signature images
            positive: Positive (genuine pair) signature images
            negative: Negative (forged) signature images
            
        Returns:
            tuple of (anchor_embedding, positive_embedding, negative_embedding)
        """
        anchor_embedding = self.forward_one(anchor)
        positive_embedding = self.forward_one(positive)
        negative_embedding = self.forward_one(negative)
        
        return anchor_embedding, positive_embedding, negative_embedding


# Loss Functions

class ContrastiveLoss(nn.Module):
    """
    Contrastive loss for Siamese networks.
    
    Pulls together embeddings of similar pairs and pushes apart dissimilar pairs.
    
    Args:
        margin: Margin for negative pairs (default: 1.0)
    """
    def __init__(self, margin=1.0):
        super(ContrastiveLoss, self).__init__()
        self.margin = margin
        
    def forward(self, embedding1, embedding2, labels):
        """
        Args:
            embedding1: Embeddings from first image (batch_size, embedding_dim)
            embedding2: Embeddings from second image (batch_size, embedding_dim)
            labels: Binary labels (1 for genuine pair, 0 for forged) (batch_size,)
            
        Returns:
            loss: Scalar loss value
        """
        # Euclidean distance
        euclidean_distance = F.pairwise_distance(embedding1, embedding2)
        
        # Contrastive loss
        loss = torch.mean(
            labels * torch.pow(euclidean_distance, 2) +
            (1 - labels) * torch.pow(torch.clamp(self.margin - euclidean_distance, min=0.0), 2)
        )
        
        return loss


class TripletLoss(nn.Module):
    """
    Triplet loss for metric learning.
    
    Minimizes distance between anchor and positive while maximizing distance
    between anchor and negative.
    
    Args:
        margin: Margin for negative pair separation (default: 1.0)
        reduction: 'mean' or 'sum' (default: 'mean')
    """
    def __init__(self, margin=1.0, reduction='mean'):
        super(TripletLoss, self).__init__()
        self.margin = margin
        self.reduction = reduction
        
    def forward(self, anchor, positive, negative):
        """
        Args:
            anchor: Anchor embeddings (batch_size, embedding_dim)
            positive: Positive embeddings (batch_size, embedding_dim)
            negative: Negative embeddings (batch_size, embedding_dim)
            
        Returns:
            loss: Scalar loss value
        """
        # Euclidean distances
        pos_distance = F.pairwise_distance(anchor, positive)
        neg_distance = F.pairwise_distance(anchor, negative)
        
        # Triplet loss with margin
        losses = torch.clamp(pos_distance - neg_distance + self.margin, min=0.0)
        
        if self.reduction == 'mean':
            return losses.mean()
        elif self.reduction == 'sum':
            return losses.sum()
        else:
            return losses


class OnlineContrastiveLoss(nn.Module):
    """
    Online Contrastive Loss - dynamically generates hard negatives.
    
    More efficient than standard contrastive loss for large batch training.
    """
    def __init__(self, margin=1.0, max_distance=2.0):
        super(OnlineContrastiveLoss, self).__init__()
        self.margin = margin
        self.max_distance = max_distance
        
    def forward(self, embeddings, labels):
        """
        Args:
            embeddings: Embeddings for all samples in batch (batch_size, embedding_dim)
            labels: Binary labels indicating genuine/forged (batch_size,)
            
        Returns:
            loss: Scalar loss value
        """
        # Compute pairwise distances
        distances = torch.cdist(embeddings, embeddings)  # (batch_size, batch_size)
        
        # Create pairs of same/different labels
        labels_eq = labels.unsqueeze(1) == labels.unsqueeze(0)  # (batch_size, batch_size)
        
        # Loss for similar pairs (should be small)
        mask_pos = labels_eq & ~torch.eye(embeddings.size(0), dtype=torch.bool, device=embeddings.device)
        loss_pos = (distances * mask_pos.float()).sum() / (mask_pos.sum() + 1e-8)
        
        # Loss for dissimilar pairs (should be larger than margin)
        mask_neg = ~labels_eq
        loss_neg = torch.clamp(self.margin - distances, min=0.0) * mask_neg.float()
        loss_neg = loss_neg.sum() / (mask_neg.sum() + 1e-8)
        
        return loss_pos + loss_neg


class HardTripletLoss(nn.Module):
    """
    Hard Triplet Loss - mines hard negatives and hard positives.
    
    More effective for learning discriminative embeddings.
    
    Args:
        margin: Margin for hard triplet loss
        hard_ratio: Ratio of hard negatives to use
    """
    def __init__(self, margin=1.0, hard_ratio=0.5):
        super(HardTripletLoss, self).__init__()
        self.margin = margin
        self.hard_ratio = hard_ratio
        
    def forward(self, embeddings, labels):
        """
        Args:
            embeddings: All embeddings in batch (batch_size, embedding_dim)
            labels: Writer or sample labels for mining (batch_size,)
            
        Returns:
            loss: Scalar loss value
        """
        # Pairwise distances
        distances = torch.cdist(embeddings, embeddings)
        
        # For each anchor, find hardest positive and hardest negative
        batch_size = embeddings.size(0)
        loss = 0.0
        count = 0
        
        for i in range(batch_size):
            # Positive mask: same label but different index
            pos_mask = (labels == labels[i]) & ~(torch.arange(batch_size, device=embeddings.device) == i)
            # Negative mask: different label
            neg_mask = labels != labels[i]
            
            if pos_mask.sum() > 0 and neg_mask.sum() > 0:
                # Hardest positive: maximum distance among positives
                hardest_pos_dist = distances[i][pos_mask].max()
                
                # Hardest negative: minimum distance among negatives
                hardest_neg_dist = distances[i][neg_mask].min()
                
                # Triplet loss
                triplet_loss = torch.clamp(hardest_pos_dist - hardest_neg_dist + self.margin, min=0.0)
                loss += triplet_loss
                count += 1
        
        if count > 0:
            loss = loss / count
        
        return loss
