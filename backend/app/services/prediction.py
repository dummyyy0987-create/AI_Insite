from typing import List, Dict, Any, Optional
from app.repositories.incident_repository import IncidentRepository
from app.core.logging import logger
from app.core.config import get_settings

settings = get_settings()

class PredictionService:
    def __init__(self, repository: IncidentRepository):
        self.repo = repository

    def _calculate_weighted_votes(self, neighbors: List[Dict[str, Any]], field_id_key: str, field_name_key: str, allowed_ids: Optional[set] = None) -> List[Dict[str, Any]]:
        scores = {}
        names = {}
        total_weight = 0

        for n in neighbors:
            val_id = n[field_id_key]
            if allowed_ids is not None and val_id not in allowed_ids:
                continue
            
            # weight = 1 / (distance + 0.001)
            weight = 1.0 / (max(n["distance"], 0.0) + 0.001)
            scores[val_id] = scores.get(val_id, 0.0) + weight
            names[val_id] = n[field_name_key]
            total_weight += weight

        if not scores:
            return []

        results = []
        for val_id, score in scores.items():
            results.append({
                "id": val_id,
                "name": names[val_id],
                "confidence": score / total_weight if total_weight > 0 else 0
            })

        # Sort by confidence descending
        results.sort(key=lambda x: x["confidence"], reverse=True)
        return results

    async def predict_taxonomy(self, embedding: List[float], raw_text: str = "") -> Dict[str, Any]:
        # 0. Guardrail: Input Length Check
        if len(raw_text.strip()) < 15:
            logger.warning("prediction_guardrail_triggered", reason="input_too_short")
            return {
                "error": "Insufficient Information",
                "message": "The provided description is too short for accurate classification. Please provide more details."
            }

        # 1. Similarity Search
        neighbors = await self.repo.search_similar_incidents(embedding)
        if not neighbors:
            logger.warning("no_neighbors_found")
            return {}

        # 0.1 Guardrail: Best Match Threshold
        # If the closest neighbor is still too far away (e.g. distance > 0.6 or similarity < 0.4)
        if neighbors[0]["distance"] > 0.6:
            logger.warning("prediction_guardrail_triggered", reason="low_similarity_score", best_dist=neighbors[0]["distance"])
            return {
                "error": "Unknown Incident Pattern",
                "message": "No closely matching historical incidents were found. This may be a new or unique issue type."
            }

        # 2. Predict Service
        service_preds = self._calculate_weighted_votes(neighbors, "service_id", "service_name")
        if not service_preds: return {}
        best_service = service_preds[0]

        # 3. Constrained Service Offering Prediction
        allowed_offerings = await self.repo.get_service_offerings(best_service["id"])
        allowed_offering_ids = {o.offering_id for o in allowed_offerings}
        offering_preds = self._calculate_weighted_votes(neighbors, "offering_id", "offering_name", allowed_offering_ids)
        
        # If no offering found in neighbors, use default or first allowed
        if not offering_preds and allowed_offerings:
            best_offering = {"id": allowed_offerings[0].offering_id, "name": allowed_offerings[0].offering_name, "confidence": 0.0}
        else:
            best_offering = offering_preds[0] if offering_preds else None

        # 4. Assignment Group Lookup (Deterministic)
        ag = None
        if best_offering:
            ag_model = await self.repo.get_assignment_group_for_offering(best_offering["id"])
            if ag_model:
                ag = {"id": ag_model.assignment_group_id, "name": ag_model.assignment_group_name}

        # 5. Constrained Category Prediction
        best_category = None
        if best_offering:
            allowed_categories = await self.repo.get_categories_for_offering(best_offering["id"])
            allowed_category_ids = {c.category_id for c in allowed_categories}
            category_preds = self._calculate_weighted_votes(neighbors, "category_id", "category_name", allowed_category_ids)
            
            if not category_preds and allowed_categories:
                best_category = {"id": allowed_categories[0].category_id, "name": allowed_categories[0].category_name, "confidence": 0.0}
            elif category_preds:
                best_category = category_preds[0]

        # 6. Constrained Subcategory Prediction
        best_subcategory = None
        if best_category:
            allowed_subcats = await self.repo.get_subcategories_for_category(best_category["id"])
            allowed_subcat_ids = {s.subcategory_id for s in allowed_subcats}
            subcat_preds = self._calculate_weighted_votes(neighbors, "subcategory_id", "subcategory_name", allowed_subcat_ids)
            
            if not subcat_preds and allowed_subcats:
                best_subcategory = {"id": allowed_subcats[0].subcategory_id, "name": allowed_subcats[0].subcategory_name, "confidence": 0.0}
            elif subcat_preds:
                best_subcategory = subcat_preds[0]

        return {
            "service": best_service,
            "service_offering": best_offering,
            "assignment_group": ag,
            "category": best_category,
            "subcategory": best_subcategory
        }
