import torch
import torch.nn as nn
import torch.nn.functional as F

class HybridCNNRNN(nn.Module):
    """
    Hybrid CNN-RNN model for signature verification.
    
    Architecture:
    1. CNN backbone: Extracts spatial features from signature images
    2. Sequence generation: Flattens CNN feature maps into sequences
    3. BiLSTM/GRU layers: Models temporal dynamics of signature patterns
    4. Attention mechanism: Focuses on important regions
    5. Classification/Metric head: Binary classification or embedding
    
    Args:
        backbone: CNN backbone model (returns feature maps)
        sequence_length: Length of sequence to generate from CNN features (default: 196)
        hidden_dim: Hidden dimension for RNN layers (default: 256)
        num_layers: Number of RNN layers (default: 2)
        rnn_type: 'lstm' or 'gru' (default: 'lstm')
        use_attention: Whether to use attention mechanism (default: True)
        dropout: Dropout rate (default: 0.5)
        num_classes: Number of output classes for classification (default: 1 for binary)
    """
    def __init__(self, backbone, sequence_length=196, hidden_dim=256, num_layers=2, 
                 rnn_type='lstm', use_attention=True, dropout=0.5, num_classes=1):
        super(HybridCNNRNN, self).__init__()
        
        self.backbone = backbone
        self.sequence_length = sequence_length
        self.hidden_dim = hidden_dim
        self.use_attention = use_attention
        
        # RNN will be created lazily on first forward pass because the
        # RNN input_size must match the number of channels produced by the
        # backbone (which may differ between backbones, e.g., 256 vs 512).
        self.rnn = None
        self.rnn_type = rnn_type
        self._rnn_num_layers = num_layers
        self._rnn_dropout = dropout
        rnn_output_dim = hidden_dim * 2  # Bidirectional
        
        # Attention mechanism (optional)
        if use_attention:
            self.attention = AttentionLayer(rnn_output_dim)
        
        # Classification head
        self.dropout = nn.Dropout(dropout)
        self.fc1 = nn.Linear(rnn_output_dim, 512)
        self.fc2 = nn.Linear(512, num_classes)
        
    def forward(self, x):
        """
        Forward pass through the hybrid model.
        
        Args:
            x: Input tensor of shape (batch_size, channels, height, width)
            
        Returns:
            output: Classification logits of shape (batch_size, num_classes)
            features: RNN features of shape (batch_size, rnn_output_dim) for embeddings
        """
        # CNN backbone: Extract spatial features
        # Expected output: (batch_size, channels, height, width)
        cnn_features = self.backbone(x)
        
        # Clone the features to prevent inplace autograd view errors during Grad-CAM hook backprop
        cnn_features = cnn_features.clone()
        
        batch_size = cnn_features.size(0)
        
        # Flatten spatial dimensions and create sequence
        # (batch_size, channels, height, width) -> (batch_size, channels, height*width)
        cnn_features_flat = cnn_features.view(batch_size, cnn_features.size(1), -1)
        
        # Adaptive pooling to get fixed sequence length
        # (batch_size, channels, seq_len)
        adaptive_pool = nn.AdaptiveAvgPool1d(self.sequence_length)
        sequence = adaptive_pool(cnn_features_flat)
        
        # Transpose for RNN: (batch_size, seq_len, channels)
        sequence = sequence.transpose(1, 2)
        
        # CRITICAL FIX FOR PYTORCH RNN AUTOGRAD:
        # Transpose creates a memory 'view'. Passing a view into the deeply optimized
        # CuDNN LSTM custom backward function triggers the 'BackwardHookFunctionBackward' error
        # during Grad-CAM backprop. We must make it contiguous and clone it.
        sequence = sequence.contiguous().clone()
        
        # RNN processing
        # Create RNN lazily so input_size matches the channel dimension
        # of the backbone output (sequence.shape == (batch, seq_len, channels)).
        if self.rnn is None:
            input_size = sequence.size(-1)
            if self.rnn_type.lower() == 'lstm':
                self.rnn = nn.LSTM(input_size=input_size, hidden_size=self.hidden_dim,
                                   num_layers=self._rnn_num_layers, batch_first=True,
                                   dropout=self._rnn_dropout, bidirectional=True)
            else:
                self.rnn = nn.GRU(input_size=input_size, hidden_size=self.hidden_dim,
                                  num_layers=self._rnn_num_layers, batch_first=True,
                                  dropout=self._rnn_dropout, bidirectional=True)
            # Ensure the newly created RNN is on the same device as the model
            self.rnn.to(cnn_features.device)

        if self.rnn_type.lower() == 'lstm':
            rnn_output, (h_n, c_n) = self.rnn(sequence)
        else:  # GRU
            rnn_output, h_n = self.rnn(sequence)
        
        # Apply attention if enabled
        if self.use_attention:
            attended_output, attention_weights = self.attention(rnn_output)
        else:
            # Use last output or mean pooling
            attended_output = rnn_output[:, -1, :]  # Take last hidden state
        
        # Classification head
        features = self.dropout(attended_output)
        hidden = F.relu(self.fc1(features))
        hidden = self.dropout(hidden)
        output = self.fc2(hidden)
        
        return output, features


