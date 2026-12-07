"""Paso 5. Pipeline RAG del experimento: cada una de las 20 preguntas se ejecuta con las 3 estrategias.

Por cada ejecucion: recupera los top-k chunks (con filtros si la pregunta es hibrida) y, si la pregunta
es de imagen, las imagenes mas parecidas (CLIP + descripcion, fusionadas con RRF).
- Preguntas de texto e hibridas: responde el LLM de texto (MODELO_LLM).
- Preguntas de imagen: responde un LLM con vision (MODELO_VISION), que recibe las imagenes recuperadas
  ademas del texto, asi que puede describir lo que muestra la figura.
Todo se guarda en consulta (ejecucion) y resultado (ranking con posicion y score).
Es reanudable: si se interrumpe, al correrlo de nuevo salta las ejecuciones ya guardadas.

Uso: python 05_rag.py [--pregunta N] [--rehacer-imagen]
  --rehacer-imagen  guarda en resultados/imagen_v1_solo_texto.csv las respuestas y metricas de las preguntas
                    de imagen generadas antes solo con texto, las borra y las vuelve a generar con vision.
"""
import base64
import csv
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

PROMPT_VISION = """Eres un asistente de vigilancia epidemiologica de la Secretaria de Salud de Caldas.
Se adjuntan las imagenes mejor clasificadas para esta pregunta (en el mismo orden que en el contexto) y el texto recuperado.
Responde la pregunta usando UNICAMENTE las imagenes y el contexto. Elige la imagen que mejor responde la pregunta,
indica cual es (con el titulo entre corchetes) y describe lo que muestra: tipo de grafica, periodo, valores maximos,
tendencia y los datos numericos que se vean o que aparezcan en el contexto. No digas que no puedes ver la imagen.
Si ninguna imagen ni el contexto responden la pregunta, dilo.
Responde en el mismo idioma de la pregunta, en un parrafo breve (maximo 120 palabras).

Contexto:
{contexto}

Pregunta: {pregunta}
Respuesta:"""


def _texto_respuesta(msg):
    return (msg.content if isinstance(msg.content, str) else " ".join(
        b.get("text", "") for b in msg.content if isinstance(b, dict))).strip()


def generar(pregunta, contexto):
    if config.SIMULADO:
        return "Respuesta simulada: " + contexto[:200].replace("\n", " ")
    for _ in range(3):   # a veces el modelo devuelve una respuesta vacia: se reintenta
        msg = modelos.llm(config.MODELO_LLM).invoke(PROMPT.format(contexto=contexto, pregunta=pregunta))
        time.sleep(config.PAUSA_LLM)
        texto = _texto_respuesta(msg)
        if texto:
            return texto
    raise RuntimeError("el modelo devolvio una respuesta vacia 3 veces seguidas")


def generar_con_imagenes(pregunta, contexto, imagenes):
    """Envia al LLM con vision el prompt y las imagenes recuperadas (codificadas en base64)."""
    if config.SIMULADO:
        return "Respuesta simulada con vision: " + "; ".join(im["titulo"] for im in imagenes)
    from langchain_core.messages import HumanMessage
    partes = [{"type": "text", "text": PROMPT_VISION.format(contexto=contexto, pregunta=pregunta)}]
    # Cada imagen cuenta como ~2 048 tokens de entrada y el plan gratuito admite 7 000 tokens de entrada por minuto:
    # se envian las MAX_IMAGENES_VISION mejores imagenes (por defecto 2) y se espera PAUSA_VISION segundos entre llamadas.
    for im in imagenes[:config.MAX_IMAGENES_VISION]:
        datos = base64.b64encode((config.BASE / im["ruta"]).read_bytes()).decode()
        partes.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{datos}"}})
    for _ in range(3):
        msg = modelos.llm_vision().invoke([HumanMessage(content=partes)])
        time.sleep(config.PAUSA_VISION)
        texto = _texto_respuesta(msg)
        if texto:
            return texto
    raise RuntimeError("el modelo con vision devolvio una respuesta vacia 3 veces seguidas")


