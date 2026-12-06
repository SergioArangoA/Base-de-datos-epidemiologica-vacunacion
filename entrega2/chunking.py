"""Las tres estrategias de chunking del experimento.

fixed-size     : ventanas de N tokens (tokenizador del modelo de embeddings) con solapamiento.
sentence-aware : grupos de hasta K oraciones completas, con solapamiento de oraciones.
semantic       : une oraciones consecutivas mientras su similitud coseno sea >= umbral;
                 corta cuando cambia el tema (similitud < umbral), siempre que el chunk ya tenga un
                 minimo de tokens (evita fragmentos de una sola frase), o al llegar al tope de tokens.
Cada funcion recibe el texto del documento y devuelve la lista de chunks (str).
"""
import re

import numpy as np

import config
import modelos

_FIN_ORACION = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡0-9])")


def oraciones(texto: str):
    """Divide en oraciones. Los titulos cortos de seccion ("Sintomas.", "Resumen.") se unen a la oracion siguiente."""
    out = []
    for parrafo in re.split(r"\n\s*\n", texto):
        parrafo = " ".join(parrafo.split())
        if not parrafo:
            continue
        partes = [s.strip() for s in _FIN_ORACION.split(parrafo) if s.strip()]
        i = 0
        while i < len(partes):
            s = partes[i]
            while len(s.split()) <= 3 and i + 1 < len(partes):
                i += 1
                s = f"{s} {partes[i]}"
            out.append(s)
            i += 1
    return out


def fixed_size(texto: str, chunk_size: int, overlap: int):
    tok = modelos.tokenizador()
    ids = tok.encode(texto, add_special_tokens=False)
    paso = chunk_size - overlap
    chunks = []
    for ini in range(0, len(ids), paso):
        ventana = ids[ini:ini + chunk_size]
        chunks.append(tok.decode(ventana, skip_special_tokens=True).strip())
        if ini + chunk_size >= len(ids):
            break
    return [c for c in chunks if c]


def sentence_aware(texto: str, max_oraciones: int, overlap: int):
    ors = oraciones(texto)
    paso = max(1, max_oraciones - overlap)
    chunks = []
    for ini in range(0, len(ors), paso):
        chunks.append(" ".join(ors[ini:ini + max_oraciones]))
        if ini + max_oraciones >= len(ors):
            break
    return chunks


def semantic(texto: str, umbral: float):
    ors = oraciones(texto)
    if len(ors) <= 1:
        return ors
    vec = np.asarray(modelos.embed_consultas(ors))      # prefijo "query: " = similitud simetrica en e5
    sims = (vec[:-1] * vec[1:]).sum(axis=1)
    chunks, actual, tokens = [], [ors[0]], modelos.contar_tokens(ors[0])
    for i in range(1, len(ors)):
        t = modelos.contar_tokens(ors[i])
        cambio_tema = sims[i - 1] < umbral and tokens >= config.MIN_TOKENS_CHUNK
        if cambio_tema or tokens + t > config.MAX_TOKENS_CHUNK:
            chunks.append(" ".join(actual))
            actual, tokens = [ors[i]], t
        else:
            actual.append(ors[i])
            tokens += t
    chunks.append(" ".join(actual))
    return chunks


def aplicar(estrategia: dict, texto: str):
    n = estrategia["nombre"]
    if n == "fixed-size":
        return fixed_size(texto, estrategia["chunk_size"], estrategia["overlap_tokens"])
    if n == "sentence-aware":
        return sentence_aware(texto, estrategia["max_oraciones"], estrategia["overlap_oraciones"])
    if n == "semantic":
        return semantic(texto, float(estrategia["umbral_coseno"]))
    raise ValueError(n)
