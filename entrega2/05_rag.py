"""Paso 5. Pipeline RAG del experimento: cada una de las 20 preguntas se ejecuta con las 3 estrategias.

Por cada ejecucion: recupera los top-k chunks (con filtros si la pregunta es hibrida) y, si la pregunta
es de imagen, las imagenes mas parecidas; genera la respuesta con el LLM de Groq y guarda todo en
consulta (ejecucion) y resultado (ranking con posicion y score).
Es reanudable: si se interrumpe, al correrlo de nuevo salta las ejecuciones ya guardadas.
Uso: python 05_rag.py [--pregunta N]
"""
import sys
import time

import config
import modelos
import recuperacion as rec

PROMPT = """Eres un asistente de vigilancia epidemiologica de la Secretaria de Salud de Caldas.
Responde la pregunta usando UNICAMENTE la informacion del contexto. Si el contexto no tiene la respuesta, dilo.
Responde en el mismo idioma de la pregunta, en un parrafo breve (maximo 120 palabras), con los datos numericos exactos del contexto
y menciona entre corchetes el titulo del documento del que sale cada dato.

Contexto:
{contexto}

Pregunta: {pregunta}
Respuesta:"""


def generar(pregunta, contexto):
    if config.SIMULADO:
        return "Respuesta simulada: " + contexto[:200].replace("\n", " ")
    msg = modelos.llm(config.MODELO_LLM).invoke(PROMPT.format(contexto=contexto, pregunta=pregunta))
    time.sleep(config.PAUSA_LLM)
    return msg.content.strip()


def main():
    solo = int(sys.argv[sys.argv.index("--pregunta") + 1]) if "--pregunta" in sys.argv else None
    filtros = rec.cargar_filtros()
    conn = config.conectar()
    cur = conn.cursor()
    rec.preparar(cur)
    cur.execute("SELECT id_estrategia, nombre FROM estrategia_chunking ORDER BY id_estrategia")
    estrategias = cur.fetchall()
    cur.execute("""SELECT p.id_pregunta, p.texto_pregunta, p.tipo_consulta, q.vector_embedding, qc.vector_embedding
                   FROM pregunta p JOIN query_embeddings q USING (id_pregunta) JOIN query_embeddings_clip qc USING (id_pregunta)
                   ORDER BY p.id_pregunta""")
    preguntas = cur.fetchall()
    modelo_llm = "simulado" if config.SIMULADO else config.MODELO_LLM
    hechas = 0

    for pid, texto, tipo, v384, v512 in preguntas:
        if solo and pid != solo:
            continue
        f = filtros.get(pid) if tipo == "hibrida" else None
        for eid, enombre in estrategias:
            cur.execute("SELECT 1 FROM consulta WHERE id_pregunta = %s AND id_estrategia = %s AND modelo_llm = %s AND top_k = %s",
                        (pid, eid, modelo_llm, config.TOP_K))
            if cur.fetchone():
                continue
            chunks = rec.buscar_chunks(cur, v384, eid, config.TOP_K, f)
            if not chunks and f:          # si los filtros no dejan ningun chunk se busca sin filtros
                chunks = rec.buscar_chunks(cur, v384, eid, config.TOP_K)
            imagenes = rec.buscar_imagenes(cur, v384, v512, config.TOP_K_IMAGENES, f) if tipo == "imagen" else []
            contexto = "\n\n".join([f"[{c['titulo']}] {c['texto']}" for c in chunks] +
                                   [f"[Imagen de: {im['titulo']}] {im['descripcion']}" for im in imagenes])
            try:
                respuesta = generar(texto, contexto)
            except Exception as e:  # limite de la API u otro error: se guarda lo hecho y se puede reanudar
                conn.commit()
                raise SystemExit(f"Error llamando al LLM ({e}). Lo hecho quedo guardado; vuelve a correr el script para continuar.")
            cur.execute("""INSERT INTO consulta (id_pregunta, id_usuario, id_estrategia, top_k, modelo_llm, respuesta_generada)
                           VALUES (%s, 1, %s, %s, %s, %s) RETURNING id_consulta""", (pid, eid, config.TOP_K, modelo_llm, respuesta))
            cid = cur.fetchone()[0]
            for pos, c in enumerate(chunks, start=1):
                cur.execute("INSERT INTO resultado (id_consulta, id_chunk, posicion, score_similitud) VALUES (%s, %s, %s, %s)",
                            (cid, c["id_chunk"], pos, round(c["score"], 6)))
            for pos, im in enumerate(imagenes, start=1):
                cur.execute("INSERT INTO resultado (id_consulta, id_imagen, posicion, score_similitud) VALUES (%s, %s, %s, %s)",
                            (cid, im["id_imagen"], pos, round(im["score"], 6)))
            conn.commit()
            hechas += 1
            print(f"P{pid:02d} [{enombre:14s}] -> {respuesta[:90]}...")

    conn.close()
    print(f"Listo: {hechas} ejecuciones nuevas. Siguiente paso: python 06_evaluar_ragas.py")


if __name__ == "__main__":
    main()