def rehacer_imagen(cur, conn):
    """Respalda en CSV las ejecuciones de imagen hechas solo con texto y las borra para regenerarlas con vision."""
    cur.execute("""SELECT p.id_pregunta, ec.nombre, c.modelo_llm, c.respuesta_generada,
                          e.faithfulness, e.answer_relevancy, e.context_recall, e.modelo_eval
                   FROM consulta c JOIN pregunta p USING (id_pregunta) JOIN estrategia_chunking ec USING (id_estrategia)
                   LEFT JOIN evaluacion e USING (id_consulta)
                   WHERE p.tipo_consulta = 'imagen' AND c.modelo_llm <> %s
                   ORDER BY p.id_pregunta, ec.id_estrategia""", (modelo_de("imagen"),))
    filas = cur.fetchall()
    if not filas:
        print("No hay ejecuciones de imagen hechas solo con texto; no se borra nada.")
        return
    archivo = config.RESULTADOS / "imagen_v1_solo_texto.csv"
    with open(archivo, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["id_pregunta", "estrategia", "modelo_llm", "respuesta", "faithfulness",
                                  "answer_relevancy", "context_recall", "modelo_eval"], *filas])
    cur.execute("""DELETE FROM consulta c USING pregunta p
                   WHERE p.id_pregunta = c.id_pregunta AND p.tipo_consulta = 'imagen' AND c.modelo_llm <> %s""",
                (modelo_de("imagen"),))
    conn.commit()
    print(f"{len(filas)} ejecuciones de imagen (solo texto) respaldadas en {archivo.name} y borradas; se regeneran con vision.")


def modelo_de(tipo):
    if config.SIMULADO:
        return "simulado-vision" if tipo == "imagen" else "simulado"
    return config.MODELO_VISION if tipo == "imagen" else config.MODELO_LLM


def main():
    solo = int(sys.argv[sys.argv.index("--pregunta") + 1]) if "--pregunta" in sys.argv else None
    filtros = rec.cargar_filtros()
    conn = config.conectar()
    cur = conn.cursor()
    rec.preparar(cur)
    # ejecuciones con respuesta vacia (de corridas anteriores) se borran para repetirlas
    cur.execute("DELETE FROM consulta WHERE coalesce(trim(respuesta_generada), '') = ''")
    if cur.rowcount:
        print(f"Se borraron {cur.rowcount} ejecuciones con respuesta vacia; se van a repetir.")
    conn.commit()
    if "--rehacer-imagen" in sys.argv:
        rehacer_imagen(cur, conn)
    cur.execute("SELECT id_estrategia, nombre FROM estrategia_chunking ORDER BY id_estrategia")
    estrategias = cur.fetchall()
    cur.execute("""SELECT p.id_pregunta, p.texto_pregunta, p.tipo_consulta, q.vector_embedding, qc.vector_embedding
                   FROM pregunta p JOIN query_embeddings q USING (id_pregunta) JOIN query_embeddings_clip qc USING (id_pregunta)
                   ORDER BY p.id_pregunta""")
    preguntas = cur.fetchall()
    hechas = 0

    for pid, texto, tipo, v384, v512 in preguntas:
        if solo and pid != solo:
            continue
        f = filtros.get(pid) if tipo == "hibrida" else None
        for eid, enombre in estrategias:
            cur.execute("SELECT 1 FROM consulta WHERE id_pregunta = %s AND id_estrategia = %s AND top_k = %s",
                        (pid, eid, config.TOP_K))
            if cur.fetchone():
                continue
            chunks = rec.buscar_chunks(cur, v384, eid, config.TOP_K, f)
            if not chunks and f:          # si los filtros no dejan ningun chunk se busca sin filtros
                chunks = rec.buscar_chunks(cur, v384, eid, config.TOP_K)
            imagenes = rec.buscar_imagenes(cur, v384, v512, config.TOP_K_IMAGENES, f) if tipo == "imagen" else []
            chunks_ctx = chunks[:3] if imagenes else chunks   # en las de imagen se deja espacio para las imagenes
            contexto = "\n\n".join([f"[Imagen {i} de: {im['titulo']}] {im['descripcion']}"
                                    for i, im in enumerate(imagenes[:config.MAX_IMAGENES_VISION], 1)] +
                                   [f"[{c['titulo']}] {c['texto']}" for c in chunks_ctx])
            try:
                respuesta = generar_con_imagenes(texto, contexto, imagenes) if imagenes else generar(texto, contexto)
            except Exception as e:  # limite de la API u otro error: se guarda lo hecho y se puede reanudar
                conn.commit()
                raise SystemExit(f"Error llamando al LLM ({e}). Lo hecho quedo guardado; vuelve a correr el script para continuar.")
            cur.execute("""INSERT INTO consulta (id_pregunta, id_usuario, id_estrategia, top_k, modelo_llm, respuesta_generada)
                           VALUES (%s, 1, %s, %s, %s, %s) RETURNING id_consulta""",
                        (pid, eid, config.TOP_K, modelo_de("imagen" if imagenes else "texto"), respuesta))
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
