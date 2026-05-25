import numpy as np
import torch
from sklearn.metrics import roc_curve, auc, confusion_matrix, roc_auc_score
from sklearn.metrics import precision_recall_curve, f1_score
from scipy.interpolate import interp1d
import matplotlib.pyplot as plt


class EvaluationMetrics:
    """
    Comprehensive evaluation metrics for signature verification.
    
    Includes EER (Equal Error Rate), ROC curves, FAR/FRR, DET curves, and more.
    """
    
    @staticmethod
    def compute_eer(y_true, y_scores):
        """
        Compute Equal Error Rate (EER).
        
        EER is the point where False Accept Rate equals False Reject Rate.
        
        Args:
            y_true: Binary ground truth labels (1 for genuine, 0 for forged)
            y_scores: Prediction scores/confidences
            
        Returns:
            eer: Equal Error Rate value
            eer_threshold: Threshold at which EER occurs
        """
        fpr, fnr, thresholds = EvaluationMetrics.compute_roc_metrics(y_true, y_scores)
        
        # Find the point where FPR == FNR (or closest to it)
        eer_idx = np.argmin(np.abs(fpr - fnr))
        eer = (fpr[eer_idx] + fnr[eer_idx]) / 2
        eer_threshold = thresholds[eer_idx]
        
        return eer, eer_threshold
    
    @staticmethod
    def compute_roc_metrics(y_true, y_scores):
        """
        Compute ROC-related metrics: FPR, FNR, thresholds.
        
        Args:
            y_true: Binary labels
            y_scores: Prediction scores
            
        Returns:
            fpr: False Positive Rates
            fnr: False Negative Rates (1 - TPR)
            thresholds: Decision thresholds
        """
        fpr, tpr, thresholds = roc_curve(y_true, y_scores)
        fnr = 1 - tpr  # False Negative Rate
        
        return fpr, fnr, thresholds
    
    @staticmethod
    def compute_far_frr(y_true, y_scores, threshold=0.5):
        """
        Compute False Accept Rate (FAR) and False Reject Rate (FRR).
        
        Args:
            y_true: Binary labels (1 for genuine, 0 for forged)
            y_scores: Prediction scores
            threshold: Decision threshold
            
        Returns:
            far: False Accept Rate (genuine samples rejected)
            frr: False Reject Rate (forged samples accepted)
        """
        y_pred = (y_scores >= threshold).astype(int)
        
        # False Accept Rate: forged samples incorrectly accepted as genuine
        forged_mask = y_true == 0
        if forged_mask.sum() > 0:
            far = np.sum((y_pred[forged_mask] == 1)) / forged_mask.sum()
        else:
            far = 0.0
        
        # False Reject Rate: genuine samples incorrectly rejected as forged
        genuine_mask = y_true == 1
        if genuine_mask.sum() > 0:
            frr = np.sum((y_pred[genuine_mask] == 0)) / genuine_mask.sum()
        else:
            frr = 0.0
        
        return far, frr
    
    @staticmethod
    def compute_det_curve(y_true, y_scores):
        """
        Compute Detection Error Tradeoff (DET) curve.
        
        DET curve plots FNR vs FPR on log scale, useful for comparing systems.
        
        Args:
            y_true: Binary labels
            y_scores: Prediction scores
            
        Returns:
            fpr: False Positive Rates
            fnr: False Negative Rates
        """
        fpr, fnr, _ = EvaluationMetrics.compute_roc_metrics(y_true, y_scores)
        return fpr, fnr
    
    @staticmethod
    def compute_roc_auc(y_true, y_scores):
        """
        Compute ROC-AUC score.
        
        Args:
            y_true: Binary labels
            y_scores: Prediction scores
            
        Returns:
            roc_auc: ROC-AUC score (0-1)
        """
        return roc_auc_score(y_true, y_scores)
    
    @staticmethod
    def compute_pr_metrics(y_true, y_scores, threshold=0.5):
        """
        Compute precision, recall, and F1-score.
        
        Args:
            y_true: Binary labels
            y_scores: Prediction scores
            threshold: Decision threshold
            
        Returns:
            precision: Precision value
            recall: Recall value
            f1: F1-score
            accuracy: Accuracy
        """
        y_pred = (y_scores >= threshold).astype(int)
        
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        accuracy = (tp + tn) / (tp + tn + fp + fn)
        
        return {
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'accuracy': accuracy,
            'tp': tp,
            'tn': tn,
            'fp': fp,
            'fn': fn
        }
    
    @staticmethod
    def compute_confusion_matrix(y_true, y_scores, threshold=0.5):
        """Compute confusion matrix."""
        y_pred = (y_scores >= threshold).astype(int)
        return confusion_matrix(y_true, y_pred)
    
    @staticmethod
    def plot_roc_curve(y_true, y_scores, save_path=None):
        """Plot ROC curve."""
        fpr, tpr, _ = roc_curve(y_true, y_scores)
        roc_auc = auc(fpr, tpr)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr, tpr, color='darkorange', lw=2, label=f'ROC curve (AUC = {roc_auc:.2f})')
        plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--', label='Random')
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        plt.xlabel('False Positive Rate')
        plt.ylabel('True Positive Rate')
        plt.title('ROC Curve')
        plt.legend(loc="lower right")
        plt.grid(alpha=0.3)
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    @staticmethod
    def plot_det_curve(y_true, y_scores, save_path=None):
        """Plot DET curve on log scale."""
        fpr, fnr = EvaluationMetrics.compute_det_curve(y_true, y_scores)
        
        # Convert to percentages and handle log scale
        fpr_percent = np.clip(fpr * 100, 0.01, 100)
        fnr_percent = np.clip(fnr * 100, 0.01, 100)
        
        plt.figure(figsize=(8, 6))
        plt.plot(fpr_percent, fnr_percent, 'b-', lw=2, label='DET Curve')
        plt.loglog([0.01, 100], [100, 0.01], 'r--', lw=1, label='Perfect system')
        plt.xlabel('False Non-Match Rate (%)')
        plt.ylabel('False Match Rate (%)')
        plt.title('DET Curve (log scale)')
        plt.grid(True, which='both', alpha=0.3)
        plt.legend()
        plt.xlim([0.01, 100])
        plt.ylim([0.01, 100])
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    @staticmethod
    def plot_precision_recall_curve(y_true, y_scores, save_path=None):
        """Plot Precision-Recall curve."""
        precision, recall, _ = precision_recall_curve(y_true, y_scores)
        pr_auc = auc(recall, precision)
        
        plt.figure(figsize=(8, 6))
        plt.plot(recall, precision, color='green', lw=2, label=f'PR curve (AUC = {pr_auc:.2f})')
        plt.xlabel('Recall')
        plt.ylabel('Precision')
        plt.title('Precision-Recall Curve')
        plt.legend(loc="upper right")
        plt.grid(alpha=0.3)
        plt.xlim([0.0, 1.0])
        plt.ylim([0.0, 1.05])
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()


