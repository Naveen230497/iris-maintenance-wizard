import json
import os

SAMPLE_KG_DATA = {
    "nodes": [
        # Equipment
        {"type": "Equipment", "id": "HSM-FM-003", "name": "Finishing Mill Stand #3", "location": "Hot Strip Mill", "criticality": "critical"},
        
        # Components
        {"type": "Component", "id": "COMP-FM3-WRB-TOP", "name": "Top Work Roll Bearing"},
        {"type": "Component", "id": "COMP-FM3-WRB-BOT", "name": "Bottom Work Roll Bearing"},
        {"type": "Component", "id": "COMP-FM3-GBX", "name": "Main Gearbox"},
        {"type": "Component", "id": "COMP-FM3-MOT", "name": "Main Drive Motor"},
        {"type": "Component", "id": "COMP-FM3-HYD", "name": "Hydraulic AGC System"},
        
        # Symptoms
        {"type": "Symptom", "id": "SYM-HIGH-VIB-RAD", "name": "High Radial Vibration"},
        {"type": "Symptom", "id": "SYM-HIGH-VIB-AX", "name": "High Axial Vibration"},
        {"type": "Symptom", "id": "SYM-HIGH-TEMP", "name": "Elevated Bearing Temperature"},
        {"type": "Symptom", "id": "SYM-HIGH-CURR", "name": "Increased Motor Current"},
        {"type": "Symptom", "id": "SYM-LOW-OIL-PRESS", "name": "Low Oil Pressure"},
        {"type": "Symptom", "id": "SYM-NOISE", "name": "Abnormal Noise"},
        
        # Faults
        {"type": "Fault", "id": "FLT-BEARING-WEAR", "name": "Bearing Wear"},
        {"type": "Fault", "id": "FLT-MISALIGNMENT", "name": "Shaft Misalignment"},
        {"type": "Fault", "id": "FLT-GEAR-DAMAGE", "name": "Gear Tooth Damage"},
        {"type": "Fault", "id": "FLT-INSULATION", "name": "Motor Insulation Breakdown"},
        {"type": "Fault", "id": "FLT-HYD-LEAK", "name": "Hydraulic System Leak"},
        
        # Root Causes
        {"type": "RootCause", "id": "RC-LUB-FAIL", "name": "Lubrication Failure"},
        {"type": "RootCause", "id": "RC-OVERLOAD", "name": "Sustained Overloading"},
        {"type": "RootCause", "id": "RC-CONTAM", "name": "Contamination Ingress"},
        {"type": "RootCause", "id": "RC-FATIGUE", "name": "Material Fatigue"},
        {"type": "RootCause", "id": "RC-THERMAL", "name": "Thermal Degradation"},
        {"type": "RootCause", "id": "RC-IMPROPER-INSTALL", "name": "Improper Installation"},
        
        # Actions
        {"type": "Action", "id": "ACT-REPLACE-BRG", "name": "Replace Bearing"},
        {"type": "Action", "id": "ACT-ALIGN-SHAFT", "name": "Laser Shaft Alignment"},
        
        # SOPs
        {"type": "SOP", "id": "SOP-HSM-FM-BR-001", "name": "Bearing Replacement Procedure for Finishing Mill"},
        
        # Spare Parts
        {"type": "SparePart", "id": "SKU-WRB-6220", "name": "Work Roll Bearing 6220"}
    ],
    "edges": [
        # Equipment -> Component
        {"source": "HSM-FM-003", "target": "COMP-FM3-WRB-TOP", "relation": "has_component"},
        {"source": "HSM-FM-003", "target": "COMP-FM3-WRB-BOT", "relation": "has_component"},
        {"source": "HSM-FM-003", "target": "COMP-FM3-MOT", "relation": "has_component"},
        {"source": "HSM-FM-003", "target": "COMP-FM3-HYD", "relation": "has_component"},
        
        # Component -> Symptom
        {"source": "COMP-FM3-WRB-TOP", "target": "SYM-HIGH-VIB-RAD", "relation": "exhibits_symptom"},
        {"source": "COMP-FM3-WRB-BOT", "target": "SYM-HIGH-VIB-RAD", "relation": "exhibits_symptom"},
        {"source": "COMP-FM3-WRB-TOP", "target": "SYM-HIGH-TEMP", "relation": "exhibits_symptom"},
        {"source": "COMP-FM3-WRB-BOT", "target": "SYM-HIGH-TEMP", "relation": "exhibits_symptom"},
        {"source": "COMP-FM3-MOT", "target": "SYM-HIGH-CURR", "relation": "exhibits_symptom"},
        {"source": "COMP-FM3-HYD", "target": "SYM-LOW-OIL-PRESS", "relation": "exhibits_symptom"},
        
        # Symptom -> Fault
        {"source": "SYM-HIGH-VIB-RAD", "target": "FLT-BEARING-WEAR", "relation": "indicates_fault", "weight": 0.8},
        {"source": "SYM-HIGH-TEMP", "target": "FLT-BEARING-WEAR", "relation": "indicates_fault", "weight": 0.7},
        {"source": "SYM-NOISE", "target": "FLT-BEARING-WEAR", "relation": "indicates_fault", "weight": 0.6},
        {"source": "SYM-HIGH-VIB-AX", "target": "FLT-MISALIGNMENT", "relation": "indicates_fault", "weight": 0.85},
        {"source": "SYM-HIGH-CURR", "target": "FLT-INSULATION", "relation": "indicates_fault", "weight": 0.9},
        {"source": "SYM-LOW-OIL-PRESS", "target": "FLT-HYD-LEAK", "relation": "indicates_fault", "weight": 0.95},
        
        # Fault -> Root Cause
        {"source": "FLT-BEARING-WEAR", "target": "RC-LUB-FAIL", "relation": "caused_by", "weight": 0.6},
        {"source": "FLT-BEARING-WEAR", "target": "RC-CONTAM", "relation": "caused_by", "weight": 0.3},
        {"source": "FLT-BEARING-WEAR", "target": "RC-FATIGUE", "relation": "caused_by", "weight": 0.1},
        {"source": "FLT-MISALIGNMENT", "target": "RC-IMPROPER-INSTALL", "relation": "caused_by", "weight": 0.7},
        
        # Fault -> Action
        {"source": "FLT-BEARING-WEAR", "target": "ACT-REPLACE-BRG", "relation": "resolved_by"},
        {"source": "FLT-MISALIGNMENT", "target": "ACT-ALIGN-SHAFT", "relation": "resolved_by"},
        
        # Action -> SOP/Spare
        {"source": "ACT-REPLACE-BRG", "target": "SOP-HSM-FM-BR-001", "relation": "follows_sop"},
        {"source": "ACT-REPLACE-BRG", "target": "SKU-WRB-6220", "relation": "requires_spare"}
    ]
}

def main():
    target_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    os.makedirs(target_dir, exist_ok=True)
    target_file = os.path.join(target_dir, 'knowledge_graph.json')
    
    with open(target_file, 'w') as f:
        json.dump(SAMPLE_KG_DATA, f, indent=4)
    print(f"Knowledge Graph seeded at {target_file}")

if __name__ == "__main__":
    main()
