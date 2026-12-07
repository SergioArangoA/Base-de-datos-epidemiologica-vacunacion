-- ============================================================
-- CONSULTAS DE EJEMPLO (demuestran lo que el modelo v2 permite)
-- Los vectores :q384 / :q512 se toman de query_embeddings(_clip).
-- score = 1 - distancia coseno (operador <=> de pgvector).
-- ============================================================

-- 1) SQL clasica: imagenes etiquetadas como 'mapa de casos'
SELECT i.id_imagen, i.ruta_archivo, d.titulo
FROM imagen i
JOIN imagen_etiqueta ie ON ie.id_imagen = i.id_imagen
JOIN etiqueta e         ON e.id_etiqueta = ie.id_etiqueta
JOIN documento d        ON d.id_documento = i.id_documento
WHERE e.nombre = 'mapa de casos';

-- 2) SQL clasica: personas vacunadas por vacuna y region en 2026
SELECT v.nombre AS vacuna, r.nombre_region, COUNT(DISTINCT da.id_persona) AS personas
FROM dosis_aplicada da
JOIN vacuna v  ON v.id_vacuna = da.id_vacuna
JOIN centro c  ON c.id_centro = da.id_centro
JOIN region r  ON r.id_region = c.id_region
WHERE da.fecha_aplicacion >= DATE '2026-01-01'
GROUP BY v.nombre, r.nombre_region
ORDER BY personas DESC;

-- 3) SQL clasica: efectos secundarios mas frecuentes por vacuna
SELECT v.nombre AS vacuna, es.descripcion AS efecto, COUNT(*) AS casos
FROM dosis_efecto de
JOIN dosis_aplicada da   ON da.id_dosis = de.id_dosis
JOIN vacuna v            ON v.id_vacuna = da.id_vacuna
JOIN efecto_secundario es ON es.id_efecto = de.id_efecto
GROUP BY v.nombre, es.descripcion
ORDER BY casos DESC;

-- 4) Vectorial texto->texto: top-5 chunks (estrategia semantic)
SELECT et.id_chunk, d.titulo,
       1 - (et.vector_embedding <=> qe.vector_embedding) AS score
FROM embeddings_texto et
JOIN documento d ON d.id_documento = et.id_documento
JOIN estrategia_chunking ec ON ec.id_estrategia = et.id_estrategia
CROSS JOIN (SELECT vector_embedding FROM query_embeddings WHERE id_pregunta = 1) qe
WHERE ec.nombre = 'semantic'
ORDER BY et.vector_embedding <=> qe.vector_embedding
LIMIT 5;

-- 5) Vectorial texto->imagen (espacio CLIP): pregunta 3, curva epidemica del brote de dengue en La Dorada
SELECT i.id_imagen, i.ruta_archivo,
       1 - (ei.vector_embedding <=> qc.vector_embedding) AS score
FROM embeddings_imagen ei
JOIN imagen i ON i.id_imagen = ei.id_imagen
CROSS JOIN (SELECT vector_embedding FROM query_embeddings_clip WHERE id_pregunta = 3) qc
ORDER BY ei.vector_embedding <=> qc.vector_embedding
LIMIT 5;

-- 6) HIBRIDA (la que la revision dijo que no se podia expresar):
--    "informes sobre el virus del dengue, en espanol, de 2025 en adelante,
--     similares a la pregunta 1"
SELECT d.titulo, d.fecha_publicacion, et.numero_chunk,
       1 - (et.vector_embedding <=> qe.vector_embedding) AS score
FROM embeddings_texto et
JOIN documento d        ON d.id_documento = et.id_documento
JOIN documento_virus dv ON dv.id_documento = d.id_documento
JOIN virus vi           ON vi.id_virus = dv.id_virus
JOIN estrategia_chunking ec ON ec.id_estrategia = et.id_estrategia
CROSS JOIN (SELECT vector_embedding FROM query_embeddings WHERE id_pregunta = 1) qe
WHERE vi.nombre_virus = 'Dengue'
  AND d.idioma = 'es'
  AND d.fecha_publicacion >= DATE '2025-01-01'
  AND ec.nombre = 'semantic'
ORDER BY et.vector_embedding <=> qe.vector_embedding
LIMIT 5;

-- 7) HIBRIDA: imagenes de documentos sobre vacunas contra el sarampion,
--    publicados en 2026, ordenadas por similitud con la pregunta 15 (infografia de la triple viral)
SELECT DISTINCT ON (i.id_imagen) i.id_imagen, i.ruta_archivo, d.titulo,
       1 - (ei.vector_embedding <=> qc.vector_embedding) AS score
FROM embeddings_imagen ei
JOIN imagen i            ON i.id_imagen = ei.id_imagen
JOIN documento d         ON d.id_documento = i.id_documento
JOIN documento_vacuna dva ON dva.id_documento = d.id_documento
JOIN vacuna_virus vv     ON vv.id_vacuna = dva.id_vacuna
JOIN virus vi            ON vi.id_virus = vv.id_virus
CROSS JOIN (SELECT vector_embedding FROM query_embeddings_clip WHERE id_pregunta = 15) qc
WHERE vi.nombre_virus = 'Sarampion'
  AND EXTRACT(YEAR FROM d.fecha_publicacion) = 2026
ORDER BY i.id_imagen, score DESC;

-- 8) EXPERIMENTO: promedio de metricas RAGAS por estrategia
SELECT ec.nombre AS estrategia,
       COUNT(*)                          AS n_consultas,
       ROUND(AVG(e.faithfulness)::numeric, 3)     AS faithfulness,
       ROUND(AVG(e.answer_relevancy)::numeric, 3) AS answer_relevancy,
       ROUND(AVG(e.context_recall)::numeric, 3)   AS context_recall,
       ROUND(AVG(r.score_similitud)::numeric, 3)  AS score_medio_top_k
FROM evaluacion e
JOIN consulta c            ON c.id_consulta = e.id_consulta
JOIN estrategia_chunking ec ON ec.id_estrategia = c.id_estrategia
LEFT JOIN (SELECT id_consulta, AVG(score_similitud) AS score_similitud
           FROM resultado WHERE id_chunk IS NOT NULL GROUP BY id_consulta) r
       ON r.id_consulta = c.id_consulta
GROUP BY ec.nombre
ORDER BY faithfulness DESC;

-- 9) Trazabilidad: que chunks recupero cada consulta, en que orden y con que score
SELECT c.id_consulta, p.texto_pregunta, ec.nombre AS estrategia,
       r.posicion, r.score_similitud, d.titulo, et.numero_chunk
FROM resultado r
JOIN consulta c            ON c.id_consulta = r.id_consulta
JOIN pregunta p            ON p.id_pregunta = c.id_pregunta
JOIN estrategia_chunking ec ON ec.id_estrategia = c.id_estrategia
JOIN embeddings_texto et   ON et.id_chunk = r.id_chunk
JOIN documento d           ON d.id_documento = et.id_documento
ORDER BY c.id_consulta, r.posicion;
