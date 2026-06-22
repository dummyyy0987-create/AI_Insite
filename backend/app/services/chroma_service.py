import os
import chromadb
from app.core.logging import logger

CHROMA_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
    "chroma_db"
)

class ChromaService:
    def __init__(self):
        self.db_path = CHROMA_DB_PATH
        self._ensure_db_dir_exists()
        self.client = chromadb.PersistentClient(path=self.db_path)
        
        # Get or create collection using cosine distance metric
        try:
            self.collection = self.client.get_or_create_collection(
                name="servicenow_incidents",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("chromadb_collection_loaded", collection="servicenow_incidents", metric="cosine")
        except Exception as e:
            logger.error("chromadb_collection_load_failed", error=str(e))
            raise

    def _ensure_db_dir_exists(self):
        if not os.path.exists(self.db_path):
            os.makedirs(self.db_path, exist_ok=True)
            logger.info("chromadb_directory_created", path=self.db_path)

    def upsert_incidents(self, ids: list, embeddings: list, documents: list, metadatas: list):
        """
        Upsert a batch of incidents with their text descriptions, embeddings, and taxonomical metadata.
        """
        if not ids:
            return
            
        try:
            # Ensure metadata values are strings or numbers (ChromaDB does not support nested dicts)
            cleaned_metadatas = []
            for meta in metadatas:
                cleaned_meta = {}
                for k, v in meta.items():
                    if v is None:
                        cleaned_meta[k] = ""
                    elif isinstance(v, (str, int, float, bool)):
                        cleaned_meta[k] = v
                    else:
                        cleaned_meta[k] = str(v)
                cleaned_metadatas.append(cleaned_meta)

            self.collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=cleaned_metadatas
            )
            logger.info("chromadb_upsert_successful", count=len(ids))
        except Exception as e:
            logger.error("chromadb_upsert_failed", error=str(e))
            raise

    def search_similar(self, embedding: list, top_k: int) -> dict:
        """
        Perform a vector similarity search in the collection using the query embedding.
        Returns matching records sorted by distance.
        """
        try:
            results = self.collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                include=["metadatas", "documents", "distances"]
            )
            
            # Format outputs to a clean list of match dictionaries
            formatted_results = {
                "ids": results["ids"][0] if results["ids"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else [],
                "documents": results["documents"][0] if results["documents"] else [],
                "distances": results["distances"][0] if results["distances"] else []
            }
            return formatted_results
        except Exception as e:
            logger.error("chromadb_query_failed", error=str(e))
            return {"ids": [], "metadatas": [], "documents": [], "distances": []}

    def get_all_embeddings(self) -> dict:
        """
        Retrieves all documents, embeddings, and metadatas from ChromaDB.
        Useful for running clustering algorithms.
        """
        try:
            results = self.collection.get(
                include=["embeddings", "metadatas", "documents"]
            )
            return results
        except Exception as e:
            logger.error("chromadb_get_all_failed", error=str(e))
            return {"ids": [], "embeddings": [], "metadatas": [], "documents": []}

    def clear_collection(self):
        """
        Clears all indexed vectors and documents from the collection.
        """
        try:
            # We can delete all records by deleting the collection and recreating it
            self.client.delete_collection("servicenow_incidents")
            self.collection = self.client.get_or_create_collection(
                name="servicenow_incidents",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("chromadb_collection_cleared")
        except Exception as e:
            logger.error("chromadb_clear_failed", error=str(e))
            raise

# Singleton Instance
chroma_service = ChromaService()
