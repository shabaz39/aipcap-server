import re
from typing import List, Dict, Any
from collections import Counter

try:
    import tiktoken
    from tiktoken import get_encoding
    TIKTOKEN_AVAILABLE = True
except ImportError:
    TIKTOKEN_AVAILABLE = False

def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep punctuation
    text = re.sub(r'[^\w\s\.,!?;:()\-\'""]', '', text)
    
    # Strip and return
    return text.strip()

def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extract keywords from text using simple frequency analysis"""
    if not text:
        return []
    
    # Convert to lowercase and split into words
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    
    # Common stop words to filter out
    stop_words = {
        'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with',
        'by', 'from', 'up', 'about', 'into', 'through', 'during', 'before',
        'after', 'above', 'below', 'between', 'among', 'this', 'that', 'these',
        'those', 'are', 'was', 'were', 'been', 'being', 'have', 'has', 'had',
        'will', 'would', 'could', 'should', 'may', 'might', 'can', 'must'
    }
    
    # Filter out stop words and short words
    filtered_words = [word for word in words if word not in stop_words and len(word) > 3]
    
    # Count frequency and return most common
    word_freq = Counter(filtered_words)
    return [word for word, _ in word_freq.most_common(max_keywords)]

def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to maximum length"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def count_tokens(text: str, model: str = "cl100k_base") -> int:
    """Count tokens in text using OpenAI tokenizer"""
    if not TIKTOKEN_AVAILABLE:
        # Fallback to word count estimation
        return len(text.split()) * 1.3  # Rough estimation
    
    try:
        encoding = get_encoding(model)
        return len(encoding.encode(text))
    except Exception:
        return len(text.split()) * 1.3

def split_text_by_tokens(text: str, max_tokens: int, model: str = "cl100k_base") -> List[str]:
    """Split text into chunks by token count"""
    if not text:
        return []
    
    if not TIKTOKEN_AVAILABLE:
        # Fallback to word-based splitting
        words = text.split()
        max_words = int(max_tokens / 1.3)  # Rough estimation
        chunks = []
        
        for i in range(0, len(words), max_words):
            chunk = " ".join(words[i:i + max_words])
            chunks.append(chunk)
        
        return chunks
    
    try:
        encoding = get_encoding(model)
        tokens = encoding.encode(text)
        
        chunks = []
        for i in range(0, len(tokens), max_tokens):
            chunk_tokens = tokens[i:i + max_tokens]
            chunk_text = encoding.decode(chunk_tokens)
            chunks.append(chunk_text)
        
        return chunks
    except Exception:
        # Fallback to simple splitting
        return [text]
