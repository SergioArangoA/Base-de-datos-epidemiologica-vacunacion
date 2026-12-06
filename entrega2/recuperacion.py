"""Funciones de recuperacion vectorial e hibrida sobre pgvector (distancia coseno, operador <=>).
El score que se devuelve es la similitud coseno = 1 - distancia.
"""
import json


def preparar(cur):
    """Amplia la busqueda HNSW para que los filtros de las consultas hibridas no dejen menos de k resultados."""
    cur.execute("SET hnsw.ef_search = 200")
    try:
        cur.execute("SAVEPOINT sp_iter")
        cur.execute("SET hnsw.iterative_scan = relaxed_order")   # pgvector >= 0.8
        cur.execute("RELEASE SAVEPOINT sp_iter")
    except Exception:
        cur.execute("ROLLBACK TO SAVEPOINT sp_iter")


def _filtros_documento(f, alias="d"):
    """Construye las condiciones SQL de los filtros estructurados de una pregunta hibrida."""
    where, params = [], []
    f = f or {}
    if f.get("virus"):
        where.append(f"EXISTS (SELECT 1 FROM documento_virus dv JOIN virus v ON v.id_virus = dv.id_virus WHERE dv.id_documento = {alias}.id_documento AND v.nombre_virus = %s)")
        params.append(f["virus"])
    if f.get("vacuna"):
        where.append(f"EXISTS (SELECT 1 FROM documento_vacuna dva JOIN vacuna va ON va.id_vacuna = dva.id_vacuna WHERE dva.id_documento = {alias}.id_documento AND va.nombre = %s)")
        params.append(f["vacuna"])
    if f.get("idioma"):
        where.append(f"{alias}.idioma = %s"); params.append(f["idioma"])
    if f.get("tipo_documento"):
        where.append(f"{alias}.tipo_documento = %s"); params.append(f["tipo_documento"])
    if f.get("fecha_desde"):
        where.append(f"{alias}.fecha_publicacion >= %s"); params.append(f["fecha_desde"])
    if f.get("fecha_hasta"):
        where.append(f"{alias}.fecha_publicacion <= %s"); params.append(f["fecha_hasta"])
    return where, params


def buscar_chunks(cur, vector, id_estrategia, k, filtros=None):
    where, params = _filtros_documento(filtros)
    sql = f"""
        SELECT et.id_chunk, d.titulo, et.numero_chunk, et.contenido_chunk, 1 - (et.vector_embedding <=> %s) AS score
        FROM embeddings_texto et JOIN documento d ON d.id_documento = et.id_documento
        WHERE et.id_estrategia = %s {''.join(' AND ' + w for w in where)}
        ORDER BY et.vector_embedding <=> %s
        LIMIT %s"""
    cur.execute(sql, [vector, id_estrategia, *params, vector, k])
    return [dict(id_chunk=r[0], titulo=r[1], numero_chunk=r[2], texto=r[3], score=float(r[4])) for r in cur.fetchall()]


def buscar_imagenes_clip(cur, vector512, k, filtros=None):
    where, params = _filtros_documento(filtros)
    sql = f"""
        SELECT i.id_imagen, i.ruta_archivo, i.descripcion, d.titulo, 1 - (ei.vector_embedding <=> %s) AS score
        FROM embeddings_imagen ei JOIN imagen i ON i.id_imagen = ei.id_imagen JOIN documento d ON d.id_documento = i.id_documento
        {'WHERE ' + ' AND '.join(where) if where else ''}
        ORDER BY ei.vector_embedding <=> %s LIMIT %s"""
    cur.execute(sql, [vector512, *params, vector512, k])
    return [dict(id_imagen=r[0], ruta=r[1], descripcion=r[2], titulo=r[3], score=float(r[4])) for r in cur.fetchall()]


def buscar_imagenes_descripcion(cur, vector384, k, filtros=None):
    where, params = _filtros_documento(filtros)
    sql = f"""
        SELECT i.id_imagen, i.ruta_archivo, i.descripcion, d.titulo, 1 - (ed.vector_embedding <=> %s) AS score
        FROM embeddings_descripcion_imagen ed JOIN imagen i ON i.id_imagen = ed.id_imagen JOIN documento d ON d.id_documento = i.id_documento
        {'WHERE ' + ' AND '.join(where) if where else ''}
        ORDER BY ed.vector_embedding <=> %s LIMIT %s"""
    cur.execute(sql, [vector384, *params, vector384, k])
    return [dict(id_imagen=r[0], ruta=r[1], descripcion=r[2], titulo=r[3], score=float(r[4])) for r in cur.fetchall()]


def buscar_imagenes(cur, v384, v512, k, filtros=None):
    """Combina la busqueda visual (CLIP) y la busqueda por descripcion (e5) con Reciprocal Rank Fusion.
    El score guardado es el de CLIP si la imagen aparecio por CLIP; si no, el de la descripcion."""
    clip = buscar_imagenes_clip(cur, v512, k * 3, filtros)
    desc = buscar_imagenes_descripcion(cur, v384, k * 3, filtros)
    rrf, info = {}, {}
    for lista in (clip, desc):
        for pos, im in enumerate(lista):
            rrf[im["id_imagen"]] = rrf.get(im["id_imagen"], 0) + 1 / (60 + pos + 1)
            info.setdefault(im["id_imagen"], im)
    orden = sorted(rrf, key=rrf.get, reverse=True)[:k]
    return [info[i] for i in orden]


def imagenes_similares(cur, id_imagen, k):
    """Busqueda imagen -> imagen: usa el vector CLIP de una imagen como consulta."""
    cur.execute("""
        SELECT i.id_imagen, i.ruta_archivo, i.descripcion, 1 - (ei.vector_embedding <=> q.vector_embedding) AS score
        FROM embeddings_imagen ei JOIN imagen i ON i.id_imagen = ei.id_imagen,
             (SELECT vector_embedding FROM embeddings_imagen WHERE id_imagen = %s) q
        WHERE ei.id_imagen <> %s
        ORDER BY ei.vector_embedding <=> q.vector_embedding LIMIT %s""", (id_imagen, id_imagen, k))
    return [dict(id_imagen=r[0], ruta=r[1], descripcion=r[2], score=float(r[3])) for r in cur.fetchall()]


def cargar_filtros():
    import config
    preguntas = json.loads((config.BASE / "preguntas" / "preguntas.json").read_text(encoding="utf-8"))
    return {p["id"]: p["filtros"] for p in preguntas}
