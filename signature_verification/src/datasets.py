import os
import random
from PIL import Image
import pandas as pd
import torch
from torch.utils.data import Dataset

class SignatureDataset(Dataset):
    """
    PyTorch Dataset for loading signature images for classification tasks.
    """
    def __init__(self, csv_file, root_dir, transform=None, manifest_df=None):
        if manifest_df is not None:
            self.manifest = manifest_df
        else:
            self.manifest = pd.read_csv(csv_file)
        self.root_dir = root_dir
        self.transform = transform

    def __len__(self):
        return len(self.manifest)

    def _get_image(self, image_id):
        img_path = os.path.join(self.root_dir, image_id + '.png')
        if not os.path.exists(img_path):
            img_path = os.path.join(self.root_dir, image_id)
            if not img_path.endswith('.png'):
                img_path += '.png'
        
        image = Image.open(img_path).convert('L')
        if self.transform:
            image = self.transform(image)
        return image

    def __getitem__(self, idx):
        if torch.is_tensor(idx):
            idx = idx.tolist()

        image_id = self.manifest.iloc[idx, 0]
        image = self._get_image(image_id)
        
        genuineness = self.manifest.iloc[idx, 2]
        genuineness = torch.tensor(genuineness, dtype=torch.float32)

        return {'image': image, 'genuineness': genuineness}


class SiameseDataset(Dataset):
    """
    Dataset for Siamese Networks. Generates pairs of images.
    50% of pairs are genuine (same writer), 50% are forged (different writers).
    """
    def __init__(self, csv_file, root_dir, transform=None, manifest_df=None):
        if manifest_df is not None:
            self.manifest = manifest_df
        else:
            self.manifest = pd.read_csv(csv_file)
        self.root_dir = root_dir
        self.transform = transform
        self.writer_ids = self.manifest['writer_id'].unique()
        self.writer_to_images = {writer: self.manifest[self.manifest['writer_id'] == writer] for writer in self.writer_ids}

    def __len__(self):
        return len(self.manifest)
    
    def _get_image(self, image_id):
        img_path = os.path.join(self.root_dir, image_id + '.png')
        if not os.path.exists(img_path):
            img_path = os.path.join(self.root_dir, image_id)
            if not img_path.endswith('.png'):
                img_path += '.png'
        
        image = Image.open(img_path).convert('L')
        if self.transform:
            image = self.transform(image)
        return image

    def __getitem__(self, idx):
        # Decide if this pair will be genuine (1) or forged (0)
        pair_label = random.choice([0, 1])
        
        # Select the first image (anchor)
        anchor_row = self.manifest.iloc[idx]
        anchor_writer_id = anchor_row['writer_id']
        anchor_image_id = anchor_row['image_id']

        if pair_label == 1: # Genuine pair
            # Select a second image from the same writer
            same_writer_images = self.writer_to_images[anchor_writer_id]
            # Exclude the anchor image itself
            other_images = same_writer_images[same_writer_images['image_id'] != anchor_image_id]
            if len(other_images) == 0: # Handle cases with only one image for a writer
                other_row = same_writer_images.iloc[0]
            else:
                other_row = other_images.sample(1).iloc[0]
            other_image_id = other_row['image_id']
        
        else: # Forged pair
            # Select a second image from a different writer
            other_writer_id = random.choice([wid for wid in self.writer_ids if wid != anchor_writer_id])
            other_writer_images = self.writer_to_images[other_writer_id]
            other_row = other_writer_images.sample(1).iloc[0]
            other_image_id = other_row['image_id']

        img1 = self._get_image(anchor_image_id)
        img2 = self._get_image(other_image_id)

        return {
            'image1': img1, 
            'image2': img2, 
            'pair_label': torch.tensor(pair_label, dtype=torch.float32)
        }

class TripletDataset(Dataset):
    """
    Dataset for Triplet Networks. Generates triplets (anchor, positive, negative).
    """
    def __init__(self, csv_file, root_dir, transform=None, manifest_df=None):
        if manifest_df is not None:
            self.manifest = manifest_df
        else:
            self.manifest = pd.read_csv(csv_file)
        self.root_dir = root_dir
        self.transform = transform
        self.writer_ids = self.manifest['writer_id'].unique()
        self.writer_to_images = {writer: self.manifest[self.manifest['writer_id'] == writer] for writer in self.writer_ids}

    def __len__(self):
        return len(self.manifest)
    
    def _get_image(self, image_id):
        img_path = os.path.join(self.root_dir, image_id + '.png')
        if not os.path.exists(img_path):
            img_path = os.path.join(self.root_dir, image_id)
            if not img_path.endswith('.png'):
                img_path += '.png'
        
        image = Image.open(img_path).convert('L')
        if self.transform:
            image = self.transform(image)
        return image

    def __getitem__(self, idx):
        # Anchor image
        anchor_row = self.manifest.iloc[idx]
        anchor_writer_id = anchor_row['writer_id']
        anchor_image_id = anchor_row['image_id']

        # Positive image (same writer, different image)
        positive_list = self.writer_to_images[anchor_writer_id]
        positive_list = positive_list[positive_list['image_id'] != anchor_image_id]
        if len(positive_list) == 0:
            positive_row = self.writer_to_images[anchor_writer_id].iloc[0]
        else:
            positive_row = positive_list.sample(1).iloc[0]
        positive_image_id = positive_row['image_id']

        # Negative image (different writer)
        negative_writer_id = random.choice([wid for wid in self.writer_ids if wid != anchor_writer_id])
        negative_list = self.writer_to_images[negative_writer_id]
        negative_row = negative_list.sample(1).iloc[0]
        negative_image_id = negative_row['image_id']

        anchor_img = self._get_image(anchor_image_id)
        positive_img = self._get_image(positive_image_id)
        negative_img = self._get_image(negative_image_id)

        return {
            'anchor': anchor_img,
            'positive': positive_img,
            'negative': negative_img
        }
