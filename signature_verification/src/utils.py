import random
import numpy as np
import pandas as pd
import torch

def set_seed(seed):
    """
    Set the random seed for reproducibility across all libraries.
    """
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    # For deterministic behavior
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False

def create_writer_disjoint_splits(df, writer_col='writer_id', train_frac=0.7, val_frac=0.15, test_frac=0.15):
    """
    Create writer-disjoint splits for a dataset.

    Args:
        df (pd.DataFrame): The manifest dataframe.
        writer_col (str): The name of the column containing writer IDs.
        train_frac (float): The fraction of writers for the training set.
        val_frac (float): The fraction of writers for the validation set.
        test_frac (float): The fraction of writers for the test set.

    Returns:
        pd.DataFrame: The dataframe with a new 'split' column.
    """
    assert train_frac + val_frac + test_frac == 1.0, "Split fractions must sum to 1."

    writers = df[writer_col].unique()
    np.random.shuffle(writers)

    train_end = int(len(writers) * train_frac)
    val_end = int(len(writers) * (train_frac + val_frac))

    train_writers = writers[:train_end]
    val_writers = writers[train_end:val_end]
    test_writers = writers[val_end:]

    writer_to_split = {}
    for writer in train_writers:
        writer_to_split[writer] = 'train'
    for writer in val_writers:
        writer_to_split[writer] = 'val'
    for writer in test_writers:
        writer_to_split[writer] = 'test'

    df['split'] = df[writer_col].map(writer_to_split)
    return df