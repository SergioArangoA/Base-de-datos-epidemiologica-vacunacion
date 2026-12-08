# Entrega 2: procesamiento, RAG y evaluación

Pipeline completo del sistema híbrido relacional-vectorial: carga de datos, chunking con tres estrategias, embeddings de texto e imagen, consultas de prueba, RAG con un LLM gratuito (Groq) y evaluación con RAGAS.


## Contenido

| Ruta | Qué es |
| --- | --- |
| `datos/datos_dominio.sql` | Catálogos, 1 000 personas, 1 536 infecciones, 2 174 dosis aplicadas y sus efectos |
| `corpus/documentos.json` | 60 documentos: 21 boletines, 19 informes de brote, 10 guías y 10 reportes de campaña (50 en español y 10 en inglés) |
| `corpus/imagenes/` + `imagenes.json` | 100 imágenes (curvas epidémicas, mapas, gráficas de cobertura y de eventos adversos, infografías) con descripción y etiquetas |
| `preguntas/preguntas.json` | 20 preguntas con ground_truth y filtros para las consultas híbridas (8 de texto, 3 de imagen, 9 híbridas) |
| `chunking.py` | Las 3 estrategias: fixed-size (256/32 tokens), sentence-aware (5 oraciones, solapamiento de 1) y semantic (umbral coseno 0.80) |
| `recuperacion.py` | Búsquedas vectoriales e híbridas con pgvector |
| `01` … `07` | Los pasos del pipeline, en orden |
| `experimento_rag.ipynb` | Notebook que recorre todo el sistema con resultados visibles (lee lo que generaron los scripts) |
| `Dockerfile` | Imagen de Python 3.12 con las librerías (servicio `app`) |
| `generacion/` | Código que generó el dataset (no hace falta correrlo) |
| `resultados/` | Salidas de los pasos 4 y 7 (tablas y gráficas para el informe) |

## Modelos

| Uso | Modelo | Dimensión |
| --- | --- | --- |
| Chunks, descripciones de imagen y preguntas | `intfloat/multilingual-e5-small` (multilingüe, hasta 512 tokens) | 384 |
| Imágenes | `clip-ViT-B-32` (codificador de imagen) | 512 |
| Preguntas para buscar imágenes | `sentence-transformers/clip-ViT-B-32-multilingual-v1` | 512 |
| Respuestas a preguntas de texto e híbridas | Groq: `openai/gpt-oss-20b` (configurable con `MODELO_LLM`) | — |
| Respuestas a preguntas de imagen (recibe las imágenes) | Groq: `qwen/qwen3.8-27b`, con visión (configurable con `MODELO_VISION`) | — |
| Evaluación (juez de RAGAS) | Groq: `openai/gpt-oss-120b` (configurable con `MODELO_EVAL`) | — |

## Cómo correrlo

Los scripts corren **dentro de Docker**, en el servicio `app` del `docker-compose.yml` de la raíz (Python 3.12 con todas las librerías). Así no hace falta instalar Python en Windows y se evitan los bloqueos del Control de aplicaciones de Windows y las incompatibilidades con Python 3.14.

Requisitos: Docker Desktop abierto ("Engine running") y, para los pasos 5 y 6, una API key gratuita de Groq.

Todos los comandos se corren desde la **raíz del repositorio** (donde está `docker-compose.yml`).

1. **Base de datos:** `docker compose up -d`. Carga `schema.sql` automáticamente si la base está vacía.
2. **Contenedor de Python** (solo la primera vez, unos 20 minutos): `docker compose build app`
3. **Configuración:** dentro de `entrega2/`, copia `.env.example` como `.env` y pega tu `GROQ_API_KEY`. La conexión a la base la define el `docker-compose.yml`.
4. **Pipeline**, en orden, cada comando con el prefijo `docker compose run --rm app`:

| Paso | Comando | Qué hace | Tiempo aprox. |
| --- | --- | --- | --- |
| 1 | `docker compose run --rm app python 01_cargar_datos.py` | Datos del dominio, documentos, imágenes y preguntas | < 1 min |
| 2 | `docker compose run --rm app python 02_chunking_embeddings.py` | Chunking con las 3 estrategias y vectores e5 (la primera vez descarga el modelo) | 3-8 min |
| 3 | `docker compose run --rm app python 03_embeddings_imagenes_preguntas.py` | Vectores CLIP de imágenes, descripciones y preguntas | 2-5 min |
| 4 | `docker compose run --rm app python 04_consultas_prueba.py` | Consultas SQL, vectoriales e híbridas → `resultados/consultas_prueba.md` | < 1 min |
| 5 | `docker compose run --rm app python 05_rag.py` | 20 preguntas × 3 estrategias con Groq → tablas consulta y resultado. En las de imagen se envían las imágenes recuperadas a un modelo con visión | 5-10 min |
| 6 | `docker compose run --rm app python 06_evaluar_ragas.py` | Métricas RAGAS (faithfulness, answer_relevancy, context_recall; `--extra` agrega dos más) → tabla evaluacion | 30-90 min |
| 7 | `docker compose run --rm app python 07_analisis.py` | Tablas y gráfica del experimento en `resultados/` | < 1 min |

