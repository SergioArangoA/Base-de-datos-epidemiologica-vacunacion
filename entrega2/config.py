"""Configuracion comun de la Entrega 2. Los valores se leen del archivo .env (ver .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://admin:admin123@localhost:5432/epidemiologia")

# Modelos de embeddings
MODELO_TEXTO = os.getenv("MODELO_TEXTO", "intfloat/multilingual-e5-small")             # 384 dimensiones
MODELO_CLIP_IMAGEN = os.getenv("MODELO_CLIP_IMAGEN", "clip-ViT-B-32")                  # 512 dimensiones
MODELO_CLIP_TEXTO = os.getenv("MODELO_CLIP_TEXTO", "sentence-transformers/clip-ViT-B-32-multilingual-v1")  # 512

# LLM (Groq)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODELO_LLM = os.getenv("MODELO_LLM", "openai/gpt-oss-20b")
MODELO_EVAL = os.getenv("MODELO_EVAL", "openai/gpt-oss-120b")
MODELO_VISION = os.getenv("MODELO_VISION", "qwen/qwen3.8-27b")   # responde las preguntas de imagen (recibe las imagenes)
MAX_IMAGENES_VISION = int(os.getenv("MAX_IMAGENES_VISION", "2"))   # imagenes que se envian al modelo con vision
PAUSA_VISION = float(os.getenv("PAUSA_VISION", "65"))              # segundos entre llamadas con imagenes (limite por minuto)
PAUSA_LLM = float(os.getenv("PAUSA_LLM", "2"))          # segundos entre llamadas (plan gratuito)

# Experimento
TOP_K = int(os.getenv("TOP_K", "5"))
TOP_K_IMAGENES = int(os.getenv("TOP_K_IMAGENES", "3"))
ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
MAX_TOKENS_CHUNK = 450      # tope de seguridad para semantic (el modelo admite 512)
MIN_TOKENS_CHUNK = 40       # semantic no corta un chunk con menos tokens que esto

# Modo simulado: vectores y respuestas falsas para probar el flujo sin descargar modelos ni usar la API.
SIMULADO = os.getenv("SIMULADO", "0") == "1"

CORPUS = BASE / "corpus"
RESULTADOS = BASE / "resultados"
RESULTADOS.mkdir(exist_ok=True)


def conectar():
    import psycopg
    from pgvector.psycopg import register_vector
    conn = psycopg.connect(DATABASE_URL, autocommit=False)
    register_vector(conn)
    return conn
