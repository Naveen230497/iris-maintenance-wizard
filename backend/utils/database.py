import sqlite3
import os
from contextlib import contextmanager
from ..config import settings
import logging

logger = logging.getLogger(__name__)

def get_db_connection():
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(
        db_path, 
        check_same_thread=False,
        timeout=15.0, # Wait for locks to release
        isolation_level="IMMEDIATE" # Prevents "database is locked" errors on concurrent writes
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON") # Enforce foreign keys
    return conn

@contextmanager
def get_db():
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # equipment
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS equipment (
        equipment_id    TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        equipment_type  TEXT NOT NULL,
        location        TEXT NOT NULL,
        sub_location    TEXT,
        criticality     TEXT NOT NULL CHECK(criticality IN ('critical','high','medium','low')),
        install_date    TEXT,
        last_maintenance TEXT,
        manufacturer    TEXT,
        model_number    TEXT,
        rated_power_kw  REAL,
        rated_speed_rpm REAL,
        health_score    REAL DEFAULT 95.0,
        status          TEXT DEFAULT 'running' CHECK(status IN ('running','warning','critical','stopped','maintenance')),
        downtime_cost_per_hour REAL DEFAULT 0.0,
        base_repair_cost REAL DEFAULT 0.0,
        created_at      TEXT DEFAULT (datetime('now')),
        updated_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # sensors
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS sensors (
        sensor_id       TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        sensor_name     TEXT NOT NULL,
        sensor_type     TEXT NOT NULL,
        unit            TEXT NOT NULL,
        normal_min      REAL,
        normal_max      REAL,
        alarm_low       REAL,
        alarm_high      REAL,
        trip_low        REAL,
        trip_high       REAL,
        is_active       INTEGER DEFAULT 1
    )
    ''')

    # sensor_readings
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS sensor_readings (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        sensor_id       TEXT NOT NULL REFERENCES sensors(sensor_id),
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        timestamp       TEXT NOT NULL,
        value           REAL NOT NULL,
        quality         TEXT DEFAULT 'good' CHECK(quality IN ('good','suspect','bad')),
        is_anomaly      INTEGER DEFAULT 0,
        anomaly_score   REAL DEFAULT 0.0
    )
    ''')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_readings_equip_time ON sensor_readings(equipment_id, timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_readings_sensor_time ON sensor_readings(sensor_id, timestamp)')

    # maintenance_records
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS maintenance_records (
        record_id       TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        date            TEXT NOT NULL,
        type            TEXT NOT NULL CHECK(type IN ('preventive','corrective','emergency','condition_based','predictive')),
        category        TEXT,
        description     TEXT NOT NULL,
        root_cause      TEXT,
        failure_mode    TEXT,
        symptoms        TEXT,
        actions_taken   TEXT,
        parts_used      TEXT,
        technician      TEXT,
        downtime_hours  REAL,
        cost_inr        REAL,
        shift           TEXT,
        outcome         TEXT,
        follow_up       TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # delay_logs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS delay_logs (
        log_id          TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        start_time      TEXT NOT NULL,
        end_time        TEXT,
        duration_minutes REAL,
        delay_category  TEXT NOT NULL,
        reason          TEXT NOT NULL,
        fault_code      TEXT,
        production_loss_tonnes REAL,
        severity        TEXT NOT NULL CHECK(severity IN ('minor','moderate','major')),
        shift           TEXT,
        reported_by     TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # alerts
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS alerts (
        alert_id        TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        sensor_id       TEXT REFERENCES sensors(sensor_id),
        timestamp       TEXT NOT NULL,
        alert_type      TEXT NOT NULL CHECK(alert_type IN ('anomaly','threshold','trend','prediction','correlation')),
        severity        TEXT NOT NULL CHECK(severity IN ('info','warning','high','critical')),
        title           TEXT NOT NULL,
        description     TEXT NOT NULL,
        sensor_value    REAL,
        threshold       REAL,
        anomaly_score   REAL,
        ai_analysis     TEXT,
        recommended_action TEXT,
        status          TEXT DEFAULT 'active' CHECK(status IN ('active','acknowledged','investigating','resolved','dismissed')),
        acknowledged_by TEXT,
        acknowledged_at TEXT,
        resolved_at     TEXT,
        resolution_notes TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # spare_parts
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS spare_parts (
        part_id         TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        category        TEXT NOT NULL,
        applicable_equipment TEXT,
        current_stock   INTEGER DEFAULT 0,
        reorder_level   INTEGER DEFAULT 2,
        unit_cost_inr   REAL,
        lead_time_days  INTEGER,
        supplier        TEXT,
        alternative_parts TEXT,
        warehouse_location TEXT,
        last_used_date  TEXT,
        last_ordered_date TEXT,
        specifications  TEXT
    )
    ''')

    # feedback
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS feedback (
        feedback_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        reference_type  TEXT NOT NULL,
        reference_id    TEXT NOT NULL,
        equipment_id    TEXT REFERENCES equipment(equipment_id),
        rating          TEXT NOT NULL CHECK(rating IN ('positive','negative','partial')),
        accuracy        TEXT,
        correction      TEXT,
        comment         TEXT,
        engineer_id     TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # equipment_log
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS equipment_log (
        log_id          INTEGER PRIMARY KEY AUTOINCREMENT,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        timestamp       TEXT NOT NULL,
        entry_type      TEXT NOT NULL CHECK(entry_type IN ('observation','maintenance','alert','ai_recommendation','status_change','manual_entry')),
        title           TEXT NOT NULL,
        description     TEXT NOT NULL,
        source          TEXT NOT NULL,
        severity        TEXT DEFAULT 'info',
        metadata        TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # chat_sessions
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_sessions (
        session_id      TEXT PRIMARY KEY,
        started_at      TEXT DEFAULT (datetime('now')),
        last_message_at TEXT,
        equipment_context TEXT,
        message_count   INTEGER DEFAULT 0
    )
    ''')

    # chat_messages
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS chat_messages (
        message_id      INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id      TEXT NOT NULL REFERENCES chat_sessions(session_id),
        role            TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
        content         TEXT NOT NULL,
        agent_used      TEXT,
        sources         TEXT,
        reasoning_trace TEXT,
        metadata        TEXT,
        timestamp       TEXT DEFAULT (datetime('now'))
    )
    ''')

    # incidents
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS incidents (
        incident_id     TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        date            TEXT NOT NULL,
        severity        TEXT NOT NULL,
        title           TEXT NOT NULL,
        description     TEXT NOT NULL,
        root_cause      TEXT,
        impact          TEXT,
        downtime_hours  REAL,
        production_loss_tonnes REAL,
        cost_inr        REAL,
        corrective_actions TEXT,
        preventive_actions TEXT,
        lessons_learned TEXT,
        status          TEXT DEFAULT 'closed'
    )
    ''')

    # machine_dependencies
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS machine_dependencies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        upstream_equipment_id TEXT NOT NULL REFERENCES equipment(equipment_id),
        downstream_equipment_id TEXT NOT NULL REFERENCES equipment(equipment_id),
        impact_factor REAL NOT NULL CHECK(impact_factor >= 0.0 AND impact_factor <= 1.0)
    )
    ''')

    # purchase_orders
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS purchase_orders (
        po_id           TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        part_id         TEXT NOT NULL REFERENCES spare_parts(part_id),
        quantity        INTEGER NOT NULL DEFAULT 1,
        total_cost      REAL NOT NULL,
        status          TEXT DEFAULT 'pending' CHECK(status IN ('pending','approved','ordered','delivered','cancelled')),
        ordered_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    # work_orders
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_orders (
        wo_id           TEXT PRIMARY KEY,
        equipment_id    TEXT NOT NULL REFERENCES equipment(equipment_id),
        priority        TEXT NOT NULL CHECK(priority IN ('LOW','MEDIUM','HIGH','CRITICAL')),
        scheduled_for   TEXT NOT NULL,
        status          TEXT DEFAULT 'open' CHECK(status IN ('open','in_progress','completed','cancelled')),
        created_at      TEXT DEFAULT (datetime('now'))
    )
    ''')

    conn.commit()
    conn.close()

def prune_sensor_readings():
    """Keep table size manageable by retaining only last 1 million rows."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM sensor_readings ORDER BY id DESC LIMIT 1 OFFSET 1000000")
            row = cursor.fetchone()
            if row:
                cursor.execute("DELETE FROM sensor_readings WHERE id <= ?", (row["id"],))
                conn.commit()
    except Exception as e:
        logger.error(f"Failed to prune sensor readings: {e}")

if __name__ == "__main__":
    init_db()
