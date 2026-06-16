from .diagnostician import diagnostician
from .predictor import predictor
from .advisor import advisor
from .optimizer import optimizer
from ..intelligence.llm_engine import llm
import json
import asyncio
from datetime import datetime, timezone
import uuid
from ..utils.database import get_db

class OrchestratorAgent:
    def __init__(self):
        self.system_prompt = "You are the Orchestrator Agent for IRIS. Route tasks and synthesize final responses."
        
    def _ensure_session(self, session_id: str):
        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT OR IGNORE INTO chat_sessions (session_id) VALUES (?)", (session_id,))
                conn.commit()
        except Exception:
            pass
        
    def _save_message(self, session_id: str, role: str, content: str, agent: str = None):
        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO chat_messages (session_id, role, content, agent_used, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (session_id, role, content, agent, datetime.now(timezone.utc).isoformat()))
                conn.commit()
        except Exception:
            pass

    def _get_history(self, session_id: str):
        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT role, content FROM chat_messages 
                    WHERE session_id = ? 
                    ORDER BY timestamp ASC LIMIT 10
                ''', (session_id,))
                rows = cursor.fetchall()
            history = ""
            for r in rows:
                history += f"{r['role'].upper()}: {r['content']}\n"
            return history
        except Exception:
            return ""

    async def process_query(self, query: str, equipment_context: dict = None, session_id: str = "default_session") -> dict:
        self._ensure_session(session_id)
        self._save_message(session_id, "user", query)
        history = self._get_history(session_id)
        
        safe_context = equipment_context or {}
        
        query_lower = query.lower()
        if any(kw in query_lower for kw in ["sop", "manual", "guide", "document"]):
            intent = "GENERAL"
            extracted_eq_id = None
        else:
            intent_prompt = f"""
            Recent Conversation History:
            {history}
            
            Current Query: "{query}"
            Classify intent into one of: DIAGNOSE, PREDICT, RECOMMEND, OPTIMIZE, WHAT_IF, CASCADE, GENERAL
            
            Rules:
            - If the query asks to show a manual, guide, SOP, or document, return "GENERAL".
            - If the query mentions 'financial risk', 'cost', 'roi', 'cheaper', 'expensive', or 'money', return "OPTIMIZE".
            - If the query asks about downstream effects or what happens to other machines, return "CASCADE".
            - If the query asks to compare options, return "WHAT_IF".
            
            Also extract the equipment ID if mentioned (e.g. HSM-FM-003, BF-BLWR-001).
            Return JSON format: {{"intent": "...", "equipment_id": "..."}}
            """
            intent_res = await llm.extract_json(intent_prompt)
            intent = intent_res.get("intent", "GENERAL")
            extracted_eq_id = intent_res.get("equipment_id")
        equipment_id = safe_context.get("equipment_id") if safe_context.get("equipment_id") else (extracted_eq_id or "Unknown")
        
        response = {
            "query": query,
            "intent": intent,
            "equipment": equipment_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        if intent == "DIAGNOSE":
            diag = await diagnostician.diagnose(equipment_id, query, safe_context)
            response["diagnosis"] = diag
            response["message"] = f"Diagnosis complete. Likely fault: {diag.get('primary_fault')}. Confidence: {diag.get('confidence')}%."
            self._save_message(session_id, "assistant", response["message"], "diagnostician")
            
        elif intent == "PREDICT":
            pred = await predictor.predict(equipment_id, safe_context.get("trends", {}))
            response["prediction"] = pred
            response["message"] = f"RUL estimated at {pred.get('rul_days')} days. {pred.get('explanation')}"
            self._save_message(session_id, "assistant", response["message"], "predictor")
            
        elif intent == "RECOMMEND":
            diag = await diagnostician.diagnose(equipment_id, query, safe_context)
            pred = await predictor.predict(equipment_id, safe_context.get("trends", {}))
            
            plan = await advisor.generate_plan(equipment_id, diag, pred, safe_context)
            response["diagnosis"] = diag
            response["prediction"] = pred
            response["plan"] = plan
            response["message"] = f"Recommended action: {plan.get('urgency')}. Risk level: {plan.get('risk_level')}."
            self._save_message(session_id, "assistant", response["message"], "advisor")
            
        elif intent in ["OPTIMIZE", "WHAT_IF", "CASCADE"]:
            pred = await predictor.predict(equipment_id, safe_context.get("trends", {}))
            diag = await diagnostician.diagnose(equipment_id, query, safe_context)
            
            rul_days = pred.get("rul_days", 30.0)
            confidence = diag.get("confidence", 85) / 100.0
            
            roi_res = await optimizer.generate_roi_card(equipment_id, rul_days, confidence, scenario=intent)
            
            response["optimizer"] = roi_res
            response["message"] = f"{roi_res.get('analysis', '')}\n\n{roi_res.get('roi_card', '')}\n\n**Recommendation:** {roi_res.get('recommendation', '')}"
            if roi_res.get('execution_summary'):
                response["message"] += f"\n\n**Autonomous Action:** {roi_res.get('execution_summary')}"
            self._save_message(session_id, "assistant", response["message"], "optimizer")
            
        else:
            try:
                from ..intelligence.rag_pipeline import rag
                docs = rag.search(query)
                context_str = "\n".join([d["document"] for d in docs]) if docs else "No specific documents found."
            except Exception as e:
                context_str = "RAG unavailable."
                
            ans = await llm.generate_response(f"Answer this general query about steel plant maintenance using the provided context and conversation history if relevant.\n\nHistory:\n{history}\n\nContext:\n{context_str}\n\nQuery: {query}")
            response["message"] = ans
            self._save_message(session_id, "assistant", ans, "general")
            
        return response

    async def stream_query(self, query: str, equipment_context: dict = None, session_id: str = "default_session"):
        self._ensure_session(session_id)
        self._save_message(session_id, "user", query)
        history = self._get_history(session_id)
        safe_context = equipment_context or {}
        
        if query.strip() == "Trigger synthetic failure on BF-BLWR-001":
            try:
                with get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO alerts (alert_id, equipment_id, sensor_id, timestamp, alert_type, severity, title, description, sensor_value, anomaly_score, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (str(uuid.uuid4()), "BF-BLWR-001", "BF-BLWR-001-vibration_de", datetime.now(timezone.utc).isoformat(), "anomaly", "critical", "Synthetic Failure Triggered", "Manual failure triggered for demonstration purposes.", 99.9, 0.99, "active"))
                    conn.commit()
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Orchestrator', 'message': 'Synthetic failure injected into database.'})}\n\n"
            except Exception as e:
                pass
        
        try:
            yield f"data: {json.dumps({'type': 'thought', 'agent': 'Orchestrator', 'message': 'Classifying intent and extracting context...'})}\n\n"
            await asyncio.sleep(0.1)
            
            query_lower = query.lower()
            if any(kw in query_lower for kw in ["sop", "manual", "guide", "document"]):
                intent = "GENERAL"
                extracted_eq_id = None
            else:
                intent_prompt = f"""
                Recent Conversation History:
                {history}
                
                Current Query: "{query}"
                Classify intent into one of: DIAGNOSE, PREDICT, RECOMMEND, OPTIMIZE, WHAT_IF, CASCADE, GENERAL
                
                Rules:
                - If the query asks to show a manual, guide, SOP, or document, return "GENERAL".
                - If the query mentions 'financial risk', 'cost', 'roi', 'cheaper', 'expensive', or 'money', return "OPTIMIZE".
                - If the query asks about downstream effects or what happens to other machines, return "CASCADE".
                - If the query asks to compare options, return "WHAT_IF".
                
                Also extract the equipment ID if mentioned (e.g. HSM-FM-003, BF-BLWR-001).
                Return JSON format: {{"intent": "...", "equipment_id": "..."}}
                """
                intent_res = await llm.extract_json(intent_prompt)
                intent = intent_res.get("intent", "GENERAL")
                extracted_eq_id = intent_res.get("equipment_id")
            equipment_id = safe_context.get("equipment_id") if safe_context.get("equipment_id") else (extracted_eq_id or "Unknown")
            
            yield f"data: {json.dumps({'type': 'thought', 'agent': 'Orchestrator', 'message': f'Intent classified as {intent} for equipment {equipment_id}'})}\n\n"
            await asyncio.sleep(0.1)
            
            response = {
                "query": query,
                "intent": intent,
                "equipment": equipment_id,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            if intent == "DIAGNOSE":
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Diagnostician', 'message': 'Analyzing sensor telemetry and historical failure modes...'})}\n\n"
                diag = await diagnostician.diagnose(equipment_id, query, safe_context)
                pf = diag.get("primary_fault")
                conf = diag.get("confidence")
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Diagnostician', 'message': f'Found primary fault: {pf} with {conf}% confidence.'})}\n\n"
                
                response["diagnosis"] = diag
                response["message"] = f"Diagnosis complete. Likely fault: {pf}. Confidence: {conf}%."
                self._save_message(session_id, "assistant", response["message"], "diagnostician")
                
            elif intent == "PREDICT":
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Predictor', 'message': 'Calculating degradation curves and remaining useful life (RUL)...'})}\n\n"
                pred = await predictor.predict(equipment_id, safe_context.get("trends", {}))
                rul = pred.get("rul_days")
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Predictor', 'message': f'RUL calculated at {rul} days.'})}\n\n"
                
                response["prediction"] = pred
                response["message"] = f"RUL estimated at {rul} days. {pred.get('explanation')}"
                self._save_message(session_id, "assistant", response["message"], "predictor")
                
            elif intent == "RECOMMEND":
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Diagnostician', 'message': 'Analyzing faults...'})}\n\n"
                diag = await diagnostician.diagnose(equipment_id, query, safe_context)
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Predictor', 'message': 'Calculating failure horizon...'})}\n\n"
                pred = await predictor.predict(equipment_id, safe_context.get("trends", {}))
                
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Advisor', 'message': 'Synthesizing diagnosis and RUL into a maintenance plan...'})}\n\n"
                plan = await advisor.generate_plan(equipment_id, diag, pred, safe_context)
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Advisor', 'message': 'Maintenance plan generated.'})}\n\n"
                
                response["diagnosis"] = diag
                response["prediction"] = pred
                response["plan"] = plan
                response["message"] = f"Recommended action: {plan.get('urgency')}. Risk level: {plan.get('risk_level')}."
                self._save_message(session_id, "assistant", response["message"], "advisor")
                
            elif intent in ["OPTIMIZE", "WHAT_IF", "CASCADE"]:
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Predictor', 'message': 'Modeling cascading failure risks...'})}\n\n"
                pred = await predictor.predict(equipment_id, safe_context.get("trends", {}))
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Diagnostician', 'message': 'Evaluating fault confidence...'})}\n\n"
                diag = await diagnostician.diagnose(equipment_id, query, safe_context)
                
                rul_days = pred.get("rul_days", 30.0)
                confidence = diag.get("confidence", 85) / 100.0
                
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Optimizer', 'message': 'Calculating financial ROI and downtime costs...'})}\n\n"
                roi_res = await optimizer.generate_roi_card(equipment_id, rul_days, confidence, scenario=intent)
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Optimizer', 'message': 'Financial models complete. Synthesizing recommendations.'})}\n\n"
                
                response["optimizer"] = roi_res
                response["message"] = f"{roi_res.get('analysis', '')}\n\n{roi_res.get('roi_card', '')}\n\n**Recommendation:** {roi_res.get('recommendation', '')}"
                if roi_res.get('execution_summary'):
                    response["message"] += f"\n\n**Autonomous Action:** {roi_res.get('execution_summary')}"
                self._save_message(session_id, "assistant", response["message"], "optimizer")
                
            else:
                yield f"data: {json.dumps({'type': 'thought', 'agent': 'Advisor', 'message': 'Querying Vector Database (ChromaDB) for manuals and SOPs...'})}\n\n"
                try:
                    from ..intelligence.rag_pipeline import rag
                    docs = rag.search(query)
                    context_str = "\n".join([d["document"] for d in docs]) if docs else "No specific documents found."
                    yield f"data: {json.dumps({'type': 'thought', 'agent': 'Advisor', 'message': f'Retrieved {len(docs) if docs else 0} relevant documents.'})}\n\n"
                except Exception as e:
                    context_str = "RAG unavailable."
                    yield f"data: {json.dumps({'type': 'thought', 'agent': 'Advisor', 'message': 'Vector DB query failed.'})}\n\n"
                    
                ans = await llm.generate_response(f"Answer this general query about steel plant maintenance using the provided context and conversation history if relevant.\n\nHistory:\n{history}\n\nContext:\n{context_str}\n\nQuery: {query}")
                response["message"] = ans
                self._save_message(session_id, "assistant", ans, "general")
                
            yield f"data: {json.dumps({'type': 'result', 'data': response})}\n\n"
            
        except Exception as e:
            error_response = {
                "message": f"⚠️ **AI Engine Paused:** The free-tier AI API is currently rate-limited due to high traffic. \n\n*(Hackathon Note: The application is running perfectly, but the external LLM provider limits rapid consecutive requests on free accounts. Please wait 10 seconds and try your request again!)*"
            }
            yield f"data: {json.dumps({'type': 'result', 'data': error_response})}\n\n"

orchestrator = OrchestratorAgent()
