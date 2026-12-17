from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    #claude API congiiguration
    ANTHROPIC_API_KEY: str
    CLAUDE_MODEL: str
    CLAUDE_REWRITE_MODEL: str

    #Embedding configuration
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    #Qdrant configuration
    QDRANT_MODE: str = "embedded"
    QDRANT_URL: str = "http://localhost:6333"

    #storage configuration
    TEMP_DIR: str = "./temp/docchat"

    #Session configuration
    SESSION_IDLE_TTL_SECONDS: int = 1800
    SWEEPER_INTERVAL_SECONDS: int = 60

    #Document limits
    MAX_FILE_MB: int = 10
    MAX_PAGES: int = 30
    MAX_DOCS_PER_SESSION: int = 10

    #Chunking configuration
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 100

    #Retrival configuration
    TOP_K: int = 8
    SCORE_THRESHOLD: float = 0.30
    HISTORY_TURNS_FOR_REWRITE: int = 4

    #Frontend configuration
    CORS_ORIGINS: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        case_sensitive = True
    )

settings = Settings()
