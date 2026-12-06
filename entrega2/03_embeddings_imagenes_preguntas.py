"""Paso 3. Vectores de imagenes (CLIP, 512), de sus descripciones (e5, 384) y de las preguntas (e5 384 y CLIP 512).
Uso: python 03_embeddings_imagenes_preguntas.py
"""
import config
import modelos


def main():
    conn = config.conectar()
    cur = conn.cursor()

    cur.execute("SELECT id_imagen, ruta_archivo, descripcion FROM imagen ORDER BY id_imagen")
    imagenes = cur.fetchall()
    cur.execute("DELETE FROM embeddings_imagen"); cur.execute("DELETE FROM embeddings_descripcion_imagen")
    v_img = modelos.embed_imagenes([config.BASE / r for _, r, _ in imagenes])
    v_desc = modelos.embed_pasajes([d for _, _, d in imagenes])
    for (iid, _, _), vi, vd in zip(imagenes, v_img, v_desc):
        cur.execute("INSERT INTO embeddings_imagen (id_imagen, vector_embedding, modelo) VALUES (%s, %s, %s)", (iid, vi, config.MODELO_CLIP_IMAGEN))
        cur.execute("INSERT INTO embeddings_descripcion_imagen (id_imagen, vector_embedding, modelo) VALUES (%s, %s, %s)", (iid, vd, config.MODELO_TEXTO))
    print(f"{len(imagenes)} imagenes vectorizadas (CLIP y descripcion).")

    cur.execute("SELECT id_pregunta, texto_pregunta FROM pregunta ORDER BY id_pregunta")
    preguntas = cur.fetchall()
    cur.execute("DELETE FROM query_embeddings"); cur.execute("DELETE FROM query_embeddings_clip")
    v_q = modelos.embed_consultas([t for _, t in preguntas])
    v_qc = modelos.embed_texto_clip([t for _, t in preguntas])
    for (pid, _), vq, vc in zip(preguntas, v_q, v_qc):
        cur.execute("INSERT INTO query_embeddings (id_pregunta, vector_embedding, modelo) VALUES (%s, %s, %s)", (pid, vq, config.MODELO_TEXTO))
        cur.execute("INSERT INTO query_embeddings_clip (id_pregunta, vector_embedding, modelo) VALUES (%s, %s, %s)", (pid, vc, config.MODELO_CLIP_TEXTO))
    print(f"{len(preguntas)} preguntas vectorizadas (e5 y CLIP).")

    conn.commit()
    conn.close()
    print("Listo. Siguiente paso: python 04_consultas_prueba.py")


if __name__ == "__main__":
    main()
