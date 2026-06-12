import json
import logging
import uuid
from datetime import datetime, timedelta
from ..intelligence.llm_engine import llm
from ..utils.database import get_db_connection

logger = logging.getLogger(__name__)


class OptimizerAgent:
    def __init__(self):
        self.system_prompt = """You are the Financial & Maintenance Optimizer Agent for IRIS.
Your job is to generate a 'Maintenance ROI Card' comparing the cost of acting immediately vs delaying.
You will be provided with the machine's direct costs, cascade risk (impact on other machines), and prediction confidence.
You must output a highly professional financial analysis.
"""
        self.CATASTROPHIC_PENALTY_MULTIPLIER = 3.5

    def _get_cascade_risk(self, equipment_id: str, downtime_hours: float) -> dict:
        """Calculates the total cascade downtime cost for all downstream machines."""
        cascade_cost = 0.0
        affected_machines = []
        try:
            from ..utils.database import get_db
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT m.downstream_equipment_id, m.impact_factor, e.name, e.downtime_cost_per_hour
                    FROM machine_dependencies m
                    JOIN equipment e ON m.downstream_equipment_id = e.equipment_id
                    WHERE m.upstream_equipment_id = ?
                ''', (equipment_id,))
                dependencies = cursor.fetchall()

            for dep in dependencies:
                cost = dep["downtime_cost_per_hour"] * downtime_hours * dep["impact_factor"]
                cascade_cost += cost
                affected_machines.append({
                    "id": dep["downstream_equipment_id"],
                    "name": dep["name"],
                    "impact": dep["impact_factor"],
                    "cascade_cost": cost
                })

            return {"total_cascade_cost": cascade_cost, "affected_machines": affected_machines}
        except Exception as e:
            logger.error(f"Failed to calculate cascade risk: {e}")
            return {"total_cascade_cost": 0.0, "affected_machines": []}

    def _execute_action(self, equipment_id: str, recommendation: str, spares: list, equipment_cost: float) -> dict:
        """
        Autonomously executes the recommendation by writing to the database.
        Returns an execution log describing what IRIS did.
        """
        execution_log = {}
        tomorrow_8am = (datetime.now() + timedelta(days=1)).replace(
            hour=8, minute=0, second=0, microsecond=0
        ).isoformat()

        try:
            from ..utils.database import get_db
            with get_db() as conn:
                cursor = conn.cursor()

                if "Act Now" in recommendation:
                    # Create a HIGH priority work order scheduled for tomorrow 08:00
                    wo_id = f"WO-{uuid.uuid4().hex[:6].upper()}"
                    cursor.execute('''
                        INSERT INTO work_orders (wo_id, equipment_id, priority, scheduled_for, status)
                        VALUES (?, ?, 'HIGH', ?, 'open')
                    ''', (wo_id, equipment_id, tomorrow_8am))
                    conn.commit()
                    execution_log = {
                        "action": "work_order_created",
                        "wo_id": wo_id,
                        "scheduled_for": tomorrow_8am,
                        "message": f"IRIS has automatically created Work Order #{wo_id} scheduled for Tomorrow at 08:00 AM."
                    }
                    logger.info(f"Auto-created work order {wo_id} for {equipment_id}")

                elif "Awaiting Parts" in recommendation:
                    # Find the first out-of-stock part and raise a PO
                    out_of_stock = [s for s in spares if s["current_stock"] == 0]
                    if out_of_stock:
                        part = out_of_stock[0]
                        po_id = f"PO-{uuid.uuid4().hex[:6].upper()}"
                        total_cost = part.get("unit_cost_inr", equipment_cost * 0.1)
                        cursor.execute('''
                            INSERT INTO purchase_orders (po_id, equipment_id, part_id, quantity, total_cost, status)
                            VALUES (?, ?, ?, 1, ?, 'pending')
                        ''', (po_id, equipment_id, part["part_id"], total_cost))
                        conn.commit()
                        execution_log = {
                            "action": "purchase_order_raised",
                            "po_id": po_id,
                            "part_name": part["name"],
                            "message": f"IRIS has automatically raised Purchase Order #{po_id} for 1x {part['name']} from supplier."
                        }
                        logger.info(f"Auto-raised PO {po_id} for part {part['part_id']}")
                    else:
                        execution_log = {"action": "none", "message": "No out-of-stock parts found to procure."}

                else:
                    execution_log = {"action": "none", "message": "Risk acceptable. No autonomous action taken."}

        except Exception as e:
            logger.error(f"Execution failed for {equipment_id}: {e}")
            execution_log = {"action": "error", "message": f"Execution failed: {str(e)}"}

        return execution_log

    async def generate_roi_card(self, equipment_id: str, rul_days: float, confidence: float, scenario: str = "default") -> dict:
        """Calculates financial risk, executes autonomous action, and generates ROI card."""
        try:
            from ..utils.database import get_db
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT name, criticality, downtime_cost_per_hour, base_repair_cost
                    FROM equipment WHERE equipment_id = ?
                ''', (equipment_id,))
                eq = cursor.fetchone()

                if not eq:
                    return {"error": f"Equipment {equipment_id} not found."}

                cursor.execute('''
                    SELECT part_id, name, current_stock, lead_time_days, unit_cost_inr
                    FROM spare_parts
                    WHERE applicable_equipment LIKE ?
                ''', (f"%{equipment_id}%",))
                spares = [dict(r) for r in cursor.fetchall()]
            eq = dict(eq)

            # --- Financial Logic ---
            planned_downtime_hours = 8.0
            act_now_direct_cost = eq["base_repair_cost"] + (eq["downtime_cost_per_hour"] * planned_downtime_hours)

            p_failure = 0.95 if rul_days <= 7 else 0.20
            adjusted_p_failure = (confidence * p_failure) + ((1.0 - confidence) * 0.5)

            unplanned_downtime_hours = 48.0
            catastrophic_repair_cost = eq["base_repair_cost"] * self.CATASTROPHIC_PENALTY_MULTIPLIER
            unplanned_direct_cost = catastrophic_repair_cost + (eq["downtime_cost_per_hour"] * unplanned_downtime_hours)

            cascade_planned = self._get_cascade_risk(equipment_id, planned_downtime_hours)
            cascade_unplanned = self._get_cascade_risk(equipment_id, unplanned_downtime_hours)

            act_now_total = act_now_direct_cost + cascade_planned["total_cascade_cost"]
            wait_total_risk = (unplanned_direct_cost + cascade_unplanned["total_cascade_cost"]) * adjusted_p_failure

            has_spares = any(s["current_stock"] > 0 for s in spares)
            max_lead_time = max([s["lead_time_days"] for s in spares], default=0) if not has_spares and spares else 0

            if not has_spares and spares:
                recommendation = f"Wait {max_lead_time} Days (Awaiting Parts)"
            elif wait_total_risk < act_now_total:
                recommendation = "Monitor (Risk Acceptable)"
            else:
                recommendation = "Act Now"

            # --- Autonomous Execution ---
            execution_log = self._execute_action(equipment_id, recommendation, spares, eq["base_repair_cost"])

            financial_data = {
                "equipment": eq,
                "rul_days": rul_days,
                "confidence": confidence,
                "act_now_cost": act_now_total,
                "wait_cost_risk": wait_total_risk,
                "cascade_machines_affected": len(cascade_unplanned["affected_machines"]),
                "spares_in_stock": has_spares,
                "recommendation": recommendation,
                "autonomous_action": execution_log
            }

            prompt = f"""
Generate a 'Maintenance ROI Card' using this financial data:
{json.dumps(financial_data, indent=2)}

Respond to this query context if relevant: {scenario}

IMPORTANT: All currency values must be displayed in Indian Rupees (₹), not dollars ($).
Use Indian number formatting: ₹2,79,21,550 or shorthand like ₹2.79Cr where appropriate.

IMPORTANT: The autonomous_action field contains what IRIS already executed. 
Include this in your response verbatim: "{execution_log.get('message', '')}"

Format output strictly as JSON with:
- "card": ASCII ROI card string
- "analysis": brief explanation mentioning cascade risk and confidence-weighting
- "recommendation_summary": one sentence
- "execution_summary": the autonomous action message verbatim
"""

            result = await llm.extract_json(prompt, system_instruction=self.system_prompt)
            if not result:
                # Fallback if Groq API fails to return valid JSON
                fallback_card = f"""
```text
+----------------------------------------------------+
| MAINTENANCE ROI CARD - {equipment_id}
+----------------------------------------------------+
| Act Now Cost:        ₹{act_now_total:,.2f}
| Wait Risk Cost:      ₹{wait_total_risk:,.2f}
| Cascade Machines:    {len(cascade_unplanned['affected_machines'])}
+----------------------------------------------------+
| Recommendation: {recommendation}
+----------------------------------------------------+
```
"""
                return {
                    "financial_data": financial_data,
                    "roi_card": fallback_card,
                    "analysis": f"Based on financial risk calculations, acting now costs ₹{act_now_total:,.2f} while the weighted cascading risk of waiting is ₹{wait_total_risk:,.2f}.",
                    "recommendation": recommendation,
                    "execution_summary": execution_log.get("message", "")
                }
            return {
                "financial_data": financial_data,
                "roi_card": result.get("card", ""),
                "analysis": result.get("analysis", ""),
                "recommendation": result.get("recommendation_summary", recommendation),
                "execution_summary": execution_log.get("message", "")
            }

        except Exception as e:
            logger.error(f"Optimizer failed: {e}")
            return {"error": str(e)}


optimizer = OptimizerAgent()
