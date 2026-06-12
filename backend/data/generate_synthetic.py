import sqlite3
import json
import os
import random
from datetime import datetime, timedelta
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from backend.utils.database import get_db_connection, init_db


def generate_equipment(cursor):
    # Tuple format: (id, name, type, loc, sub_loc, crit, install, last_maint, mfg, model, kw, rpm, health, status, downtime_cost/hr, base_repair_cost)
    equipment_data = [
        ('BF-BLWR-001', 'Blast Furnace Turbo Blower', 'blower', 'Blast Furnace', 'BF1', 'critical', '2015-06-15', '2025-11-20', 'Siemens', 'TB-5000', 5000.0, 3600.0, 95.0, 'critical', 4100000.0, 840000.0),
        ('SMS-CAS-001', 'CAS-OB Station Motor', 'motor', 'Steel Melting Shop', 'CAS-1', 'high', '2018-03-10', '2026-01-15', 'ABB', 'M3BP', 250.0, 1480.0, 92.0, 'running', 1500000.0, 250000.0),
        ('HSM-RM-001', 'Roughing Mill Main Drive', 'motor', 'Hot Strip Mill', 'Roughing Area', 'critical', '2010-09-01', '2025-12-05', 'GE', 'MD-800', 8000.0, 400.0, 88.0, 'running', 2500000.0, 600000.0),
        ('HSM-FM-003', 'Finishing Mill Stand #3 Motor', 'motor', 'Hot Strip Mill', 'Finishing Area', 'critical', '2012-04-20', '2026-02-28', 'Siemens', 'SIMOTICS', 6000.0, 800.0, 96.0, 'warning', 1250000.0, 450000.0),
        ('HSM-COL-001', 'Coiler Hydraulic System', 'hydraulic_system', 'Hot Strip Mill', 'Coiler Area', 'high', '2016-11-11', '2026-03-10', 'Rexroth', 'HPU-100', 150.0, 1450.0, 85.0, 'running', 800000.0, 150000.0),
        ('CRM-PL-001', 'Pickling Line Acid Pump', 'pump', 'Cold Rolling Mill', 'Pickling Area', 'medium', '2020-02-15', '2026-04-05', 'Flowserve', 'Mark 3', 75.0, 2900.0, 98.0, 'running', 500000.0, 85000.0),
        ('COB-PH-002', 'Coke Oven Pusher Hydraulic', 'hydraulic_system', 'Coke Oven Battery', 'Battery 2', 'high', '2014-08-25', '2025-10-10', 'Parker', 'PCH-200', 120.0, 1450.0, 90.0, 'running', 1800000.0, 320000.0),
        ('PP-TG-001', 'Turbo Generator Set', 'generator', 'Power Plant', 'TG1', 'critical', '2008-05-30', '2025-12-20', 'BHEL', 'TG-120MW', 120000.0, 3000.0, 94.0, 'running', 3500000.0, 1200000.0)
    ]
    cursor.executemany('''
        INSERT OR REPLACE INTO equipment (equipment_id, name, equipment_type, location, sub_location, criticality, install_date, last_maintenance, manufacturer, model_number, rated_power_kw, rated_speed_rpm, health_score, status, downtime_cost_per_hour, base_repair_cost)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', equipment_data)

def generate_sensors(cursor):
    sensors_data = [
        # HSM-FM-003 Sensors
        ('HSM-FM-003-VIB-RAD', 'HSM-FM-003', 'vibration_radial', 'vibration', 'mm/s', 0.0, 4.0, None, 7.0, None, 12.0),
        ('HSM-FM-003-VIB-AX', 'HSM-FM-003', 'vibration_axial', 'vibration', 'mm/s', 0.0, 2.5, None, 4.5, None, 8.0),
        ('HSM-FM-003-TEMP', 'HSM-FM-003', 'bearing_temperature', 'temperature', '°C', 50.0, 70.0, None, 85.0, None, 95.0),
        ('HSM-FM-003-CURR', 'HSM-FM-003', 'motor_current', 'current', 'A', 180.0, 240.0, None, 265.0, None, 290.0),
        ('HSM-FM-003-PRESS', 'HSM-FM-003', 'oil_pressure', 'pressure', 'bar', 3.0, 4.0, 2.5, None, 2.0, None),
        
        # BF-BLWR-001 Sensors
        ('BF-BLWR-001-VIB-DE', 'BF-BLWR-001', 'vibration_de', 'vibration', 'mm/s', 0.0, 3.5, None, 5.0, None, 9.0),
        ('BF-BLWR-001-VIB-NDE', 'BF-BLWR-001', 'vibration_nde', 'vibration', 'mm/s', 0.0, 3.0, None, 5.0, None, 9.0),
        ('BF-BLWR-001-TEMP-DIS', 'BF-BLWR-001', 'discharge_temperature', 'temperature', '°C', 120.0, 145.0, None, 155.0, None, 170.0),
        ('BF-BLWR-001-PRESS-DIS', 'BF-BLWR-001', 'discharge_pressure', 'pressure', 'bar', 2.5, 3.2, 2.2, None, 1.8, None),
        ('BF-BLWR-001-CURR', 'BF-BLWR-001', 'motor_current', 'current', 'A', 800.0, 900.0, None, 950.0, None, 1000.0)
    ]
    cursor.executemany('''
        INSERT OR REPLACE INTO sensors (sensor_id, equipment_id, sensor_name, sensor_type, unit, normal_min, normal_max, alarm_low, alarm_high, trip_low, trip_high)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', sensors_data)

def generate_spare_parts(cursor):
    parts = [
        ('SKU-WRB-6220', 'Work Roll Bearing 6220', 'bearing', '["HSM-FM-003", "HSM-RM-001"]', 2, 2, 150000.0, 5, 'SKF', '["SKU-WRB-6220-ALT"]', 'Warehouse A'),
        ('SKU-MTR-BRG-88', 'Motor Bearing DE 88', 'bearing', '["SMS-CAS-001"]', 5, 3, 25000.0, 14, 'NSK', '[]', 'Warehouse B'),
        ('SKU-HYD-SL-04', 'Hydraulic Cylinder Seal Kit', 'seal', '["HSM-COL-001", "COB-PH-002"]', 12, 5, 4500.0, 3, 'Parker', '[]', 'Warehouse A'),
        ('SKU-FLT-OIL-99', 'Lube Oil Filter Element', 'filter', '["BF-BLWR-001", "PP-TG-001"]', 0, 10, 1200.0, 2, 'Donaldson', '[]', 'Warehouse C')
    ]
    cursor.executemany('''
        INSERT OR REPLACE INTO spare_parts (part_id, name, category, applicable_equipment, current_stock, reorder_level, unit_cost_inr, lead_time_days, supplier, alternative_parts, warehouse_location)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', parts)

def generate_maintenance_records(cursor):
    import uuid
    records = []
    equipment_list = ['BF-BLWR-001', 'SMS-CAS-001', 'HSM-RM-001', 'HSM-FM-003', 'HSM-COL-001', 'CRM-PL-001', 'COB-PH-002', 'PP-TG-001']
    for eq in equipment_list:
        for _ in range(6):
            records.append((str(uuid.uuid4()), eq, f"2025-0{random.randint(1,9)}-{random.randint(10,28)}", "corrective", "Replaced worn components", "Tech Team", random.uniform(2, 10), random.uniform(5000, 20000)))
    cursor.executemany('''
        INSERT INTO maintenance_records (record_id, equipment_id, date, type, description, technician, downtime_hours, cost_inr)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', records)

def generate_incidents(cursor):
    import uuid
    incidents = []
    equipment_list = ['BF-BLWR-001', 'SMS-CAS-001', 'HSM-RM-001', 'HSM-FM-003', 'HSM-COL-001', 'CRM-PL-001', 'COB-PH-002', 'PP-TG-001']
    for eq in equipment_list:
        for _ in range(3):
            incidents.append((str(uuid.uuid4()), eq, f"2024-{random.randint(10,12)}-{random.randint(10,28)}", "high", "Vibration Fault", "Equipment vibrating excessively during operation", "Misalignment", "Realigned shaft", random.uniform(1, 5)))
    cursor.executemany('''
        INSERT INTO incidents (incident_id, equipment_id, date, severity, title, description, root_cause, corrective_actions, downtime_hours)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', incidents)

def generate_dependencies(cursor):
    # If BF-BLWR-001 goes down, SMS and HSM eventually starve for hot metal.
    # If HSM-FM-003 goes down, CRM stops getting coils.
    dependencies = [
        ('BF-BLWR-001', 'SMS-CAS-001', 0.90), # 90% impact on SMS
        ('BF-BLWR-001', 'HSM-RM-001', 0.70),  # 70% impact on Roughing Mill
        ('BF-BLWR-001', 'HSM-FM-003', 0.70),  # 70% impact on Finishing Mill
        ('SMS-CAS-001', 'HSM-RM-001', 1.00),  # 100% downstream block
        ('SMS-CAS-001', 'HSM-FM-003', 1.00),
        ('HSM-RM-001', 'HSM-FM-003', 1.00),   # Roughing Mill feeds Finishing Mill directly
        ('HSM-FM-003', 'HSM-COL-001', 1.00),  # Coiler needs Finishing Mill
        ('HSM-FM-003', 'CRM-PL-001', 0.60)    # CRM Pickling Line starves after buffer drains
    ]
    cursor.execute("DELETE FROM machine_dependencies")
    cursor.executemany('''
        INSERT INTO machine_dependencies (upstream_equipment_id, downstream_equipment_id, impact_factor)
        VALUES (?, ?, ?)
    ''', dependencies)

def main():
    init_db()  # Ensures tables are created
    
    try:
        # For this script we can just use get_db_connection or import get_db
        # But get_db expects async/fastapi context? No, it's just contextlib.
        from backend.utils.database import get_db
        with get_db() as conn:
            conn.execute("PRAGMA busy_timeout = 15000")
            cursor = conn.cursor()
            
            generate_equipment(cursor)
            generate_sensors(cursor)
            generate_spare_parts(cursor)
            generate_maintenance_records(cursor)
            generate_incidents(cursor)
            generate_dependencies(cursor)
            
            conn.commit()
        print("Synthetic data generated successfully.")
    except Exception as e:
        print(f"Error generating data: {e}")

if __name__ == "__main__":
    main()
