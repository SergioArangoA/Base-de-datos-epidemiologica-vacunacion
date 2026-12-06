"""Paso 1. Carga los datos del dominio, el corpus (documentos e imagenes) y las preguntas.

Requiere que la base ya tenga el esquema (schema.sql) cargado.
Uso: python 01_cargar_datos.py [--reiniciar]
  --reiniciar  borra los datos cargados antes (conserva las tablas y las estrategias de chunking)
"""
import json
import sys

import config

TABLAS = ["evaluacion", "resultado", "consulta", "query_embeddings", "query_embeddings_clip", "pregunta",
          "embeddings_texto", "embeddings_imagen", "embeddings_descripcion_imagen", "imagen_etiqueta", "imagen",
          "documento_virus", "documento_vacuna", "documento", "usuario", "etiqueta", "dosis_efecto", "dosis_aplicada",
          "lote", "vacuna_virus", "vacuna", "sintoma_infeccion", "infeccion", "centro", "persona_factor_riesgo",
          "persona", "sintoma_virus", "transmision", "proveedor", "efecto_secundario", "factor_riesgo", "sintoma",
          "via_infeccion", "virus", "region"]


def main():
    conn = config.conectar()
    cur = conn.cursor()
    if "--reiniciar" in sys.argv:
        cur.execute("TRUNCATE " + ", ".join(TABLAS) + " RESTART IDENTITY CASCADE")
        conn.commit()
        print("Datos anteriores borrados.")

    cur.execute("SELECT count(*) FROM persona")
    if cur.fetchone()[0]:
        raise SystemExit("La base ya tiene datos. Usa --reiniciar para cargarlos de nuevo.")

    # 1) datos del dominio
    sql = (config.BASE / "datos" / "datos_dominio.sql").read_text(encoding="utf-8")
    sql = sql.replace("BEGIN;", "").replace("COMMIT;", "")
    cur.execute(sql)
    print("Datos del dominio cargados.")

    # 2) documentos
    def ids(tabla, col_id, col_nombre):
        cur.execute(f"SELECT {col_nombre}, {col_id} FROM {tabla}")
        return dict(cur.fetchall())
    centro_id = ids("centro", "id_centro", "nombre_centro")
    virus_id = ids("virus", "id_virus", "nombre_virus")
    vacuna_id = ids("vacuna", "id_vacuna", "nombre")
    etiqueta_id = ids("etiqueta", "id_etiqueta", "nombre")

    docs = json.loads((config.CORPUS / "documentos.json").read_text(encoding="utf-8"))
    doc_id = {}
    for d in docs:
        cur.execute("""INSERT INTO documento (id_centro, titulo, tipo_documento, idioma, fecha_publicacion, fuente, contenido_texto)
                       VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id_documento""",
                    (centro_id.get(d["centro"]), d["titulo"], d["tipo_documento"], d["idioma"], d["fecha_publicacion"],
                     d["fuente"], d["contenido_texto"]))
        doc_id[d["titulo"]] = did = cur.fetchone()[0]
        for v in d["virus"]:
            cur.execute("INSERT INTO documento_virus VALUES (%s, %s)", (did, virus_id[v]))
        for v in d["vacunas"]:
            cur.execute("INSERT INTO documento_vacuna VALUES (%s, %s)", (did, vacuna_id[v]))
    print(f"{len(docs)} documentos cargados.")

    # 3) imagenes
    imgs = json.loads((config.CORPUS / "imagenes.json").read_text(encoding="utf-8"))
    for im in imgs:
        cur.execute("INSERT INTO imagen (id_documento, ruta_archivo, descripcion) VALUES (%s, %s, %s) RETURNING id_imagen",
                    (doc_id[im["documento"]], f"corpus/imagenes/{im['archivo']}", im["descripcion"]))
        iid = cur.fetchone()[0]
        for e in im["etiquetas"]:
            cur.execute("INSERT INTO imagen_etiqueta VALUES (%s, %s)", (iid, etiqueta_id[e]))
    print(f"{len(imgs)} imagenes cargadas.")

    # 4) preguntas del conjunto de evaluacion
    preguntas = json.loads((config.BASE / "preguntas" / "preguntas.json").read_text(encoding="utf-8"))
    for p in preguntas:
        cur.execute("INSERT INTO pregunta (id_pregunta, texto_pregunta, ground_truth, tipo_consulta) VALUES (%s, %s, %s, %s)",
                    (p["id"], p["texto_pregunta"], p["ground_truth"], p["tipo_consulta"]))
    cur.execute("SELECT setval(pg_get_serial_sequence('pregunta', 'id_pregunta'), (SELECT MAX(id_pregunta) FROM pregunta))")
    print(f"{len(preguntas)} preguntas cargadas.")

    conn.commit()
    conn.close()
    print("Listo. Siguiente paso: python 02_chunking_embeddings.py")


if __name__ == "__main__":
    main()