Los modelos de Hugging Face quedan guardados en el volumen `modelos` de Docker, así que solo se descargan una vez. Los archivos de `resultados/` aparecen directamente en la carpeta `entrega2/resultados/` del computador.

**Estado de la carga de datos** (pasos 1 a 3 ya ejecutados): fixed-size 105 chunks (195 tokens en promedio), sentence-aware 194 (115), semantic 79 (241); 100 imágenes y 20 preguntas vectorizadas.

Los pasos 5 y 6 son **reanudables**: si se cortan por el límite de la API de Groq, se vuelven a correr y siguen donde iban. Si Groq responde con error 429, sube `PAUSA_LLM` en el `.env`; si se agota el límite diario, continúa al día siguiente o con la key de otro integrante. Si quieren empezar de cero: `docker compose run --rm app python 01_cargar_datos.py --reiniciar`.

**Métricas extra.** `context_precision` y `answer_correctness` se calculan aparte con `docker compose run --rm app python 06_evaluar_ragas.py --solo-extra`, que completa solo esas dos columnas de `evaluacion` en las filas que ya tienen las principales. Consumen mucho cupo (context_precision hace una llamada por cada fragmento recuperado), así que puede tomar más de un día con el plan gratuito: si se agota, se vuelve a correr y sigue con las que falten. Luego se corre `07_analisis.py` y el notebook (sección 8.2).

**Versión 1 vs versión 2 de las preguntas de imagen.** En la primera corrida, las preguntas de imagen las respondía el modelo de solo texto con la descripción de las imágenes, y contestaba que no tenía la gráfica. `05_rag.py --rehacer-imagen` respalda esas respuestas y métricas en `resultados/imagen_v1_solo_texto.csv`, las borra y las vuelve a generar con el modelo con visión; luego `06` las evalúa y `07` genera `resultados/comparacion_imagen_v1_v2.md`.

## Restaurar la base desde el respaldo (sin gastar tokens de Groq)

`datos/epidemiologia.dump` es una copia completa de la base después del experimento: datos del dominio, chunks y vectores, imágenes con sus vectores CLIP, las 60 respuestas del RAG con sus rankings y las 60 evaluaciones de RAGAS. Al restaurarla no hace falta correr los pasos 1 a 7 (desde la raíz del repositorio):

```
docker compose up -d
docker compose build app
docker compose cp entrega2/datos/epidemiologia.dump db:/tmp/epidemiologia.dump
docker compose exec db pg_restore -U admin -d epidemiologia --clean --if-exists /tmp/epidemiologia.dump
docker compose exec db psql -U admin -d epidemiologia -c "SELECT count(*) FROM evaluacion;"
```

El último comando debe dar 60. Los avisos «does not exist, skipping» del `pg_restore` son normales. Después se abre el notebook como se explica abajo; no llama a Groq salvo que se active `generar=True` o `GENERAR_CON_LLM = True`.

## Notebook (Jupyter)

`experimento_rag.ipynb` presenta el experimento completo celda por celda: tablas cargadas, chunking, búsquedas de texto, imagen e híbridas, comparación HNSW / exacta / IVFFlat, una pregunta del RAG paso a paso y el análisis de las métricas de RAGAS. Lee los resultados guardados en la base, así que no gasta cupo de Groq.

1. Solo la primera vez, o después de cambiar el `Dockerfile`: `docker compose build app`
2. Abrir Jupyter (desde la raíz del repositorio):

```
docker compose run --rm -p 127.0.0.1:8888:8888 app jupyter lab --ip=0.0.0.0 --port=8888 --allow-root --no-browser --ServerApp.token=
```

3. En el navegador: http://localhost:8888, abrir `experimento_rag.ipynb` y ejecutar todo (**Run → Run All Cells**). Para cerrar Jupyter: Ctrl+C en la terminal.

## Decisiones de implementación

- El título del documento se antepone a cada chunk al calcular su vector, para darle contexto (en `contenido_chunk` se guarda el fragmento sin el título).
- Las oraciones se separan con expresiones regulares, y los títulos cortos de sección se unen a la oración siguiente.
- Semantic chunking corta cuando la similitud entre oraciones consecutivas baja de 0.80, siempre que el chunk ya tenga al menos 40 tokens, con un tope de 450 tokens.
- Las preguntas híbridas aplican filtros estructurados (virus, vacuna, idioma, tipo y fecha del documento) antes del ordenamiento por similitud. Los filtros de cada pregunta están en `preguntas.json`.
- Las imágenes se recuperan combinando CLIP (contenido visual) y la descripción (e5) con Reciprocal Rank Fusion.
- `answer_relevancy` usa 1 pregunta generada por respuesta (`strictness = 1`) para no pasarse del plan gratuito.
