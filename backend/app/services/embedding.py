from sentence_transformers import SentenceTransformer
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()

class EmbeddingService:
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(EmbeddingService, cls).__new__(cls)
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        try:
            logger.info("loading_embedding_model", model=settings.EMBEDDING_MODEL)
            self._model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info("embedding_model_loaded")
        except Exception as e:
            logger.error("embedding_model_load_failed", error=str(e))
            raise

    def encode(self, text: str):
        if not text:
            return None
        # Normalization and whitespace handling
        cleaned_text = " ".join(text.split())
        return self._model.encode(cleaned_text).tolist()

    def get_combined_text(self, short_desc: str, desc: str, res_notes: str = "") -> str:
        parts = []
        if short_desc: parts.append(f"Short Description: {short_desc}")
        if desc: parts.append(f"Description: {desc}")
        if res_notes: parts.append(f"Resolution Notes: {res_notes}")
        return "\n".join(parts)

    def compute_weighted_embedding(
        self,
        desc_emb: list,
        sub_emb: list,
        cat_emb: list,
        subcat_emb: list,
        weights: dict
    ) -> list:
        import numpy as np
        # Convert to numpy arrays
        d = np.array(desc_emb)
        s = np.array(sub_emb)
        c = np.array(cat_emb)
        sc = np.array(subcat_emb)
        
        # Weighted sum
        w_d = weights.get("description_weight", 0.25)
        w_s = weights.get("subdescription_weight", 0.25)
        w_c = weights.get("category_weight", 0.25)
        w_sc = weights.get("subcategory_weight", 0.25)
        
        weighted = (w_d * d) + (w_s * s) + (w_c * c) + (w_sc * sc)
        
        # Normalize to unit vector
        norm = np.linalg.norm(weighted)
        if norm > 0:
            weighted = weighted / norm
            
        return weighted.tolist()

embedding_service = EmbeddingService()
