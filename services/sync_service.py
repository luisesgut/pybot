import httpx
from datetime import datetime, timezone
from config import SUPABASE_URL, SUPABASE_KEY, SAP_ORDERS_URL

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json"
}

async def sync_orders() -> dict:
    async with httpx.AsyncClient(timeout=120) as client:

        # 1. Obtener pedidos activos de SAP
        sap_resp = await client.get(SAP_ORDERS_URL)
        sap_resp.raise_for_status()
        active_pedidos = set(sap_resp.json()["ordenes"])
        print(f"[SAP] Pedidos activos: {len(active_pedidos)}")

        # 2. Obtener purchase_orders activas via RPC
        po_resp = await client.post(
            f"{SUPABASE_URL}/rest/v1/rpc/get_accepted_purchase_orders",
            headers=HEADERS,
            json={}
        )
        po_resp.raise_for_status()
        purchase_orders = po_resp.json()
        print(f"[Supabase] POs activas: {len(purchase_orders)}")

        # 3. Encontrar órfanas
        orphan_ids = []
        for po in purchase_orders:
            so = str(po.get("sales_order_number") or "").strip()
            if so.isdigit() and int(so) not in active_pedidos:
                orphan_ids.append(po["id"])
                print(f"  Órfana detectada: po={po['po_number']} SO={so}")

        # 4. Cerrarlas via RPC
        closed = 0
        if orphan_ids:
            patch_resp = await client.post(
                f"{SUPABASE_URL}/rest/v1/rpc/close_purchase_orders_by_ids",
                headers=HEADERS,
                json={"order_ids": orphan_ids}
            )
            patch_resp.raise_for_status()
            closed = patch_resp.json()

        print(f"[Supabase] Órfanas cerradas: {closed}")
        return {
            "success": True,
            "sap_active": len(active_pedidos),
            "orphans_closed": closed,
            "synced_at": datetime.now(timezone.utc).isoformat()
        }