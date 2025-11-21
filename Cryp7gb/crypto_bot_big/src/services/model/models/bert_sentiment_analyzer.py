"""
BERT Sentiment Analyzer for Institutional Crypto Trading System

This module implements a BERT-based model for sentiment analysis of cryptocurrency news.
"""

import logging
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from typing import Dict, List, Tuple, Optional
import json
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BERTSentimentAnalyzer:
    """
    BERT-based model for sentiment analysis of cryptocurrency news.
    """
    
    def __init__(
        self,
        pretrained_model_name: str = "bert-base-uncased",
        num_classes: int = 3,
        device: torch.device = None
    ):
        """
        Initialize the BERT sentiment analyzer.
        
        Args:
            pretrained_model_name: Name of pretrained BERT model
            num_classes: Number of sentiment classes (e.g., 3 for negative, neutral, positive)
            device: PyTorch device to use
        """
        self.pretrained_model_name = pretrained_model_name
        self.num_classes = num_classes
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        try:
            from transformers import BertTokenizer, BertForSequenceClassification
            
            # Initialize tokenizer
            self.tokenizer = BertTokenizer.from_pretrained(pretrained_model_name)
            
            # Initialize model
            self.model = BertForSequenceClassification.from_pretrained(
                pretrained_model_name,
                num_labels=num_classes
            )
            
            # Move model to device
            self.model = self.model.to(self.device)
            
        except ImportError:
            logger.error("Transformers library is not installed. Please install it with 'pip install transformers'.")
            raise
    
    def prepare_data(
        self,
        texts: List[str],
        labels: List[int],
        train_ratio: float = 0.8,
        batch_size: int = 16,
        max_length: int = 128
    ) -> Tuple[DataLoader, DataLoader]:
        """
        Prepare data for training.
        
        Args:
            texts: List of text samples
            labels: List of sentiment labels
            train_ratio: Ratio of training data
            batch_size: Batch size
            max_length: Maximum sequence length
            
        Returns:
            Tuple[DataLoader, DataLoader]: Training and validation data loaders
        """
        # Create dataset class
        class SentimentDataset(Dataset):
            def __init__(self, texts, labels, tokenizer, max_length):
                self.texts = texts
                self.labels = labels
                self.tokenizer = tokenizer
                self.max_length = max_length
            
            def __len__(self):
                return len(self.texts)
            
            def __getitem__(self, idx):
                text = self.texts[idx]
                label = self.labels[idx]
                
                # Tokenize text
                encoding = self.tokenizer(
                    text,
                    max_length=self.max_length,
                    padding="max_length",
                    truncation=True,
                    return_tensors="pt"
                )
                
                # Remove batch dimension
                encoding = {k: v.squeeze(0) for k, v in encoding.items()}
                
                # Add label
                encoding["labels"] = torch.tensor(label, dtype=torch.long)
                
                return encoding
        
        # Split data
        train_size = int(len(texts) * train_ratio)
        
        train_texts = texts[:train_size]
        train_labels = labels[:train_size]
        
        val_texts = texts[train_size:]
        val_labels = labels[train_size:]
        
        # Create datasets
        train_dataset = SentimentDataset(train_texts, train_labels, self.tokenizer, max_length)
        val_dataset = SentimentDataset(val_texts, val_labels, self.tokenizer, max_length)
        
        # Create data loaders
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
        
        return train_loader, val_loader
    
    def train(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 3,
        learning_rate: float = 2e-5,
        patience: int = 2
    ) -> Dict:
        """
        Train the model.
        
        Args:
            train_loader: Training data loader
            val_loader: Validation data loader
            epochs: Number of epochs
            learning_rate: Learning rate
            patience: Early stopping patience
            
        Returns:
            Dict: Training metrics
        """
        # Set model to training mode
        self.model.train()
        
        # Define optimizer
        optimizer = optim.AdamW(self.model.parameters(), lr=learning_rate)
        
        # Training metrics
        metrics = {
            "train_loss": [],
            "val_loss": [],
            "val_accuracy": [],
            "best_val_loss": float("inf"),
            "best_val_accuracy": 0.0,
            "best_epoch": 0
        }
        
        # Early stopping counter
        counter = 0
        
        # Train model
        for epoch in range(epochs):
            # Training
            self.model.train()
            train_loss = 0.0
            
            for batch in train_loader:
                # Move batch to device
                batch = {k: v.to(self.device) for k, v in batch.items()}
                
                # Forward pass
                outputs = self.model(**batch)
                loss = outputs.loss
                
                # Backward pass and optimize
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                
                train_loss += loss.item()
            
            train_loss /= len(train_loader)
            metrics["train_loss"].append(train_loss)
            
            # Validation
            self.model.eval()
            val_loss = 0.0
            correct = 0
            total = 0
            
            with torch.no_grad():
                for batch in val_loader:
                    # Move batch to device
                    batch = {k: v.to(self.device) for k, v in batch.items()}
                    
                    # Forward pass
                    outputs = self.model(**batch)
                    loss = outputs.loss
                    
                    val_loss += loss.item()
                    
                    # Calculate accuracy
                    logits = outputs.logits
                    predictions = torch.argmax(logits, dim=1)
                    labels = batch["labels"]
                    
                    correct += (predictions == labels).sum().item()
                    total += labels.size(0)
            
            val_loss /= len(val_loader)
            val_accuracy = correct / total
            
            metrics["val_loss"].append(val_loss)
            metrics["val_accuracy"].append(val_accuracy)
            
            # Print progress
            logger.info(f"Epoch {epoch+1}/{epochs}, Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}, Val Accuracy: {val_accuracy:.4f}")
            
            # Check if this is the best model
            if val_accuracy > metrics["best_val_accuracy"]:
                metrics["best_val_accuracy"] = val_accuracy
                metrics["best_val_loss"] = val_loss
                metrics["best_epoch"] = epoch
                
                # Save best model
                best_model = self.model.state_dict().copy()
                
                # Reset counter
                counter = 0
            else:
                counter += 1
            
            # Early stopping
            if counter >= patience:
                logger.info(f"Early stopping at epoch {epoch+1}")
                break
        
        # Load best model
        self.model.load_state_dict(best_model)
        
        return metrics
    
    def predict(
        self,
        texts: List[str],
        batch_size: int = 16,
        max_length: int = 128
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Make predictions with the model.
        
        Args:
            texts: List of text samples
            batch_size: Batch size
            max_length: Maximum sequence length
            
        Returns:
            Tuple[np.ndarray, np.ndarray]: Predicted class indices and probabilities
        """
        # Set model to evaluation mode
        self.model.eval()
        
        # Create dataset
        class PredictionDataset(torch.utils.data.Dataset):
            def __init__(self, texts, tokenizer, max_length):
                self.texts = texts
                self.tokenizer = tokenizer
                self.max_length = max_length
            
            def __len__(self):
                return len(self.texts)
            
            def __getitem__(self, idx):
                text = self.texts[idx]
                
                # Tokenize text
                encoding = self.tokenizer(
                    text,
                    max_length=self.max_length,
                    padding="max_length",
                    truncation=True,
                    return_tensors="pt"
                )
                
                # Remove batch dimension
                encoding = {k: v.squeeze(0) for k, v in encoding.items()}
                
                return encoding
        
        # Create dataset and data loader
        dataset = PredictionDataset(texts, self.tokenizer, max_length)
        dataloader = DataLoader(dataset, batch_size=batch_size, shuffle=False)
        
        # Make predictions
        predictions = []
        probabilities = []
        
        with torch.no_grad():
            for batch in dataloader:
                # Move batch to device
                batch = {k: v.to(self.device) for k, v in batch.items()}
                
                # Forward pass
                outputs = self.model(**batch)
                logits = outputs.logits
                
                # Get predictions and probabilities
                probs = torch.softmax(logits, dim=1)
                preds = torch.argmax(logits, dim=1)
                
                # Add to lists
                predictions.extend(preds.cpu().numpy())
                probabilities.extend(probs.cpu().numpy())
        
        return np.array(predictions), np.array(probabilities)
    
    def save_model(self, path: str):
        """
        Save the model to a directory.
        
        Args:
            path: Directory path to save the model
        """
        # Create directory if it doesn't exist
        os.makedirs(path, exist_ok=True)
        
        # Save model
        self.model.save_pretrained(path)
        
        # Save tokenizer
        self.tokenizer.save_pretrained(path)
        
        # Save configuration
        config = {
            "pretrained_model_name": self.pretrained_model_name,
            "num_classes": self.num_classes
        }
        
        with open(os.path.join(path, "config.json"), "w") as f:
            json.dump(config, f)
    
    def load_model(self, path: str):
        """
        Load the model from a directory.
        
        Args:
            path: Directory path to load the model from
        """
        from transformers import BertTokenizer, BertForSequenceClassification
        
        # Load configuration
        with open(os.path.join(path, "config.json"), "r") as f:
            config = json.load(f)
        
        self.pretrained_model_name = config["pretrained_model_name"]
        self.num_classes = config["num_classes"]
        
        # Load tokenizer
        self.tokenizer = BertTokenizer.from_pretrained(path)
        
        # Load model
        self.model = BertForSequenceClassification.from_pretrained(path)
        
        # Move model to device
        self.model = self.model.to(self.device)
    
    def serialize(self) -> Dict:
        """
        Serialize the model to a dictionary.
        
        Returns:
            Dict: Serialized model
        """
        # Create temporary directory
        import tempfile
        import shutil
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Save model to temporary directory
            self.save_model(temp_dir)
            
            # Create serialized model
            serialized = {
                "config": {},
                "model": {},
                "tokenizer": {}
            }
            
            # Load configuration
            with open(os.path.join(temp_dir, "config.json"), "r") as f:
                serialized["config"] = json.load(f)
            
            # Load model files
            for filename in os.listdir(temp_dir):
                if filename.startswith("pytorch_model"):
                    with open(os.path.join(temp_dir, filename), "rb") as f:
                        serialized["model"][filename] = f.read()
            
            # Load tokenizer files
            for filename in os.listdir(temp_dir):
                if filename in ["vocab.txt", "tokenizer_config.json", "special_tokens_map.json"]:
                    with open(os.path.join(temp_dir, filename), "rb") as f:
                        serialized["tokenizer"][filename] = f.read()
        
        return serialized
    
    def deserialize(self, serialized: Dict):
        """
        Deserialize the model from a dictionary.
        
        Args:
            serialized: Serialized model
        """
        # Create temporary directory
        import tempfile
        import shutil
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Save configuration
            with open(os.path.join(temp_dir, "config.json"), "w") as f:
                json.dump(serialized["config"], f)
            
            # Save model files
            for filename, data in serialized["model"].items():
                with open(os.path.join(temp_dir, filename), "wb") as f:
                    f.write(data)
            
            # Save tokenizer files
            for filename, data in serialized["tokenizer"].items():
                with open(os.path.join(temp_dir, filename), "wb") as f:
                    f.write(data)
            
            # Load model from temporary directory
            self.load_model(temp_dir)


def create_bert_sentiment_analyzer(
    pretrained_model_name: str = "bert-base-uncased",
    num_classes: int = 3
) -> BERTSentimentAnalyzer:
    """
    Create a BERT sentiment analyzer model.
    
    Args:
        pretrained_model_name: Name of pretrained BERT model
        num_classes: Number of sentiment classes
        
    Returns:
        BERTSentimentAnalyzer: BERT sentiment analyzer model
    """
    return BERTSentimentAnalyzer(
        pretrained_model_name=pretrained_model_name,
        num_classes=num_classes
    )
