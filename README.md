<div align="center">
  <h1>👁️ IRIS</h1>
  <h3>Intelligent Reliability & Insight System</h3>
  <p>An Enterprise-Grade Agentic AI Digital Twin for Predictive Maintenance</p>
  
  <p>
    <img src="https://img.shields.io/badge/Architecture-Multi--Agent_Swarm-7B61FF?style=for-the-badge" alt="Architecture" />
    <img src="https://img.shields.io/badge/LLM-Grok_API-000000?style=for-the-badge&logo=x" alt="Grok API" />
    <img src="https://img.shields.io/badge/Frontend-Next.js_14-000000?style=for-the-badge&logo=next.js" alt="Next.js" />
    <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi" alt="FastAPI" />
  </p>
</div>

---

## 📖 The Problem
Industrial machine downtime costs the global economy over **$50 Billion annually**. Standard calendar-based maintenance relies on human guesswork, resulting in the blind replacement of perfectly healthy parts, while unforeseen catastrophic failures still halt production lines. Existing dashboards only show *historical* data—they tell you what broke *after* it breaks.

## 💡 The Solution
**IRIS** bridges the gap between hardware sensors and human decision-making. By ingesting high-frequency IoT telemetry via WebSockets into a live 3D Digital Twin, IRIS replaces static dashboards with a swarm of **Autonomous AI Agents**. These agents don't just report data; they predict failures, read technical manuals, and calculate the exact financial cost of ignoring a repair.

---

## 🧠 The Agentic AI Swarm

IRIS is powered by a custom Multi-Agent architecture utilizing the **Grok API** and state-of-the-art Machine Learning models:

*   🛡️ **The Sentinel Agent:** Monitors thousands of live data points per second. It uses **LSTM Autoencoders** to detect microscopic anomalies in sensor telemetry before a human operator could ever notice them.
*   🔮 **The Predictor Agent:** Utilizes **XGBoost Regressors** trained on historical degradation curves to accurately calculate the Remaining Useful Life (RUL) of critical machinery.
*   🔬 **The Diagnostician Agent:** Employs **RAG (Retrieval-Augmented Generation)** using a local **ChromaDB Vector Database** to autonomously read PDF technical manuals, Standard Operating Procedures (SOPs), and historical failure reports to determine *why* a machine is failing.
*   💰 **The Optimizer Agent:** Traverses the machine dependency graph to calculate the cascading financial impact of a failure. It translates raw sensor data into actionable C-Suite financial decisions (e.g., *"A $10,000 repair today prevents a $2.5M Cascade Failure tomorrow"*).

---

## 🏗️ Full System Architecture

The IRIS architecture is built on a high-throughput, asynchronous paradigm designed to handle massive volumes of industrial data while serving real-time 3D rendering.

### The 4-Tier Architecture Layer:

1.  **Telemetry & Ingestion Layer (Python/Asyncio):**
    *   Ingests high-frequency synthetic or real sensor data (Vibration, Temperature, Pressure).
    *   Processes data via asynchronous SQLite thread-pooling to prevent database locks.
2.  **Machine Learning Layer (Scikit-Learn/Joblib):**
    *   Pre-trained `.joblib` models run inference on the live data stream.
    *   **LSTM Autoencoders** calculate reconstruction error to flag anomalies.
    *   **XGBoost** models generate RUL (Remaining Useful Life) countdowns.
3.  **Agentic Intelligence Layer (Grok API & ChromaDB):**
    *   The **Orchestrator Agent** dynamically routes alerts to the appropriate sub-agent.
    *   **ChromaDB** acts as the long-term vector memory, holding embedded technical manuals.
4.  **Presentation & Digital Twin Layer (Next.js & WebSockets):**
    *   A persistent, end-to-end encrypted WebSocket connection streams JSON payloads to the frontend.
    *   **React-Three-Fiber (R3F)** renders the JSON data directly onto a live 3D factory model, pulsing nodes based on anomaly severity.

### Architecture Data Flow Diagram

```mermaid
flowchart TB
    subgraph Edge Layer
        Sensors[IoT Hardware / Simulator] -->|Raw Telemetry| API(FastAPI Ingest Endpoint)
    end

    subgraph Backend Core [FastAPI Backend]
        API -->|Async Write| DB[(SQLite Relational DB)]
        API -->|Buffer Stream| WS_Manager[WebSocket Manager]
        
        API -->|Sensor Data| ML_Engine{ML Inference Engine}
        ML_Engine -->|LSTM| Anomaly[Anomaly Detection]
        ML_Engine -->|XGBoost| RUL[RUL Prediction]
        
        Anomaly -->|Trigger| Orchestrator[Agent Orchestrator]
        RUL -->|Trigger| Orchestrator
    end

    subgraph Agentic Intelligence [AI Swarm]
        Orchestrator -->|Analyze| Sentinel[Sentinel Agent]
        Orchestrator -->|Diagnose| Diagnostician[Diagnostician Agent]
        Orchestrator -->|Calculate ROI| Optimizer[Optimizer Agent]
        
        Diagnostician <-->|Vector Search| Chroma[(ChromaDB Vector Store)]
        Chroma -.->|RAG| PDFs[Embedded Manuals & SOPs]
    end

    subgraph Frontend Application [Next.js Client]
        WS_Manager == wss:// ==> Client[WebSocket Provider]
        Client -->|State Update| Zustand[Global State]
        
        Zustand --> UI[Next.js Dashboard UI]
        Zustand --> 3D[React-Three-Fiber Digital Twin]
        
        Orchestrator -->|Push Notifications| UI
        Optimizer -->|ROI Financial Cards| UI
    end

    classDef ai fill:#2d1b4e,stroke:#7B61FF,stroke-width:2px,color:#fff;
    classDef db fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#fff;
    classDef ml fill:#064e3b,stroke:#10b981,stroke-width:2px,color:#fff;
    
    class Orchestrator,Sentinel,Diagnostician,Optimizer ai;
    class DB,Chroma db;
    class ML_Engine,Anomaly,RUL ml;
```

---

## 🚀 Impact & Business Value
This platform was built to demonstrate how **Agentic AI** can completely revolutionize heavy industry. By moving from *preventative* maintenance to *predictive* maintenance powered by AI, factories can:
*   **Increase Machine Uptime by 20%**
*   **Reduce Maintenance Planning Time by 50%**
*   **Prevent Multi-Million Dollar Cascade Failures** before the first domino falls.

---

## 💻 Local Setup & Deployment

Want to run the live IoT simulation locally? You will need two terminal windows.

**1. Clone the repository:**
```bash
git clone https://github.com/Naveen230497/Iris_Maintenance_Wizard.git
cd Iris_Maintenance_Wizard
```

**2. Start the Backend (Terminal 1):**
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**3. Start the Frontend (Terminal 2):**
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` to view the live 3D Digital Twin!

---
<div align="center">
  <p>Built for the 2026 Hackathon | <i>"Don't just monitor the future. Predict it."</i></p>
</div>
