import os
from pydantic_settings import BaseSettings

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Settings(BaseSettings):
    APP_NAME: str = "IRIS - Intelligent Reliability & Insight System"
    API_V1_STR: str = "/api/v1"
    GROQ_API_KEY: str = ""
    FRONTEND_URL: str = "http://localhost:3000"
    ANONYMIZED_TELEMETRY: str = "False"
    API_SECRET_KEY: str = "demo-secret-key-123"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/data/database/iris.db"
    CHROMA_DB_DIR: str = f"{BASE_DIR}/data/chroma_db"
    DOCUMENTS_DIR: str = f"{BASE_DIR}/data/documents"
    KNOWLEDGE_GRAPH_FILE: str = f"{BASE_DIR}/data/knowledge_graph.json"
    
    # WebSocket config
    WS_HEARTBEAT_INTERVAL: int = 10
    
    class Config:
        env_file = ".env"

settings = Settings()
