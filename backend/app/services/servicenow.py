import httpx
import json
from pathlib import Path
from typing import Optional
from sqlalchemy import select
from app.core.logging import logger
from app.core.config import get_settings
from app.models.models import Incident, Service, ServiceOffering, Category, Subcategory, AssignmentGroup

settings = get_settings()
SEED_DATA_PATH = Path(__file__).resolve().parents[1] / "db" / "servicenow_db.json"

# ServiceNow Table API endpoints
TABLE_API_PATH = "/api/now/table/incident"

# Fields to request from ServiceNow (limits response size)
SN_FIELDS = ",".join([
    "sys_id", "number", "short_description", "description", "close_notes",
    "category", "subcategory", "assignment_group",
    "business_service", "service_offering",
    "u_service", "u_service_offering",
    "sys_created_on", "state", "priority"
])


class ServiceNowService:
    """
    Real ServiceNow REST API integration using the Table API.
    Authenticates via Basic Auth and performs CRUD operations on the incident table.
    """

    def __init__(self):
        self.instance_url = settings.SERVICENOW_INSTANCE_URL.rstrip("/")
        self.username = settings.SERVICENOW_USERNAME
        self.password = settings.SERVICENOW_PASSWORD

    @property
    def _base_url(self) -> str:
        return f"{self.instance_url}{TABLE_API_PATH}"

    @property
    def _auth(self) -> tuple:
        return (self.username, self.password)

    @property
    def _headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    def _is_configured(self) -> bool:
        """Check if ServiceNow credentials are configured."""
        return bool(
            self.instance_url
            and self.instance_url != "https://devXXXXX.service-now.com"
            and self.username
            and self.password
            and self.password != "your_password_here"
        )

    @staticmethod
    def _derive_priority(record: dict, index: int = 0) -> str:
        category = (record.get("category") or "").strip().lower()
        subcategory = (record.get("subcategory") or "").strip().lower()
        text_blob = f"{category} {subcategory}"

        if "security" in text_blob:
            return "1"
        if "access" in text_blob or "authentication" in text_blob or "password" in text_blob:
            return "2"
        if "network" in text_blob or "vpn" in text_blob or "database" in text_blob:
            return "2"
        if "hardware" in text_blob or "laptop" in text_blob or "printer" in text_blob:
            return "3"
        if "service request" in text_blob:
            return "4"
        return str(((index % 4) + 1))

    @staticmethod
    def _load_seed_records() -> list[dict]:
        if not SEED_DATA_PATH.exists():
            raise FileNotFoundError(f"Seed data file not found: {SEED_DATA_PATH}")
        with SEED_DATA_PATH.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    async def test_connection(self) -> dict:
        """
        Test connectivity to the ServiceNow instance.
        Returns status dict with connection health info.
        """
        if not self._is_configured():
            return {
                "connected": False,
                "status": "NOT_CONFIGURED",
                "message": "ServiceNow credentials not configured in .env file",
                "instance_url": self.instance_url or "Not set"
            }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    self._base_url,
                    auth=self._auth,
                    headers=self._headers,
                    params={"sysparm_limit": 1, "sysparm_fields": "sys_id"}
                )

                if response.status_code == 200:
                    content_type = response.headers.get("content-type", "")
                    if "text/html" in content_type or "Instance Hibernating" in response.text:
                        return {
                            "connected": False,
                            "status": "HIBERNATING",
                            "status_code": 200,
                            "message": "The ServiceNow developer instance is hibernating. Please wake it up at developer.servicenow.com",
                            "instance_url": self.instance_url
                        }
                    
                    try:
                        response.json()
                        return {
                            "connected": True,
                            "status": "ONLINE",
                            "status_code": 200,
                            "message": "Successfully connected to ServiceNow",
                            "instance_url": self.instance_url
                        }
                    except Exception:
                        return {
                            "connected": False,
                            "status": "INVALID_RESPONSE",
                            "status_code": 200,
                            "message": "ServiceNow returned an unexpected response (non-JSON). The instance might be hibernating or down.",
                            "instance_url": self.instance_url
                        }
                elif response.status_code == 401:
                    return {
                        "connected": False,
                        "status": "AUTH_FAILED",
                        "status_code": 401,
                        "message": "Authentication failed — check username/password in .env",
                        "instance_url": self.instance_url
                    }
                else:
                    return {
                        "connected": False,
                        "status": "ERROR",
                        "status_code": response.status_code,
                        "message": f"Unexpected response: HTTP {response.status_code}",
                        "instance_url": self.instance_url
                    }

        except httpx.ConnectError:
            return {
                "connected": False,
                "status": "UNREACHABLE",
                "message": f"Cannot reach {self.instance_url} — check the instance URL",
                "instance_url": self.instance_url
            }
        except httpx.TimeoutException:
            return {
                "connected": False,
                "status": "TIMEOUT",
                "message": "Connection timed out — the instance may be hibernating. Wake it at developer.servicenow.com",
                "instance_url": self.instance_url
            }
        except Exception as e:
            return {
                "connected": False,
                "status": "ERROR",
                "message": f"Connection error: {str(e)}",
                "instance_url": self.instance_url
            }

    async def get_all_incidents(self) -> list:
        """
        Fetch all incident records from the real ServiceNow instance.
        Uses the Table API: GET /api/now/table/incident
        """
        if not self._is_configured():
            logger.warning("servicenow_not_configured")
            return []

        try:
            all_incidents = []
            offset = 0
            batch_size = 100

            async with httpx.AsyncClient(timeout=30.0) as client:
                while True:
                    response = await client.get(
                        self._base_url,
                        auth=self._auth,
                        headers=self._headers,
                        params={
                            "sysparm_fields": SN_FIELDS,
                            "sysparm_limit": batch_size,
                            "sysparm_offset": offset,
                            "sysparm_query": "ORDERBYDESCsys_created_on"
                        }
                    )
                    response.raise_for_status()
                    content_type = response.headers.get("content-type", "")
                    if "text/html" in content_type or "Instance Hibernating" in response.text:
                        logger.warning("servicenow_instance_hibernating")
                        raise RuntimeError("The ServiceNow developer instance is hibernating. Please wake it up at developer.servicenow.com")
                    
                    try:
                        data = response.json()
                    except Exception as e:
                        logger.error("servicenow_parse_failed", error=str(e))
                        raise RuntimeError("Failed to parse JSON response from ServiceNow. The instance may be returning a maintenance/hibernating page.")
                    
                    records = data.get("result", [])

                    if not records:
                        break

                    # Normalize field names to match what the UI expects
                    for record in records:
                        normalized = self._normalize_incident(record)
                        all_incidents.append(normalized)

                    if len(records) < batch_size:
                        break

                    offset += batch_size

            logger.info("servicenow_fetched_incidents", count=len(all_incidents))
            return all_incidents

        except httpx.HTTPStatusError as e:
            logger.error("servicenow_fetch_failed", status=e.response.status_code, error=str(e))
            raise
        except Exception as e:
            logger.error("servicenow_fetch_failed", error=str(e))
            raise

    async def create_incident(self, data: dict) -> dict:
        """
        Create a new incident in the real ServiceNow instance.
        Uses the Table API: POST /api/now/table/incident
        """
        if not self._is_configured():
            raise ValueError("ServiceNow credentials not configured in .env")

        # Build the payload with ServiceNow field names
        payload = {
            "short_description": data.get("short_description", ""),
            "description": data.get("description", ""),
            "close_notes": data.get("close_notes") or data.get("resolution_notes", ""),
            "category": data.get("category", "Software"),
            "subcategory": data.get("subcategory", ""),
            "assignment_group": data.get("assignment_group", ""),
            "priority": data.get("priority", "3"),
        }

        # Add custom fields if provided (may not exist on all instances)
        if data.get("u_service"):
            payload["u_service"] = data["u_service"]
        if data.get("u_service_offering"):
            payload["u_service_offering"] = data["u_service_offering"]

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    self._base_url,
                    auth=self._auth,
                    headers=self._headers,
                    json=payload
                )
                response.raise_for_status()
                result = response.json().get("result", {})
                normalized = self._normalize_incident(result)

                logger.info("servicenow_incident_created",
                            sys_id=normalized["sys_id"],
                            number=normalized["number"])
                return normalized

        except httpx.HTTPStatusError as e:
            logger.error("servicenow_create_failed", status=e.response.status_code, error=str(e))
            raise
        except Exception as e:
            logger.error("servicenow_create_failed", error=str(e))
            raise

    async def delete_incident(self, sys_id: str) -> bool:
        """
        Delete an incident from ServiceNow by sys_id.
        Uses the Table API: DELETE /api/now/table/incident/{sys_id}
        """
        if not self._is_configured():
            raise ValueError("ServiceNow credentials not configured in .env")

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.delete(
                    f"{self._base_url}/{sys_id}",
                    auth=self._auth,
                    headers=self._headers
                )
                response.raise_for_status()
                logger.info("servicenow_incident_deleted", sys_id=sys_id)
                return True
        except Exception as e:
            logger.error("servicenow_delete_failed", sys_id=sys_id, error=str(e))
            return False

    async def clear_all(self):
        """
        Delete all incidents from the ServiceNow instance.
        Fetches all sys_ids, then deletes each one.
        """
        if not self._is_configured():
            logger.warning("servicenow_not_configured_for_clear")
            return

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                deleted = 0
                total_seen = 0
                offset = 0
                batch_size = 100

                while True:
                    response = await client.get(
                        self._base_url,
                        auth=self._auth,
                        headers=self._headers,
                        params={
                            "sysparm_fields": "sys_id",
                            "sysparm_limit": batch_size,
                            "sysparm_query": "ORDERBYsys_id"
                        }
                    )
                    response.raise_for_status()
                    records = response.json().get("result", [])
                    if not records:
                        break

                    total_seen += len(records)
                    for record in records:
                        sys_id = record.get("sys_id")
                        if not sys_id:
                            continue
                        del_resp = await client.delete(
                            f"{self._base_url}/{sys_id}",
                            auth=self._auth,
                            headers=self._headers
                        )
                        if del_resp.status_code in (200, 204):
                            deleted += 1

                    if len(records) < batch_size:
                        break

                logger.info("servicenow_cleared_all", deleted=deleted, total=total_seen)

        except Exception as e:
            logger.error("servicenow_clear_failed", error=str(e))
            raise

    async def reset_and_seed_from_json(self) -> int:
        if not self._is_configured():
            raise ValueError("ServiceNow credentials not configured in .env")

        seed_records = self._load_seed_records()
        await self.clear_all()

        created_count = 0
        async with httpx.AsyncClient(timeout=15.0) as client:
            for index, record in enumerate(seed_records):
                payload = {
                    "short_description": record.get("short_description", ""),
                    "description": record.get("description", ""),
                    "close_notes": record.get("close_notes", ""),
                    "category": record.get("category", "Software"),
                    "subcategory": record.get("subcategory", ""),
                    "assignment_group": record.get("assignment_group", ""),
                    "u_service": record.get("u_service", ""),
                    "u_service_offering": record.get("u_service_offering", ""),
                    "priority": record.get("priority") or self._derive_priority(record, index),
                }

                try:
                    response = await client.post(
                        self._base_url,
                        auth=self._auth,
                        headers=self._headers,
                        json=payload
                    )
                    response.raise_for_status()
                    created_count += 1
                except Exception as exc:
                    logger.warning(
                        "servicenow_seed_item_failed",
                        number=record.get("number", ""),
                        error=str(exc)
                    )

        logger.info("servicenow_seeded_from_json", created=created_count, total=len(seed_records))
        return created_count

    async def rebuild_from_json(self, db_session) -> dict:
        """
        Full rebuild flow:
        1. Clear ServiceNow incidents
        2. Seed exactly the local JSON records
        3. Sync ServiceNow into Postgres + ChromaDB
        4. Run clustering
        """
        seeded = await self.reset_and_seed_from_json()

        from app.api.servicenow import sync_from_servicenow
        sync_result = await sync_from_servicenow(db_session)

        from app.services.cluster_service import ClusterService
        cluster_service = ClusterService(db_session)
        cluster_result = await cluster_service.run_clustering()

        return {
            "seeded": seeded,
            "sync": sync_result,
            "clusters": cluster_result,
        }

    async def feed_postgres_incidents(self, db_session) -> int:
        """
        Feeds (migrates) existing Postgres seeded incidents into the real ServiceNow platform.
        Resolves relations to human-readable names, then POSTs each to ServiceNow.
        """
        if not self._is_configured():
            raise ValueError("ServiceNow credentials not configured in .env")

        # Fetch all incidents joined with taxonomy tables to retrieve human-readable names
        query = (
            select(
                Incident,
                Service.service_name,
                ServiceOffering.offering_name,
                Category.category_name,
                Subcategory.subcategory_name,
                AssignmentGroup.assignment_group_name
            )
            .join(Service, Incident.service_id == Service.service_id)
            .join(ServiceOffering, Incident.offering_id == ServiceOffering.offering_id)
            .join(Category, Incident.category_id == Category.category_id)
            .join(Subcategory, Incident.subcategory_id == Subcategory.subcategory_id)
            .outerjoin(AssignmentGroup, Incident.assignment_group_id == AssignmentGroup.assignment_group_id)
        )

        result = await db_session.execute(query)
        rows = result.all()

        if not rows:
            logger.warning("servicenow_feed_no_records")
            return 0

        # Clear existing ServiceNow incidents before feeding
        await self.clear_all()

        created_count = 0

        async with httpx.AsyncClient(timeout=15.0) as client:
            for row in rows:
                inc, s_name, o_name, c_name, sc_name, ag_name = row

                payload = {
                    "short_description": inc.short_description,
                    "description": inc.description,
                    "close_notes": inc.resolution_notes or "",
                    "category": c_name,
                    "subcategory": sc_name,
                    "assignment_group": ag_name or "L1 Service Desk",
                    "priority": self._derive_priority({
                        "category": c_name,
                        "subcategory": sc_name,
                    }),
                }

                try:
                    response = await client.post(
                        self._base_url,
                        auth=self._auth,
                        headers=self._headers,
                        json=payload
                    )
                    response.raise_for_status()
                    created_count += 1
                except httpx.HTTPStatusError as e:
                    logger.warning("servicenow_feed_item_failed",
                                   incident_id=inc.incident_id,
                                   status=e.response.status_code,
                                   error=str(e))
                    continue
                except Exception as e:
                    logger.warning("servicenow_feed_item_failed",
                                   incident_id=inc.incident_id,
                                   error=str(e))
                    continue

        logger.info("servicenow_fed_from_postgres", created=created_count, total=len(rows))
        return created_count

    def _normalize_incident(self, record: dict) -> dict:
        """
        Normalize a ServiceNow API response record to the format expected by our UI.
        Handles both standard and custom field names gracefully.
        """
        # For u_service: prefer custom field, fall back to business_service display value
        u_service = (
            record.get("u_service", "")
            or self._extract_display_value(record.get("business_service", ""))
            or ""
        )

        # For u_service_offering: prefer custom field, fall back to service_offering display value
        u_service_offering = (
            record.get("u_service_offering", "")
            or self._extract_display_value(record.get("service_offering", ""))
            or ""
        )

        return {
            "sys_id": record.get("sys_id", ""),
            "number": record.get("number", ""),
            "short_description": record.get("short_description", ""),
            "description": record.get("description", ""),
            "close_notes": record.get("close_notes", ""),
            "u_service": u_service,
            "u_service_offering": u_service_offering,
            "category": record.get("category", ""),
            "subcategory": record.get("subcategory", ""),
            "assignment_group": self._extract_display_value(record.get("assignment_group", "")),
            "sys_created_on": record.get("sys_created_on", ""),
            "state": record.get("state", ""),
            "priority": record.get("priority", "")
        }

    @staticmethod
    def _extract_display_value(field_value) -> str:
        """
        ServiceNow returns reference fields as either:
        - A string (the sys_id of the referenced record)
        - A dict with 'display_value' and 'value' (when using sysparm_display_value)
        This helper extracts the human-readable value.
        """
        if isinstance(field_value, dict):
            return field_value.get("display_value", field_value.get("value", ""))
        return str(field_value) if field_value else ""


# Singleton Instance
servicenow_service = ServiceNowService()
