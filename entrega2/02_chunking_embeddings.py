"""Paso 2. Chunking de los documentos con las 3 estrategias y embeddings de texto (e5, 384 dimensiones).

El titulo del documento se antepone a cada chunk solo al calcular el vector, para darle contexto;
en contenido_chunk se guarda el texto del fragmento tal cual.
Uso: python 02_chunking_embeddings.py
"""
import config
import chunking
import modelos


def main():
    conn = config.conectar()
    cur = conn.cursor()
    cur.execute("SELECT id_estrategia, nombre, chunk_size, overlap_tokens, max_oraciones, overlap_oraciones, umbral_coseno FROM estrategia_chunking ORDER BY id_estrategia")
    cols = [c.name for c in cur.description]
    estrategias = [dict(zip(cols, r)) for r in cur.fetchall()]
    cur.execute("SELECT id_documento, titulo, contenido_texto FROM documento ORDER BY id_documento")
    documentos = cur.fetchall()

    for est in estrategias:
        cur.execute("DELETE FROM embeddings_texto WHERE id_estrategia = %s", (est["id_estrategia"],))
        filas = []
        for did, titulo, texto in documentos:
            for n, ch in enumerate(chunking.aplicar(est, texto), start=1):
                filas.append((did, n, ch, titulo))
        vectores = modelos.embed_pasajes([f"{t}. {ch}" for _, _, ch, t in filas])
        for (did, n, ch, _), v in zip(filas, vectores):
            cur.execute("""INSERT INTO embeddings_texto (id_documento, id_estrategia, numero_chunk, contenido_chunk, num_tokens, vector_embedding, modelo)
                           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                        (did, est["id_estrategia"], n, ch, max(1, modelos.contar_tokens(ch)), v, config.MODELO_TEXTO))
        conn.commit()
        tokens = [modelos.contar_tokens(ch) for _, _, ch, _ in filas]
        print(f"{est['nombre']:15s}: {len(filas)} chunks, {sum(tokens) / len(tokens):.0f} tokens en promedio (min {min(tokens)}, max {max(tokens)})")

    conn.close()
    print("Listo. Siguiente paso: python 03_embeddings_imagenes_preguntas.py")


if __name__ == "__main__":
    main()