class SiameseEvaluator:
    """
    Evaluation for Siamese/metric learning models using distance metrics.
    """
    
    @staticmethod
    def compute_distances(embeddings1, embeddings2, metric='euclidean'):
        """
        Compute distances between embedding pairs.
        
        Args:
            embeddings1: First set of embeddings (n_samples, embedding_dim)
            embeddings2: Second set of embeddings (n_samples, embedding_dim)
            metric: 'euclidean' or 'cosine'
            
        Returns:
            distances: Computed distances
        """
        if metric == 'euclidean':
            distances = np.linalg.norm(embeddings1 - embeddings2, axis=1)
        elif metric == 'cosine':
            # Cosine similarity -> distance
            from scipy.spatial.distance import cosine
            distances = np.array([cosine(e1, e2) for e1, e2 in zip(embeddings1, embeddings2)])
        else:
            raise ValueError(f"Unknown metric: {metric}")
        
        return distances
    
    @staticmethod
    def threshold_search(distances, labels, num_thresholds=100):
        """
        Search for optimal threshold that minimizes EER.
        
        Args:
            distances: Distance scores between pairs
            labels: Binary labels (1 for genuine, 0 for forged)
            num_thresholds: Number of thresholds to test
            
        Returns:
            optimal_threshold: Best threshold
            eer: Minimum EER value
        """
        # Convert distances to scores (lower distance = higher score)
        max_dist = np.max(distances)
        scores = max_dist - distances
        
        # Search for optimal threshold
        eer_min = float('inf')
        optimal_threshold = None
        
        for threshold in np.linspace(0, max_dist, num_thresholds):
            predictions = distances <= threshold
            
            # Compute FAR and FRR
            forged_mask = labels == 0
            if forged_mask.sum() > 0:
                far = np.sum(predictions[forged_mask] == 1) / forged_mask.sum()
            else:
                far = 0.0
            
            genuine_mask = labels == 1
            if genuine_mask.sum() > 0:
                frr = np.sum(predictions[genuine_mask] == 0) / genuine_mask.sum()
            else:
                frr = 0.0
            
            eer = (far + frr) / 2
            
            if eer < eer_min:
                eer_min = eer
                optimal_threshold = threshold
        
        return optimal_threshold, eer_min
    
    @staticmethod
    def evaluate_verification(distances, labels, metric='euclidean'):
        """
        Comprehensive evaluation for verification task.
        
        Args:
            distances: Distance scores
            labels: Binary labels
            metric: Distance metric name
            
        Returns:
            results: Dictionary of evaluation metrics
        """
        optimal_threshold, eer = SiameseEvaluator.threshold_search(distances, labels)
        
        # Convert to "scores" for sklearn functions
        max_dist = np.max(distances)
        scores = max_dist - distances
        
        # Compute additional metrics
        roc_auc = roc_auc_score(labels, scores)
        precision, recall, _ = precision_recall_curve(labels, scores)
        pr_auc = auc(recall, precision)
        
        predictions = distances <= optimal_threshold
        metrics = EvaluationMetrics.compute_pr_metrics(labels, scores, threshold=0.5)
        
        results = {
            'eer': eer,
            'optimal_threshold': optimal_threshold,
            'roc_auc': roc_auc,
            'pr_auc': pr_auc,
            'metric': metric,
            **metrics
        }
        
        return results