class AttentionLayer(nn.Module):
    """
    Attention mechanism for RNN outputs.
    
    Computes attention weights over the sequence and returns a weighted sum.
    """
    def __init__(self, hidden_dim):
        super(AttentionLayer, self).__init__()
        self.attention = nn.Linear(hidden_dim, 1)
        
    def forward(self, rnn_output):
        """
        Args:
            rnn_output: Tensor of shape (batch_size, seq_len, hidden_dim)
            
        Returns:
            context: Weighted sum of rnn_output, shape (batch_size, hidden_dim)
            attention_weights: Attention weights, shape (batch_size, seq_len)
        """
        # Compute attention scores
        scores = self.attention(rnn_output)  # (batch_size, seq_len, 1)
        scores = scores.squeeze(-1)  # (batch_size, seq_len)
        
        # Apply softmax to get attention weights
        attention_weights = F.softmax(scores, dim=1)  # (batch_size, seq_len)
        
        # Apply attention weights to RNN output
        context = torch.bmm(attention_weights.unsqueeze(1), rnn_output)  # (batch_size, 1, hidden_dim)
        context = context.squeeze(1)  # (batch_size, hidden_dim)
        
        return context, attention_weights


class HybridCNNTransformer(nn.Module):
    """
    Hybrid CNN-Transformer model for signature verification.
    
    Uses a Transformer encoder instead of RNN for sequence modeling.
    
    Args:
        backbone: CNN backbone model
        sequence_length: Length of sequence from CNN features
        d_model: Transformer embedding dimension
        nhead: Number of attention heads
        num_layers: Number of transformer layers
        dropout: Dropout rate
        num_classes: Output classes
    """
    def __init__(self, backbone, sequence_length=196, d_model=256, nhead=8,
                 num_layers=2, dropout=0.5, num_classes=1):
        super(HybridCNNTransformer, self).__init__()
        
        self.backbone = backbone
        self.sequence_length = sequence_length
        self.d_model = d_model
        
        # Linear layer to project CNN features to d_model dimension.
        # We don't yet know the number of channels produced by the backbone,
        # so create this projection lazily on first forward.
        self.feature_projection = None
        self._d_model = d_model
        self.feature_projection = None
        
        # Transformer encoder
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=d_model * 4,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        
        # Classification head
        self.dropout = nn.Dropout(dropout)
        self.fc1 = nn.Linear(d_model, 512)
        self.fc2 = nn.Linear(512, num_classes)
        
    def forward(self, x):
        """
        Forward pass through hybrid CNN-Transformer model.
        
        Args:
            x: Input tensor of shape (batch_size, channels, height, width)
            
        Returns:
            output: Classification logits
            features: Transformer features for embeddings
        """
        # CNN backbone
        cnn_features = self.backbone(x)
        cnn_features = cnn_features.clone()
        batch_size = cnn_features.size(0)
        
        # Flatten and prepare sequence
        cnn_features_flat = cnn_features.view(batch_size, cnn_features.size(1), -1)
        adaptive_pool = nn.AdaptiveAvgPool1d(self.sequence_length)
        sequence = adaptive_pool(cnn_features_flat)  # (batch_size, channels, seq_len)
        sequence = sequence.transpose(1, 2).contiguous().clone()  # (batch_size, seq_len, channels)
        
        # Project to d_model dimension. Create projection lazily if needed.
        if self.feature_projection is None:
            in_dim = sequence.size(-1)  # channels
            self.feature_projection = nn.Linear(in_dim, self._d_model).to(cnn_features.device)
        else:
            # Defensive: if a pre-existing projection has incompatible in_features,
            # recreate it to match the current backbone channels. This can happen
            # when loading checkpoints that stored a projection with a different
            # expected input dimension (e.g., seq_len used incorrectly earlier).
            try:
                existing_in = self.feature_projection.in_features
            except Exception:
                existing_in = None
            if existing_in is not None and existing_in != sequence.size(-1):
                in_dim = sequence.size(-1)
                self.feature_projection = nn.Linear(in_dim, self._d_model).to(cnn_features.device)

        sequence = self.feature_projection(sequence)  # (batch_size, seq_len, d_model)
        
        # Transformer processing
        transformer_output = self.transformer_encoder(sequence)  # (batch_size, seq_len, d_model)
        
        # Use mean pooling over sequence
        features = transformer_output.mean(dim=1)  # (batch_size, d_model)
        
        # Classification head
        features = self.dropout(features)
        hidden = F.relu(self.fc1(features))
        hidden = self.dropout(hidden)
        output = self.fc2(hidden)
        
        return output, features
