import random
import math
import time

_start_time = None
_generated_cache = {}

EQUIPMENT_PROFILES = {
    "HSM-FM-003": {
        "sensors": {
            "vibration_radial": {"unit": "mm/s", "mean": 3.2, "std": 0.4, "deg_rate": 0.01, "correlation": None},
            "vibration_axial": {"unit": "mm/s", "mean": 1.5, "std": 0.2, "deg_rate": 0.00005, "correlation": None},
            "bearing_temperature": {"unit": "°C", "mean": 62.0, "std": 3.0, "deg_rate": 0.001, "correlation": "vibration_radial"},
            "motor_current": {"unit": "A", "mean": 210.0, "std": 15.0, "deg_rate": 0.0, "correlation": None},
            "oil_pressure": {"unit": "bar", "mean": 3.5, "std": 0.2, "deg_rate": -0.00002, "correlation": None}
        }
    },
    "BF-BLWR-001": {
        "sensors": {
            "vibration_de": {"unit": "mm/s", "mean": 2.5, "std": 0.3, "deg_rate": 0.00008, "correlation": None},
            "vibration_nde": {"unit": "mm/s", "mean": 2.2, "std": 0.3, "deg_rate": 0.00006, "correlation": None},
            "discharge_temperature": {"unit": "°C", "mean": 135.0, "std": 5.0, "deg_rate": 0.002, "correlation": "vibration_de"},
            "discharge_pressure": {"unit": "bar", "mean": 2.8, "std": 0.2, "deg_rate": -0.00001, "correlation": None},
            "motor_current": {"unit": "A", "mean": 850.0, "std": 20.0, "deg_rate": 0.0, "correlation": None}
        }
    },
    "SMS-CAS-001": {
        "sensors": {
            "vibration": {"unit": "mm/s", "mean": 1.8, "std": 0.2, "deg_rate": 0.00002, "correlation": None},
            "temperature": {"unit": "°C", "mean": 55.0, "std": 2.0, "deg_rate": 0.0005, "correlation": "vibration"}
        }
    },
    "HSM-RM-001": {
        "sensors": {
            "vibration": {"unit": "mm/s", "mean": 4.5, "std": 0.6, "deg_rate": 0.00015, "correlation": None},
            "temperature": {"unit": "°C", "mean": 70.0, "std": 4.0, "deg_rate": 0.0015, "correlation": "vibration"}
        }
    },
    "HSM-COL-001": {
        "sensors": {
            "pressure": {"unit": "bar", "mean": 120.0, "std": 5.0, "deg_rate": -0.002, "correlation": None},
            "temperature": {"unit": "°C", "mean": 45.0, "std": 2.0, "deg_rate": 0.0005, "correlation": None}
        }
    },
    "CRM-PL-001": {
        "sensors": {
            "flow_rate": {"unit": "L/min", "mean": 450.0, "std": 10.0, "deg_rate": -0.005, "correlation": None},
            "vibration": {"unit": "mm/s", "mean": 2.0, "std": 0.3, "deg_rate": 0.00005, "correlation": None}
        }
    },
    "COB-PH-002": {
        "sensors": {
            "pressure": {"unit": "bar", "mean": 140.0, "std": 4.0, "deg_rate": -0.001, "correlation": None},
            "oil_temp": {"unit": "°C", "mean": 50.0, "std": 3.0, "deg_rate": 0.0008, "correlation": None}
        }
    },
    "PP-TG-001": {
        "sensors": {
            "vibration_turbine": {"unit": "mm/s", "mean": 1.2, "std": 0.1, "deg_rate": 0.00001, "correlation": None},
            "vibration_generator": {"unit": "mm/s", "mean": 1.0, "std": 0.1, "deg_rate": 0.00001, "correlation": None},
            "lube_oil_temp": {"unit": "°C", "mean": 40.0, "std": 1.5, "deg_rate": 0.0002, "correlation": "vibration_turbine"}
        }
    }
}

def generate_reading(eq_id, sensor_name, config, current_time):
    global _start_time
    if _start_time is None:
        _start_time = current_time
        
    elapsed = current_time - _start_time
    val = random.gauss(config["mean"], config["std"])
    
    # Progressive degradation
    if "deg_rate" in config:
        val += config["deg_rate"] * elapsed
        
    # Correlated sensor
    if config.get("correlation"):
        corr_sensor = config["correlation"]
        if f"{eq_id}_{corr_sensor}" in _generated_cache:
            corr_val = _generated_cache[f"{eq_id}_{corr_sensor}"]
            corr_base = EQUIPMENT_PROFILES[eq_id]["sensors"][corr_sensor]["mean"]
            val += (corr_val - corr_base) * 0.1
            
    # Synthetic Alert Diversity Injection
    # Cranked up for hackathon evaluation:
    # ~2% chance of a critical spike (Z ~ 6.0)
    # ~5% chance of a warning spike (Z ~ 4.0)
    roll = random.random()
    if roll < 0.02:  # High severity spike
        val += config["std"] * 6.0
    elif roll < 0.05:  # Warning severity spike
        val += config["std"] * 4.0
            
    _generated_cache[f"{eq_id}_{sensor_name}"] = val
    return val
