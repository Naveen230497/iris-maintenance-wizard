class FMEAEngine:
    def __init__(self):
        pass
        
    def compute_risk(self, severity: int, occurrence: int, detection: int) -> dict:
        """
        Computes Risk Priority Number (RPN) = S * O * D
        """
        s = max(1, min(10, severity))
        o = max(1, min(10, occurrence))
        d = max(1, min(10, detection))
        
        rpn = s * o * d
        
        if rpn <= 50:
            level = "Low"
            color = "green"
        elif rpn <= 150:
            level = "Medium"
            color = "yellow"
        elif rpn <= 300:
            level = "High"
            color = "orange"
        else:
            level = "Critical"
            color = "red"
            
        return {
            "rpn": rpn,
            "level": level,
            "color": color,
            "components": {
                "severity": s,
                "occurrence": o,
                "detection": d
            }
        }

fmea = FMEAEngine()
