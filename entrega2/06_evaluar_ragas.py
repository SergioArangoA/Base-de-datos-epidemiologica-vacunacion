"""Paso 6. Evaluacion automatica con RAGAS y registro en la tabla evaluacion.

Metricas principales: faithfulness, answer_relevancy, context_recall.
Metricas extra (nota extra): context_precision y answer_correctness (activar con --extra).
El LLM evaluador es de Groq (MODELO_EVAL) y los embeddings son los mismos e5 del proyecto.

Es reanudable y trabaja por lotes, para no pasarse de los limites del plan gratuito de Groq:
cada lote se guarda apenas termina. Si se corta por limite diario, se vuelve a correr al dia siguiente.
Uso: python 06_evaluar_ragas.py [--extra] [--lote 5]
     python 06_evaluar_ragas.py --solo-extra [--lote 5]
  --solo-extra  calcula SOLO context_precision y answer_correctness para las consultas que ya tienen las
                metricas principales y les faltan estas dos, y actualiza esas filas de evaluacion.
                Tambien es reanudable: si se acaba el cupo de Groq, se vuelve a correr y sigue con las que falten.
"""
import math
import sys
import warnings

import config

warnings.filterwarnings("ignore", category=DeprecationWarning)


def evaluar_lote(muestras, extra, solo_extra=False):
    if config.SIMULADO:
        import random
        r = random.Random(len(muestras[0]["response"]))
        return [dict(faithfulness=r.uniform(.5, 1), answer_relevancy=r.uniform(.5, 1), context_recall=r.uniform(.3, 1),
                     context_precision=r.uniform(.3, 1) if (extra or solo_extra) else None, answer_correctness=r.uniform(.3, 1) if (extra or solo_extra) else None) for _ in muestras]

    from langchain_huggingface import HuggingFaceEmbeddings
    from ragas import EvaluationDataset, evaluate
    from ragas.dataset_schema import SingleTurnSample
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import answer_correctness, answer_relevancy, context_precision, context_recall, faithfulness
    from ragas.run_config import RunConfig

    import modelos
    answer_relevancy.strictness = 1          # 1 pregunta generada por respuesta: ahorra llamadas en el plan gratuito
    if solo_extra:
        metricas = [context_precision, answer_correctness]
    else:
        metricas = [faithfulness, answer_relevancy, context_recall] + ([context_precision, answer_correctness] if extra else [])
    llm = LangchainLLMWrapper(modelos.llm(config.MODELO_EVAL))
    emb = LangchainEmbeddingsWrapper(HuggingFaceEmbeddings(model_name=config.MODELO_TEXTO, encode_kwargs={"normalize_embeddings": True}))
    ds = EvaluationDataset(samples=[SingleTurnSample(**m) for m in muestras])
    res = evaluate(ds, metrics=metricas, llm=llm, embeddings=emb, raise_exceptions=False, show_progress=True,
                   run_config=RunConfig(max_workers=2, timeout=240, max_retries=10, max_wait=90))
    df = res.to_pandas()
    out = []
    for _, fila in df.iterrows():
        val = lambda c: None if c not in fila or fila[c] is None or (isinstance(fila[c], float) and math.isnan(fila[c])) else max(0.0, min(1.0, float(fila[c])))
        out.append({c: val(c) for c in ["faithfulness", "answer_relevancy", "context_recall", "context_precision", "answer_correctness"]})
    return out


def main():
    extra = "--extra" in sys.argv
    solo_extra = "--solo-extra" in sys.argv
    tam = int(sys.argv[sys.argv.index("--lote") + 1]) if "--lote" in sys.argv else 5
    conn = config.conectar()
    cur = conn.cursor()
    if solo_extra:
        cur.execute("""SELECT c.id_consulta, p.texto_pregunta, c.respuesta_generada, p.ground_truth
                       FROM consulta c JOIN pregunta p USING (id_pregunta) JOIN evaluacion e USING (id_consulta)
                       WHERE e.context_precision IS NULL OR e.answer_correctness IS NULL
                       ORDER BY c.id_consulta""")
    else:
        cur.execute("""SELECT c.id_consulta, p.texto_pregunta, c.respuesta_generada, p.ground_truth
                       FROM consulta c JOIN pregunta p USING (id_pregunta)
                       WHERE c.respuesta_generada IS NOT NULL
                         AND NOT EXISTS (SELECT 1 FROM evaluacion e WHERE e.id_consulta = c.id_consulta)
                       ORDER BY c.id_consulta""")
    pendientes = cur.fetchall()
    print(f"{len(pendientes)} consultas por evaluar" + (" (solo context_precision y answer_correctness)." if solo_extra else "."))
    modelo_eval = "simulado" if config.SIMULADO else config.MODELO_EVAL

    for i in range(0, len(pendientes), tam):
        lote = pendientes[i:i + tam]
        muestras = []
        for cid, preg, resp, gt in lote:
            cur.execute("""SELECT COALESCE('[' || d.titulo || '] ' || et.contenido_chunk, '[Imagen de: ' || d2.titulo || '] ' || im.descripcion)
                           FROM resultado r
                           LEFT JOIN embeddings_texto et ON et.id_chunk = r.id_chunk LEFT JOIN documento d ON d.id_documento = et.id_documento
                           LEFT JOIN imagen im ON im.id_imagen = r.id_imagen LEFT JOIN documento d2 ON d2.id_documento = im.id_documento
                           WHERE r.id_consulta = %s ORDER BY (r.id_chunk IS NULL), r.posicion""", (cid,))
            muestras.append(dict(user_input=preg, response=resp, retrieved_contexts=[x[0] for x in cur.fetchall()], reference=gt))
        try:
            resultados = evaluar_lote(muestras, extra, solo_extra)
        except Exception as e:
            raise SystemExit(f"Error en la evaluacion ({e}). Lo evaluado quedo guardado; vuelve a correr el script para continuar.")
        guardadas = 0
        if solo_extra:
            for (cid, *_), m in zip(lote, resultados):
                if m["context_precision"] is None and m["answer_correctness"] is None:
                    continue                  # fallo del LLM evaluador: se reintenta en la proxima corrida
                cur.execute("""UPDATE evaluacion SET context_precision = COALESCE(%s, context_precision),
                                                     answer_correctness = COALESCE(%s, answer_correctness)
                               WHERE id_consulta = %s""", (m["context_precision"], m["answer_correctness"], cid))
                guardadas += 1
            conn.commit()
            print(f"Lote {i // tam + 1}: {guardadas}/{len(lote)} evaluaciones actualizadas.")
            continue
        for (cid, *_), m in zip(lote, resultados):
            if m["faithfulness"] is None or m["answer_relevancy"] is None:
                continue                      # fallo del LLM evaluador: se reintenta en la proxima corrida
            cur.execute("""INSERT INTO evaluacion (id_consulta, faithfulness, answer_relevancy, context_recall, context_precision, answer_correctness, modelo_eval)
                           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                        (cid, m["faithfulness"], m["answer_relevancy"], m["context_recall"], m["context_precision"], m["answer_correctness"], modelo_eval))
            guardadas += 1
        conn.commit()
        print(f"Lote {i // tam + 1}: {guardadas}/{len(lote)} evaluaciones guardadas.")

    conn.close()
    print("Listo. Siguiente paso: python 07_analisis.py")


if __name__ == "__main__":
    main()
