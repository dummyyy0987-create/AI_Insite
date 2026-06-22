import asyncio
import httpx

async def test():
    async with httpx.AsyncClient(base_url="http://localhost:8000", timeout=30) as c:
        # 1. ServiceNow incident count
        r1 = await c.get("/api/v1/servicenow/incidents")
        incidents = r1.json()
        print(f"[ServiceNow] Incidents in mock DB: {len(incidents)}")
        if incidents:
            first = incidents[0]
            print(f"[ServiceNow] Sample: {first['number']} | {first['short_description'][:70]}")

        # 2. Taxonomy Prediction using ChromaDB
        r2 = await c.post("/api/v1/predict-taxonomy", json={
            "short_description": "VPN keeps disconnecting after 5 minutes",
            "description": "My Cisco AnyConnect VPN client disconnects automatically every few minutes. I am unable to maintain a stable connection to the corporate network while working from home."
        })
        pred = r2.json()
        if pred.get("error"):
            print(f"[Prediction] Error: {pred.get('message')}")
        else:
            svc = pred.get("service") or {}
            off = pred.get("service_offering") or {}
            cat = pred.get("category") or {}
            sub = pred.get("subcategory") or {}
            ag  = pred.get("assignment_group") or {}
            print(f"[Prediction] Service:          {svc.get('name', 'N/A')} ({svc.get('confidence', 0)*100:.1f}%)")
            print(f"[Prediction] Service Offering: {off.get('name', 'N/A')} ({off.get('confidence', 0)*100:.1f}%)")
            print(f"[Prediction] Category:         {cat.get('name', 'N/A')} ({cat.get('confidence', 0)*100:.1f}%)")
            print(f"[Prediction] Subcategory:      {sub.get('name', 'N/A')} ({sub.get('confidence', 0)*100:.1f}%)")
            print(f"[Prediction] Assignment Group: {ag.get('name', 'N/A')}")

asyncio.run(test())
