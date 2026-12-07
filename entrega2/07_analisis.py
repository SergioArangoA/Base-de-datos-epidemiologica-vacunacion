"""Paso 7. Analisis del experimento de chunking: tablas y graficas para el informe final.
Genera en resultados/:
  metricas_por_estrategia.csv / .md   promedio y desviacion de cada metrica por estrategia
  metricas_por_pregunta.csv            metricas de cada pregunta con cada estrategia
  estadisticas_chunks.md               numero y tamano de chunks por estrategia, score medio de recuperacion
  grafica_metricas.png                 barras con el promedio de cada metrica por estrategia
Uso: python 07_analisis.py
"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config

METRICAS = ["faithfulness", "answer_relevancy", "context_recall", "context_precision", "answer_correctness"]


def main():
    conn = config.conectar()
    cur = conn.cursor()
    R = config.RESULTADOS

    cur.execute(f"""
        SELECT ec.nombre, COUNT(*) AS n,
               {', '.join(f'ROUND(AVG(e.{m})::numeric, 3), ROUND(STDDEV_SAMP(e.{m})::numeric, 3)' for m in METRICAS)}
        FROM evaluacion e JOIN consulta c USING (id_consulta) JOIN estrategia_chunking ec USING (id_estrategia)
        GROUP BY ec.nombre, ec.id_estrategia ORDER BY ec.id_estrategia""")
    filas = cur.fetchall()
    if not filas:
        raise SystemExit("Todavia no hay evaluaciones. Corre primero 05_rag.py y 06_evaluar_ragas.py.")
    cab = ["estrategia", "n"] + [x for m in METRICAS for x in (m, m + "_desv")]
    with open(R / "metricas_por_estrategia.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([cab, *filas])
    md = ["| Estrategia | n | " + " | ".join(METRICAS) + " |", "|---|---|" + "---|" * len(METRICAS)]
    for r in filas:
        celdas = [f"{r[2 + 2 * i]} ± {r[3 + 2 * i]}" if r[2 + 2 * i] is not None else "—" for i in range(len(METRICAS))]
        md.append(f"| {r[0]} | {r[1]} | " + " | ".join(celdas) + " |")
    (R / "metricas_por_estrategia.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))

    cur.execute(f"""
        SELECT p.id_pregunta, p.tipo_consulta, ec.nombre, {', '.join('ROUND(e.' + m + '::numeric, 3)' for m in METRICAS)}, c.respuesta_generada
        FROM evaluacion e JOIN consulta c USING (id_consulta) JOIN pregunta p USING (id_pregunta) JOIN estrategia_chunking ec USING (id_estrategia)
        ORDER BY p.id_pregunta, ec.id_estrategia""")
    with open(R / "metricas_por_pregunta.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["id_pregunta", "tipo", "estrategia", *METRICAS, "respuesta"], *cur.fetchall()])

    cur.execute("""
        SELECT ec.nombre, COUNT(et.id_chunk), ROUND(AVG(et.num_tokens)), MIN(et.num_tokens), MAX(et.num_tokens),
               (SELECT ROUND(AVG(r.score_similitud)::numeric, 3) FROM resultado r JOIN consulta c USING (id_consulta)
                 WHERE c.id_estrategia = ec.id_estrategia AND r.id_chunk IS NOT NULL),
               (SELECT ROUND(AVG(r.score_similitud)::numeric, 3) FROM resultado r JOIN consulta c USING (id_consulta)
                 WHERE c.id_estrategia = ec.id_estrategia AND r.id_chunk IS NOT NULL AND r.posicion = 1)
        FROM estrategia_chunking ec LEFT JOIN embeddings_texto et USING (id_estrategia)
        GROUP BY ec.nombre, ec.id_estrategia ORDER BY ec.id_estrategia""")
    md2 = ["| Estrategia | Chunks | Tokens promedio | Min | Max | Score medio top-k | Score medio top-1 |", "|---|---|---|---|---|---|---|"]
    md2 += ["| " + " | ".join(str(x) for x in r) + " |" for r in cur.fetchall()]
    (R / "estadisticas_chunks.md").write_text("\n".join(md2) + "\n", encoding="utf-8")
    print("\n" + "\n".join(md2))

    usadas = [m for i, m in enumerate(METRICAS) if any(r[2 + 2 * i] is not None for r in filas)]
    fig, ax = plt.subplots(figsize=(9, 5))
    w = 0.8 / len(filas)
    colores = ["#2b6cb0", "#c05621", "#2f855a"]
    for j, r in enumerate(filas):
        vals = [float(r[2 + 2 * METRICAS.index(m)]) for m in usadas]
        err = [float(r[3 + 2 * METRICAS.index(m)] or 0) for m in usadas]
        ax.bar([i + j * w for i in range(len(usadas))], vals, w, yerr=err, capsize=3, label=r[0], color=colores[j % 3])
    ax.set_xticks([i + w * (len(filas) - 1) / 2 for i in range(len(usadas))]); ax.set_xticklabels(usadas, rotation=15)
    ax.set_ylim(0, 1.05); ax.set_ylabel("Promedio (0 a 1)"); ax.set_title("Métricas RAGAS por estrategia de chunking")
    ax.legend(); ax.grid(axis="y", alpha=.3); fig.tight_layout(); fig.savefig(R / "grafica_metricas.png", dpi=120)

    # comparacion de las preguntas de imagen: generador solo texto (v1) vs generador con vision (v2)
    v1 = R / "imagen_v1_solo_texto.csv"
    if v1.exists():
        import statistics
        with open(v1, encoding="utf-8") as f:
            antes = list(csv.DictReader(f))
        cur.execute("""SELECT ec.nombre, e.faithfulness, e.answer_relevancy, e.context_recall
                       FROM evaluacion e JOIN consulta c USING (id_consulta) JOIN pregunta p USING (id_pregunta)
                       JOIN estrategia_chunking ec USING (id_estrategia) WHERE p.tipo_consulta = 'imagen'""")
        despues = cur.fetchall()
        prom = lambda xs: round(statistics.mean(xs), 3) if xs else None
        md3 = ["| Version | n | faithfulness | answer_relevancy | context_recall |", "|---|---|---|---|---|"]
        for nombre, filas_v, idx in [("v1: generador solo texto", antes, None), ("v2: generador con vision", despues, 1)]:
            if idx is None:
                vals = [[float(r[m]) for r in filas_v if r[m] not in ("", None)] for m in ("faithfulness", "answer_relevancy", "context_recall")]
            else:
                vals = [[float(r[i]) for r in filas_v if r[i] is not None] for i in (1, 2, 3)]
            md3.append(f"| {nombre} | {len(filas_v)} | " + " | ".join(str(prom(v)) for v in vals) + " |")
        (R / "comparacion_imagen_v1_v2.md").write_text("\n".join(md3) + "\n", encoding="utf-8")
        print("\nPreguntas de imagen, antes y despues de usar el modelo con vision:\n" + "\n".join(md3))

    mejor = max(filas, key=lambda r: (float(r[2]) + float(r[6] or 0)))
    print(f"\nEstrategia con mayor faithfulness + context_recall promedio: {mejor[0]}")
    print(f"Archivos generados en {R}")
    conn.close()


if __name__ == "__main__":
    main()
