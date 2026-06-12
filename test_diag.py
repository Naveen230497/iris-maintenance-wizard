import asyncio
import json
import logging
from backend.agents.diagnostician import diagnostician

logging.basicConfig(level=logging.DEBUG)

async def main():
    print("Testing diagnostician for HSM-FM-003...")
    context = {}
    try:
        from backend.utils.database import get_db
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT sensor_id, value, timestamp 
                FROM sensor_readings 
                WHERE equipment_id = ? 
                ORDER BY timestamp DESC LIMIT 200
            ''', ("HSM-FM-003",))
            rows = cursor.fetchall()
            context["recent_readings"] = [dict(r) for r in rows]
            print(f"Fetched {len(context['recent_readings'])} rows.")
    except Exception as e:
        print(f"DB Error: {e}")
        
    diag = await diagnostician.diagnose("HSM-FM-003", "Diagnose HSM-FM-003", context)
    print(json.dumps(diag, indent=2))

if __name__ == "__main__":
    asyncio.run(main())
