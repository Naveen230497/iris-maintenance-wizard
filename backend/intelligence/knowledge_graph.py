import json
import networkx as nx
import os
from ..config import settings
import logging
import difflib

logger = logging.getLogger(__name__)

class KnowledgeGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        self._load_graph()
        
    def _load_graph(self):
        try:
            if not os.path.exists(settings.KNOWLEDGE_GRAPH_FILE):
                logger.warning(f"Knowledge graph file not found at {settings.KNOWLEDGE_GRAPH_FILE}")
                return
                
            with open(settings.KNOWLEDGE_GRAPH_FILE, 'r') as f:
                data = json.load(f)
                
            for node in data.get("nodes", []):
                node_data = dict(node)
                node_id = node_data.pop("id", None)
                if node_id:
                    self.graph.add_node(node_id, **node_data)
                
            for edge in data.get("edges", []):
                edge_data = dict(edge)
                source = edge_data.pop("source", None)
                target = edge_data.pop("target", None)
                if source and target:
                    self.graph.add_edge(source, target, **edge_data)
                
            logger.info(f"Loaded Knowledge Graph with {self.graph.number_of_nodes()} nodes and {self.graph.number_of_edges()} edges.")
        except Exception as e:
            logger.error(f"Failed to load knowledge graph: {e}")
            
    def _fuzzy_match(self, s1: str, s2: str) -> float:
        s1_lower = s1.lower()
        s2_lower = s2.lower()
        if s1_lower in s2_lower or s2_lower in s1_lower:
            return 1.0
        return difflib.SequenceMatcher(None, s1_lower, s2_lower).ratio()

    def get_faults_for_symptom(self, symptom_name: str) -> list[dict]:
        best_match_id = None
        highest_score = 0.0
        
        for n, data in self.graph.nodes(data=True):
            if data.get("type") == "Symptom":
                score = self._fuzzy_match(symptom_name, data.get("name", ""))
                if score > highest_score and score > 0.6:
                    highest_score = score
                    best_match_id = n
                
        if not best_match_id:
            return []
            
        faults = []
        for successor in self.graph.successors(best_match_id):
            edge_data = self.graph.get_edge_data(best_match_id, successor)
            if edge_data.get("relation") == "indicates_fault":
                node_data = self.graph.nodes[successor]
                faults.append({
                    "id": successor,
                    "name": node_data.get("name"),
                    "confidence": edge_data.get("weight", 0.5)
                })
        return sorted(faults, key=lambda x: x["confidence"], reverse=True)
        
    def get_root_causes_for_fault(self, fault_id: str) -> list[dict]:
        if not self.graph.has_node(fault_id):
            return []
            
        causes = []
        for successor in self.graph.successors(fault_id):
            edge_data = self.graph.get_edge_data(fault_id, successor)
            if edge_data.get("relation") == "caused_by":
                node_data = self.graph.nodes[successor]
                causes.append({
                    "id": successor,
                    "name": node_data.get("name"),
                    "confidence": edge_data.get("weight", 0.5)
                })
        return sorted(causes, key=lambda x: x["confidence"], reverse=True)

kg = KnowledgeGraph()
