"""Paso 4. Consultas de prueba: SQL clasicas, vectoriales e hibridas.
Guarda los resultados en resultados/consultas_prueba.md (sirven para el informe final).
Uso: python 04_consultas_prueba.py
"""
import config
import modelos
import recuperacion as rec

salida = []


def titulo(t):
    salida.append(f"\n## {t}\n")


def tabla(cols, filas):
    salida.append("| " + " | ".join(cols) + " |")
    salida.append("|" + "---|" * len(cols))
    for f in filas:
        salida.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ")[:160] for x in f) + " |")
    salida.append("")


def sql(cur, texto, params=()):
    cur.execute(texto, params)
    return [c.name for c in cur.description], cur.fetchall()


def main():
    conn = config.conectar()
    cur = conn.cursor()
    rec.preparar(cur)
    cur.execute("SELECT nombre, id_estrategia FROM estrategia_chunking")
    est = dict(cur.fetchall())
    salida.append("# Resultados de las consultas de prueba\n")

    # ------------------------------------------------------------- SQL clasicas
    titulo("1. SQL clasica: imagenes con las etiquetas 'curva epidemica' y 'dengue'")
    tabla(*sql(cur, """
        SELECT i.id_imagen, i.ruta_archivo, d.titulo
        FROM imagen i JOIN documento d ON d.id_documento = i.id_documento
        WHERE EXISTS (SELECT 1 FROM imagen_etiqueta ie JOIN etiqueta e USING (id_etiqueta) WHERE ie.id_imagen = i.id_imagen AND e.nombre = 'curva epidemica')
          AND EXISTS (SELECT 1 FROM imagen_etiqueta ie JOIN etiqueta e USING (id_etiqueta) WHERE ie.id_imagen = i.id_imagen AND e.nombre = 'dengue')
        ORDER BY i.id_imagen"""))

    titulo("2. SQL clasica: infecciones de dengue por municipio en 2026")
    tabla(*sql(cur, """
        SELECT r.nombre_region, COUNT(*) AS infecciones, MIN(i.fecha_inicio) AS primer_caso, MAX(i.fecha_inicio) AS ultimo_caso
        FROM infeccion i JOIN virus v USING (id_virus) JOIN region r ON r.id_region = i.id_region
        WHERE v.nombre_virus = 'Dengue' AND i.fecha_inicio >= '2026-01-01'
        GROUP BY r.nombre_region ORDER BY infecciones DESC"""))

    titulo("3. SQL clasica: eventos adversos de la triple viral por lote y severidad")
    tabla(*sql(cur, """
        SELECT l.codigo_lote, de.severidad, es.descripcion AS efecto, COUNT(*) AS casos
        FROM dosis_efecto de JOIN dosis_aplicada da USING (id_dosis) JOIN lote l ON l.id_lote = da.id_lote
             JOIN vacuna va ON va.id_vacuna = da.id_vacuna JOIN efecto_secundario es ON es.id_efecto = de.id_efecto
        WHERE va.nombre = 'Triple viral (SRP)'
        GROUP BY l.codigo_lote, de.severidad, es.descripcion ORDER BY l.codigo_lote, casos DESC"""))

    titulo("4. SQL clasica: personas vacunadas por vacuna (primeras y segundas dosis)")
    tabla(*sql(cur, """
        SELECT va.nombre AS vacuna,
               COUNT(*) FILTER (WHERE da.numero_dosis = 1) AS primeras_dosis,
               COUNT(*) FILTER (WHERE da.numero_dosis = 2) AS segundas_dosis
        FROM dosis_aplicada da JOIN vacuna va USING (id_vacuna)
        GROUP BY va.nombre ORDER BY primeras_dosis DESC"""))

    titulo("5. SQL clasica: sintomas mas frecuentes en infecciones de sarampion")
    tabla(*sql(cur, """
        SELECT s.descripcion AS sintoma, COUNT(*) AS casos,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM infeccion i JOIN virus v USING (id_virus) WHERE v.nombre_virus = 'Sarampion'), 1) AS porcentaje
        FROM sintoma_infeccion si JOIN sintoma s USING (id_sintoma) JOIN infeccion i USING (id_infeccion) JOIN virus v USING (id_virus)
        WHERE v.nombre_virus = 'Sarampion' GROUP BY s.descripcion ORDER BY casos DESC LIMIT 6"""))

    # ------------------------------------------------------------- vectoriales
    q = "¿Cuáles son los signos de alarma del dengue?"
    vq = modelos.embed_consultas([q])[0]
    titulo(f"6. Vectorial texto -> texto: \"{q}\" (top 3 por estrategia)")
    filas = []
    for n in config.ESTRATEGIAS:
        for r in rec.buscar_chunks(cur, vq, est[n], 3):
            filas.append((n, r["titulo"], r["numero_chunk"], f"{r['score']:.3f}", r["texto"][:120]))
    tabla(["estrategia", "documento", "chunk", "score", "fragmento"], filas)

    q = "gráfica de la curva epidémica de un brote de dengue"
    vqc = modelos.embed_texto_clip([q])[0]
    titulo(f"7. Vectorial texto -> imagen (CLIP): \"{q}\"")
    tabla(["id_imagen", "archivo", "score", "descripcion"],
          [(r["id_imagen"], r["ruta"], f"{r['score']:.3f}", r["descripcion"][:120]) for r in rec.buscar_imagenes_clip(cur, vqc, 5)])

    cur.execute("SELECT id_imagen, ruta_archivo FROM imagen WHERE ruta_archivo LIKE '%%brote_01_curva%%'")
    iid, ruta = cur.fetchone()
    titulo(f"8. Vectorial imagen -> imagen (CLIP): imagenes parecidas a {ruta}")
    tabla(["id_imagen", "archivo", "score", "descripcion"],
          [(r["id_imagen"], r["ruta"], f"{r['score']:.3f}", r["descripcion"][:120]) for r in rec.imagenes_similares(cur, iid, 5)])

    q = "infografía con el esquema de dosis de una vacuna"
    vq = modelos.embed_consultas([q])[0]
    titulo(f"9. Vectorial texto -> imagen por descripcion (e5): \"{q}\"")
    tabla(["id_imagen", "archivo", "score", "descripcion"],
          [(r["id_imagen"], r["ruta"], f"{r['score']:.3f}", r["descripcion"][:120]) for r in rec.buscar_imagenes_descripcion(cur, vq, 5)])

    # ------------------------------------------------------------- hibridas
    q = "gráfica de casos de dengue por semana"
    f = dict(virus="Dengue", idioma="es", fecha_desde="2026-01-01", fecha_hasta="2026-12-31")
    titulo(f"10. Hibrida: imagenes de dengue asociadas a documentos en espanol publicados en 2026, similares a \"{q}\"")
    tabla(["id_imagen", "documento", "score", "descripcion"],
          [(r["id_imagen"], r["titulo"], f"{r['score']:.3f}", r["descripcion"][:110]) for r in rec.buscar_imagenes_clip(cur, modelos.embed_texto_clip([q])[0], 5, f)])

    q = "medidas de control recomendadas durante el brote"
    f = dict(virus="Dengue", tipo_documento="informe_brote", idioma="es", fecha_desde="2026-01-01")
    titulo(f"11. Hibrida: fragmentos de informes de brote de dengue de 2026 similares a \"{q}\" (estrategia semantic)")
    tabla(["documento", "chunk", "score", "fragmento"],
          [(r["titulo"], r["numero_chunk"], f"{r['score']:.3f}", r["texto"][:130]) for r in rec.buscar_chunks(cur, modelos.embed_consultas([q])[0], est["semantic"], 5, f)])

    q = "measles weekly cases chart"
    f = dict(idioma="en", fecha_desde="2025-01-01", fecha_hasta="2025-12-31")
    titulo(f"12. Hibrida: imagenes de documentos en ingles publicados en 2025, similares a \"{q}\"")
    tabla(["id_imagen", "documento", "score", "descripcion"],
          [(r["id_imagen"], r["titulo"], f"{r['score']:.3f}", r["descripcion"][:110]) for r in rec.buscar_imagenes_clip(cur, modelos.embed_texto_clip([q])[0], 5, f)])

    q = "eventos adversos por lote"
    f = dict(vacuna="Triple viral (SRP)", tipo_documento="reporte_campana")
    titulo(f"13. Hibrida: reportes de campana de la triple viral similares a \"{q}\" (estrategia sentence-aware)")
    tabla(["documento", "chunk", "score", "fragmento"],
          [(r["titulo"], r["numero_chunk"], f"{r['score']:.3f}", r["texto"][:130]) for r in rec.buscar_chunks(cur, modelos.embed_consultas([q])[0], est["sentence-aware"], 5, f)])

    conn.rollback(); conn.close()
    (config.RESULTADOS / "consultas_prueba.md").write_text("\n".join(salida), encoding="utf-8")
    print("\n".join(salida[:40]))
    print(f"... Resultados completos en {config.RESULTADOS / 'consultas_prueba.md'}")


if __name__ == "__main__":
    main()
