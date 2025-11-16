"""
Embeddings Manager - Manage sentence embeddings for semantic analysis

Provides:
- Sentence embedding generation
- Similarity computation
- Caching for performance
- Batch processing
"""

from typing import List, Union, Optional
import numpy as np
from pathlib import Path
import pickle
import hashlib
import logging

try:
    from sentence_transformers import SentenceTransformer, util
except ImportError:
    logging.warning("sentence-transformers not installed")

logger = logging.getLogger(__name__)


class EmbeddingsManager:
    """
    Manages sentence embeddings for semantic analysis

    Features:
    - Generate embeddings from text
    - Compute semantic similarity
    - Cache embeddings for performance
    - Batch processing support

    Example:
        >>> em = EmbeddingsManager()
        >>> embedding = em.encode("This is a sample text")
        >>> similarity = em.compute_similarity(text1, text2)
    """

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        cache_dir: Optional[str] = None,
        device: str = "cpu"
    ):
        """
        Initialize EmbeddingsManager

        Args:
            model_name: Sentence transformer model name
            cache_dir: Directory for caching embeddings
            device: Device to use (cpu or cuda)
        """
        self.model_name = model_name
        self.device = device
        self.cache_dir = Path(cache_dir) if cache_dir else None

        # Lazy load model
        self._model = None
        self._cache = {}

        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"EmbeddingsManager initialized with model: {model_name}")

    @property
    def model(self):
        """Lazy load the model"""
        if self._model is None:
            logger.info(f"Loading embeddings model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name, device=self.device)
        return self._model

    def encode(
        self,
        texts: Union[str, List[str]],
        batch_size: int = 32,
        show_progress: bool = False,
        use_cache: bool = True
    ) -> np.ndarray:
        """
        Generate embeddings for text(s)

        Args:
            texts: Single text or list of texts
            batch_size: Batch size for processing
            show_progress: Show progress bar
            use_cache: Use cached embeddings if available

        Returns:
            Embeddings array (shape: [n_texts, embedding_dim])
        """
        # Handle single text
        single_input = isinstance(texts, str)
        if single_input:
            texts = [texts]

        # Check cache
        if use_cache and self.cache_dir:
            cached_embeddings = self._get_from_cache(texts)
            if cached_embeddings is not None:
                return cached_embeddings[0] if single_input else cached_embeddings

        # Generate embeddings
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=show_progress,
            convert_to_numpy=True
        )

        # Cache embeddings
        if use_cache and self.cache_dir:
            self._save_to_cache(texts, embeddings)

        return embeddings[0] if single_input else embeddings

    def compute_similarity(
        self,
        text1: Union[str, np.ndarray],
        text2: Union[str, np.ndarray],
        metric: str = "cosine"
    ) -> float:
        """
        Compute semantic similarity between two texts

        Args:
            text1: First text or embedding
            text2: Second text or embedding
            metric: Similarity metric (cosine, dot, euclidean)

        Returns:
            Similarity score (0-1 for cosine)
        """
        # Get embeddings
        if isinstance(text1, str):
            emb1 = self.encode(text1)
        else:
            emb1 = text1

        if isinstance(text2, str):
            emb2 = self.encode(text2)
        else:
            emb2 = text2

        # Compute similarity
        if metric == "cosine":
            similarity = util.cos_sim(emb1, emb2).item()
        elif metric == "dot":
            similarity = np.dot(emb1, emb2)
        elif metric == "euclidean":
            similarity = -np.linalg.norm(emb1 - emb2)
        else:
            raise ValueError(f"Unknown metric: {metric}")

        return float(similarity)

    def find_most_similar(
        self,
        query: str,
        candidates: List[str],
        top_k: int = 5
    ) -> List[tuple]:
        """
        Find most similar texts to a query

        Args:
            query: Query text
            candidates: List of candidate texts
            top_k: Number of results to return

        Returns:
            List of (text, similarity_score) tuples, sorted by similarity
        """
        # Encode query
        query_emb = self.encode(query)

        # Encode candidates
        candidate_embs = self.encode(candidates)

        # Compute similarities
        similarities = util.cos_sim(query_emb, candidate_embs)[0]

        # Get top-k
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = [
            (candidates[idx], float(similarities[idx]))
            for idx in top_indices
        ]

        return results

    def cluster_texts(
        self,
        texts: List[str],
        n_clusters: int = 5,
        method: str = "kmeans"
    ) -> List[int]:
        """
        Cluster texts based on semantic similarity

        Args:
            texts: List of texts to cluster
            n_clusters: Number of clusters
            method: Clustering method (kmeans, agglomerative)

        Returns:
            List of cluster labels
        """
        # Generate embeddings
        embeddings = self.encode(texts, show_progress=True)

        # Cluster
        if method == "kmeans":
            from sklearn.cluster import KMeans
            clusterer = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        elif method == "agglomerative":
            from sklearn.cluster import AgglomerativeClustering
            clusterer = AgglomerativeClustering(n_clusters=n_clusters)
        else:
            raise ValueError(f"Unknown method: {method}")

        labels = clusterer.fit_predict(embeddings)

        return labels.tolist()

    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text"""
        return hashlib.md5(f"{self.model_name}:{text}".encode()).hexdigest()

    def _get_from_cache(self, texts: List[str]) -> Optional[np.ndarray]:
        """Get embeddings from cache"""
        try:
            embeddings = []
            for text in texts:
                cache_key = self._get_cache_key(text)

                # Check memory cache
                if cache_key in self._cache:
                    embeddings.append(self._cache[cache_key])
                    continue

                # Check disk cache
                cache_file = self.cache_dir / f"{cache_key}.pkl"
                if cache_file.exists():
                    with open(cache_file, "rb") as f:
                        emb = pickle.load(f)
                        self._cache[cache_key] = emb
                        embeddings.append(emb)
                else:
                    return None  # Miss

            return np.array(embeddings)

        except Exception as e:
            logger.warning(f"Cache read error: {e}")
            return None

    def _save_to_cache(self, texts: List[str], embeddings: np.ndarray):
        """Save embeddings to cache"""
        try:
            for text, emb in zip(texts, embeddings):
                cache_key = self._get_cache_key(text)

                # Memory cache
                self._cache[cache_key] = emb

                # Disk cache
                cache_file = self.cache_dir / f"{cache_key}.pkl"
                with open(cache_file, "wb") as f:
                    pickle.dump(emb, f)

        except Exception as e:
            logger.warning(f"Cache write error: {e}")

    def clear_cache(self):
        """Clear all caches"""
        self._cache.clear()

        if self.cache_dir and self.cache_dir.exists():
            for cache_file in self.cache_dir.glob("*.pkl"):
                cache_file.unlink()

        logger.info("Cache cleared")

    def get_embedding_dim(self) -> int:
        """Get embedding dimension"""
        return self.model.get_sentence_embedding_dimension()


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Create embeddings manager
    em = EmbeddingsManager()

    # Test texts
    texts = [
        "Artificial intelligence is transforming the world",
        "Machine learning models are becoming more powerful",
        "The weather is nice today",
        "Deep learning requires lots of data"
    ]

    print("Generating embeddings...")
    embeddings = em.encode(texts)
    print(f"Shape: {embeddings.shape}")
    print(f"Dimension: {em.get_embedding_dim()}")

    print("\n=== SIMILARITY TESTS ===")
    print(f"Text 1 vs Text 2: {em.compute_similarity(texts[0], texts[1]):.3f}")
    print(f"Text 1 vs Text 3: {em.compute_similarity(texts[0], texts[2]):.3f}")
    print(f"Text 1 vs Text 4: {em.compute_similarity(texts[0], texts[3]):.3f}")

    print("\n=== FIND MOST SIMILAR ===")
    query = "AI and ML technologies"
    results = em.find_most_similar(query, texts, top_k=3)
    for text, score in results:
        print(f"{score:.3f}: {text}")

    print("\n=== CLUSTERING ===")
    labels = em.cluster_texts(texts, n_clusters=2)
    for text, label in zip(texts, labels):
        print(f"Cluster {label}: {text}")
