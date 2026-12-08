"""Carga de modelos de embeddings y del LLM.

- Texto (384): intfloat/multilingual-e5-small. Usa los prefijos "passage: " para los documentos
  y "query: " para las preguntas, como recomienda el modelo. Admite hasta 512 tokens.
- Imagen (512): CLIP ViT-B/32 (codificador de imagen).
- Texto para buscar imagenes (512): clip-ViT-B-32-multilingual-v1, alineado con el anterior.
"""
import hashlib
from functools import lru_cache

import numpy as np

import config


# ------------------------------------------------------------------ modo simulado
def _vector_falso(texto: str, dim: int) -> np.ndarray:
    semilla = int(hashlib.md5(texto.encode("utf-8")).hexdigest()[:8], 16)
    v = np.random.default_rng(semilla).normal(size=dim)
    return (v / np.linalg.norm(v)).astype(np.float32)


class _TokenizadorSimulado:
    def encode(self, texto, add_special_tokens=False):
        return texto.split()

    def decode(self, ids, skip_special_tokens=True):
        return " ".join(ids)


# ------------------------------------------------------------------ texto (e5)
@lru_cache(maxsize=1)
def _modelo_texto():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.MODELO_TEXTO)


def tokenizador():
    return _TokenizadorSimulado() if config.SIMULADO else _modelo_texto().tokenizer


def contar_tokens(texto: str) -> int:
    return len(tokenizador().encode(texto, add_special_tokens=False))


def embed_pasajes(textos):
    textos = [f"passage: {t}" for t in textos]
    if config.SIMULADO:
        return np.stack([_vector_falso(t, 384) for t in textos])
    return _modelo_texto().encode(textos, batch_size=32, normalize_embeddings=True, show_progress_bar=len(textos) > 64)


def embed_consultas(textos):
    textos = [f"query: {t}" for t in textos]
    if config.SIMULADO:
        return np.stack([_vector_falso(t, 384) for t in textos])
    return _modelo_texto().encode(textos, batch_size=32, normalize_embeddings=True)


# ------------------------------------------------------------------ CLIP
@lru_cache(maxsize=1)
def _clip_imagen():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.MODELO_CLIP_IMAGEN)


@lru_cache(maxsize=1)
def _clip_texto():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.MODELO_CLIP_TEXTO)


def embed_imagenes(rutas):
    if config.SIMULADO:
        return np.stack([_vector_falso(str(r), 512) for r in rutas])
    from PIL import Image
    imgs = [Image.open(r).convert("RGB") for r in rutas]
    return _clip_imagen().encode(imgs, batch_size=16, normalize_embeddings=True, show_progress_bar=True)


def embed_texto_clip(textos):
    if config.SIMULADO:
        return np.stack([_vector_falso("clip:" + t, 512) for t in textos])
    return _clip_texto().encode(textos, normalize_embeddings=True)


# ------------------------------------------------------------------ LLM
@lru_cache(maxsize=2)
def llm(modelo: str):
    from langchain_groq import ChatGroq
    if not config.GROQ_API_KEY:
        raise SystemExit("Falta GROQ_API_KEY en el archivo .env (creala gratis en https://console.groq.com/keys).")
    extra = {}
    if "gpt-oss" in modelo:   # modelo de razonamiento: razonamiento corto y separado de la respuesta
        extra = {"reasoning_effort": "low", "reasoning_format": "hidden"}
    return ChatGroq(model=modelo, temperature=0, api_key=config.GROQ_API_KEY, max_retries=6,
                    max_tokens=4096, **extra)


@lru_cache(maxsize=1)
def llm_vision():
    """LLM con vision de Groq: recibe texto e imagenes (hasta 3 por solicitud)."""
    from langchain_groq import ChatGroq
    if not config.GROQ_API_KEY:
        raise SystemExit("Falta GROQ_API_KEY en el archivo .env (creala gratis en https://console.groq.com/keys).")
    return ChatGroq(model=config.MODELO_VISION, temperature=0, api_key=config.GROQ_API_KEY, max_retries=6,
                    max_tokens=2048, reasoning_format="hidden")
