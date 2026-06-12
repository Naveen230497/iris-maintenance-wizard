from ..intelligence.fmea_engine import fmea
from ..intelligence.llm_engine import llm
from ..intelligence.rag_pipeline import rag
from ..utils.database import get_db_connection
import json
import logging

logger = logging.getLogger(__name__)

class AdvisorAgent:
    def __init__(self):
        self.system_prompt = "You are the Advisor Agent. You take diagnoses and predictions, compute risk, and generate actionable maintenance plans."
        
    async def generate_plan(self, equipment_id: str, diagnosis: dict, prediction: dict, equipment_context: dict = None) -> dict:
        severity = 5
        occurrence = 5
        detection = 5
        
        if equipment_context and equipment_context.get("equipment"):
            crit = equipment_context["equipment"].get("criticality", "medium")
            severity = 9 if crit == "critical" else 7 if crit == "high" else 5 if crit == "medium" else 3
            
        fault_name = diagnosis.get("primary_fault", "unknown_fault")
        
        # Determine occurrence based on prediction history if available
        if prediction and prediction.get("rul_days", -1) != -1:
            if prediction.get("rul_days") < 7:
                occurrence = 9
            elif prediction.get("rul_days") < 30:
                occurrence = 7
                
        # Determine detection based on sensor confidence
        if diagnosis.get("confidence", 0) > 85:
            detection = 2 # highly detectable
        elif diagnosis.get("confidence", 0) > 60:
            detection = 5
        else:
            detection = 8
            
        risk = fmea.compute_risk(severity, occurrence, detection)
        
        # Spare parts lookup
        spares = []
        try:
            from ..utils.database import get_db
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT name, current_stock, warehouse_location 
                    FROM spare_parts 
                    WHERE applicable_equipment LIKE ?
                ''', (f"%{equipment_id}%",))
                rows = cursor.fetchall()
                spares = [dict(r) for r in rows]
        except Exception as e:
            logger.error(f"Spare parts lookup failed: {e}")
        
        docs = rag.search(f"How to repair or replace {fault_name} for {equipment_id}", n_results=1)
        
        prompt = f"""
        Equipment: {equipment_id}
        Diagnosis: {json.dumps(diagnosis)}
        Prediction: {json.dumps(prediction)}
        Risk Assessment (RPN = {risk['rpn']}): {json.dumps(risk)}
        Available Spares: {json.dumps(spares)}
        SOP Context: {json.dumps([d["document"] for d in docs])}
        
        Provide a JSON response with:
        - "urgency": (Immediate / Within 3 days / Next Outage)
        - "risk_level": (Low / Medium / High / Critical)
        - "maintenance_plan": [list of specific steps]
        - "spares_required": [list of potential spare parts, indicating if they are in stock based on Available Spares]
        """
        
        plan = await llm.extract_json(prompt, system_instruction=self.system_prompt)
        if not plan:
             plan = {
                 "urgency": "Review Required",
                 "risk_level": risk["level"],
                 "maintenance_plan": ["Schedule manual inspection"],
                 "spares_required": []
             }
        
        plan["risk_details"] = risk
        return plan

advisor = AdvisorAgent()
