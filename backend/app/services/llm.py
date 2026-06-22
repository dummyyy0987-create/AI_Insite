import json
import logging
import asyncio
from typing import List, Dict, Any
import httpx
from app.core.config import get_settings

logger = logging.getLogger(__name__)

async def generate_cluster_metadata(representative_incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Call the Groq LLM to generate a cluster name and metadata with 429 retries.
    The prompt is built from a list of representative incident dicts.
    Returns a JSON dict with keys: cluster_name, summary, root_cause,
    suggested_assignment_group, confidence.
    """
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        logger.error("Groq API key not configured")
        raise RuntimeError("Groq API key missing")

    # Build a concise prompt
    incident_str = "\n\n".join([
        f"Incident {i+1}:\nDescription: {inc.get('description','')}\nShort description: {inc.get('short_description','')}\nCategory: {inc.get('category')}\nSubcategory: {inc.get('subcategory')}"
        for i, inc in enumerate(representative_incidents)
    ])

    prompt = (
        "You are an IT service desk taxonomy expert. Given the following representative incidents, "
        "generate a concise, human‑readable cluster name, a short summary, the probable root cause, a suggested assignment group, "
        "and a confidence score (0-1). Return a JSON object with the exact keys: "
        "cluster_name, summary, root_cause, suggested_assignment_group, confidence.\n\n"
        f"Representative incidents:\n{incident_str}\n"
    )

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 500,
        "response_format": {"type": "json_object"},
    }

    max_retries = 5
    base_delay = 2.0

    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(max_retries):
            try:
                response = await client.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                result = json.loads(content)
                return result
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429 and attempt < max_retries - 1:
                    retry_after = exc.response.headers.get("retry-after")
                    delay = float(retry_after) if retry_after and retry_after.replace('.', '', 1).isdigit() else (base_delay * (2 ** attempt))
                    logger.warning(f"Metadata LLM call got 429, retrying in {delay} seconds (attempt {attempt+1}/{max_retries})...")
                    await asyncio.sleep(delay)
                    continue
                logger.error(f"Metadata LLM call HTTP error: {exc}")
                raise
            except Exception as e:
                logger.error(f"Metadata LLM call failed: {e}")
                raise
    raise RuntimeError("Metadata LLM call retries exhausted")

async def get_incident_field_weights(
    description: str,
    short_description: str,
    category_name: str,
    subcategory_name: str
) -> Dict[str, float]:
    """Call the LLM to analyze the incident and return weightages for:
    description, subdescription (short_description), category, and subcategory.
    The weights must sum to exactly 1.0. Supports 429 rate limit retries.
    """
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        logger.error("Groq API key not configured")
        raise RuntimeError("Groq API key missing")

    prompt = (
        "You are an AI that determines the importance of different fields in an IT support incident for the purpose of clustering/similarity analysis.\n"
        "The four fields are:\n"
        f"1. Description: {description}\n"
        f"2. Subdescription (Short Description): {short_description}\n"
        f"3. Category: {category_name}\n"
        f"4. Subcategory: {subcategory_name}\n\n"
        "Based on the specific content of this incident, allocate a weight between 0.0 and 1.0 to each of these four fields representing how much useful/distinctive information it contains for clustering.\n"
        "For example, if the description is very generic but the subcategory is extremely specific, the subcategory should have a higher weight. Conversely, if the category and subcategory are generic but the description contains unique details of the issue, the description should have a higher weight.\n"
        "The four weights must sum to exactly 1.0.\n"
        "Return a JSON object with the exact keys:\n"
        "description_weight, subdescription_weight, category_weight, subcategory_weight"
    )

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 150,
        "response_format": {"type": "json_object"},
    }

    max_retries = 5
    base_delay = 2.0

    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(max_retries):
            try:
                response = await client.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                result = json.loads(content)
                
                # Ensure they are floats and exist
                weights = {
                    "description_weight": float(result.get("description_weight", 0.25)),
                    "subdescription_weight": float(result.get("subdescription_weight", 0.25)),
                    "category_weight": float(result.get("category_weight", 0.25)),
                    "subcategory_weight": float(result.get("subcategory_weight", 0.25)),
                }
                # Normalize to ensure they sum to exactly 1.0
                total = sum(weights.values())
                if total > 0:
                    weights = {k: v / total for k, v in weights.items()}
                else:
                    weights = {k: 0.25 for k in weights}
                return weights
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429 and attempt < max_retries - 1:
                    retry_after = exc.response.headers.get("retry-after")
                    delay = float(retry_after) if retry_after and retry_after.replace('.', '', 1).isdigit() else (base_delay * (2 ** attempt))
                    logger.warning(f"Weights LLM call got 429, retrying in {delay} seconds (attempt {attempt+1}/{max_retries})...")
                    await asyncio.sleep(delay)
                    continue
                logger.error(f"Failed to call LLM for weights: {exc}")
                break
            except Exception as e:
                logger.error(f"Failed to parse LLM weights response: {e}")
                break

    # Return uniform fallback if all retries fail
    return {
        "description_weight": 0.25,
        "subdescription_weight": 0.25,
        "category_weight": 0.25,
        "subcategory_weight": 0.25,
    }


async def generate_super_cluster_name(child_cluster_names: List[str], representative_incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Call the Groq LLM to generate a super-cluster name and summary.
    Returns a JSON dict with keys: super_cluster_name, summary.
    """
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        logger.error("Groq API key not configured")
        raise RuntimeError("Groq API key missing")

    child_clusters_str = ", ".join([f"'{name}'" for name in child_cluster_names])
    
    incident_str = "\n\n".join([
        f"Incident {i+1}:\nDescription: {inc.get('description','')}\nShort description: {inc.get('short_description','')}\nCategory: {inc.get('category')}\nSubcategory: {inc.get('subcategory')}"
        for i, inc in enumerate(representative_incidents)
    ])

    prompt = (
        "You are an IT service desk taxonomy expert. You are grouping closely related sub-clusters into a parent super-cluster.\n"
        f"Child clusters: {child_clusters_str}\n\n"
        f"Some representative incidents from these clusters:\n{incident_str}\n\n"
        "Generate a professional, high-level, and clean parent category name (super-cluster name) and a brief summary. "
        "The super-cluster name should group these sub-clusters naturally (e.g., 'Laptop Hardware Issues' or 'VPN Connectivity Issues'). "
        "Return a JSON object with the exact keys: super_cluster_name, summary."
    )

    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 300,
        "response_format": {"type": "json_object"},
    }

    max_retries = 5
    base_delay = 2.0

    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(max_retries):
            try:
                response = await client.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"]
                result = json.loads(content)
                return result
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429 and attempt < max_retries - 1:
                    retry_after = exc.response.headers.get("retry-after")
                    delay = float(retry_after) if retry_after and retry_after.replace('.', '', 1).isdigit() else (base_delay * (2 ** attempt))
                    logger.warning(f"Super-cluster metadata LLM call got 429, retrying in {delay} seconds (attempt {attempt+1}/{max_retries})...")
                    await asyncio.sleep(delay)
                    continue
                logger.error(f"Super-cluster metadata LLM call HTTP error: {exc}")
                raise
            except Exception as e:
                logger.error(f"Super-cluster metadata LLM call failed: {e}")
                raise
    raise RuntimeError("Super-cluster metadata LLM call retries exhausted")

