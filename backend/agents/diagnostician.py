import json
from ..intelligence.llm_engine import llm
from ..intelligence.knowledge_graph import kg
from ..intelligence.rag_pipeline import rag
import logging

logger = logging.getLogger(__name__)

class DiagnosticianAgent:
    def __init__(self):
        self.system_prompt = """
        You are the Diagnostician Agent for an industrial steel plant.
        Your job is to analyze equipment symptoms and sensor data to diagnose faults and identify root causes.
        Use the provided Knowledge Graph data, historical incidents, and relevant manuals to formulate your diagnosis.
        Return your diagnosis in structured JSON format with confidence scores.
        """
        
    async def diagnose(self, equipment_id: str, symptoms_desc: str, context: dict = None) -> dict:
        if not context or "recent_readings" not in context:
            if not context:
                context = {}
            try:
                from ..utils.database import get_db
                with get_db() as conn:
                    cursor = conn.cursor()
                    # Decreased LIMIT from 200 to 20 to avoid 413 Payload Too Large on 8B model
                    cursor.execute('''
                        SELECT sensor_id, value, timestamp 
                        FROM sensor_readings 
                        WHERE equipment_id = ? 
                        ORDER BY timestamp DESC LIMIT 20
                    ''', (equipment_id,))
                    rows = cursor.fetchall()
                    context["recent_readings"] = [dict(r) for r in rows]
            except Exception as e:
                logger.error(f"Diagnostician DB error: {e}")
                context["error"] = f"Could not fetch sensor data: {e}"
                
        extraction_prompt = f"Extract key symptoms from this description: '{symptoms_desc}'. Return JSON list of symptom names."
        extracted = await llm.extract_json(extraction_prompt)
        symptom_list = extracted if isinstance(extracted, list) else extracted.get("symptoms", []) if isinstance(extracted, dict) else []
        
        kg_faults = []
        for sym in symptom_list:
            faults = kg.get_faults_for_symptom(sym)
            kg_faults.extend(faults)
            
        unique_faults = {}
        for f in kg_faults:
            if f["id"] not in unique_faults or f["confidence"] > unique_faults[f["id"]]["confidence"]:
                unique_faults[f["id"]] = f
        top_faults = sorted(unique_faults.values(), key=lambda x: x["confidence"], reverse=True)[:3]
        
        docs = rag.search(symptoms_desc, n_results=2)
        doc_context = "\n".join([d["document"] for d in docs])
        
        kg_suggestions_clean = [{"fault": f["name"], "confidence": f["confidence"]} for f in top_faults]
        
        synthesis_prompt = f"""
        Equipment: {equipment_id}
        Symptoms: {symptoms_desc}
        Current Sensor Context: {json.dumps(context or {})}
        Knowledge Graph Suggestions: {json.dumps(kg_suggestions_clean)}
        Manual Context: {doc_context}
        
        Provide a JSON response with:
        - "primary_fault": The most likely fault name
        - "confidence": percentage 0-100
        - "root_cause": Probable root cause
        - "reasoning": 2-3 sentences explaining why
        - "suggested_actions": list of immediate steps
        """
        
        diagnosis = await llm.extract_json(synthesis_prompt, system_instruction=self.system_prompt)
        if not diagnosis:
             diagnosis = {
                 "primary_fault": "Unknown Fault",
                 "confidence": 50,
                 "root_cause": "Requires further inspection",
                 "reasoning": "Could not confidently determine fault from available data.",
                 "suggested_actions": ["Inspect equipment manually", "Check sensor calibration"]
             }
             
        diagnosis["sources"] = [d["metadata"]["source"] for d in docs if "metadata" in d and d["metadata"]]
        return diagnosis

diagnostician = DiagnosticianAgent()
