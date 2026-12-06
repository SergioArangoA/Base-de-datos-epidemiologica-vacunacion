-- ============================================================
-- PROYECTO: BASE DE DATOS EPIDEMIOLOGICA Y DE VACUNACION
-- Sistema hibrido relacional-vectorial (RAG)
-- PostgreSQL 18 + pgvector 0.8
-- Version 2 (corregida segun la revision de la Entrega 1)
--
-- Ejecutar sobre una base de datos VACIA.
--
-- Cambios principales frente a la version 1:
--  * infeccion pasa a ser la entidad asociativa de
--    persona N:M virus ("se contagia de") y registra la via.
--  * dosis_aplicada pasa a ser la entidad asociativa de
--    persona N:M vacuna ("se vacuna con"); el lote queda como
--    trazabilidad y se valida que pertenezca a la misma vacuna.
--  * vacuna N:M virus (vacunas combinadas, p. ej. triple viral).
--  * factores de riesgo, efectos secundarios y etiquetas de
--    imagen pasan a catalogos con tablas asociativas.
--  * documento se relaciona con virus y con vacuna.
--  * capa de evaluacion: pregunta con ground_truth, consulta
--    como ejecucion (estrategia, k, LLM), resultado con score y
--    posicion ligado al chunk, evaluacion con metricas RAGAS.
--  * se elimina el discriminador redundante tipo_contenido.
-- ============================================================

CREATE EXTENSION IF NOT EXISTS vector;

BEGIN;

-- ============================================================
-- 1. CATALOGOS DEL DOMINIO
-- ============================================================

CREATE TABLE region (
    id_region      SERIAL PRIMARY KEY,
    nombre_region  VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE virus (
    id_virus        SERIAL PRIMARY KEY,
    nombre_virus    VARCHAR(150) NOT NULL UNIQUE,
    familia         VARCHAR(100)
);

CREATE TABLE via_infeccion (
    id_via       SERIAL PRIMARY KEY,
    descripcion  VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE sintoma (
    id_sintoma   SERIAL PRIMARY KEY,
    descripcion  VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE factor_riesgo (
    id_factor    SERIAL PRIMARY KEY,
    descripcion  VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE efecto_secundario (
    id_efecto    SERIAL PRIMARY KEY,
    descripcion  VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE proveedor (
    id_proveedor      SERIAL PRIMARY KEY,
    nombre_proveedor  VARCHAR(200) NOT NULL UNIQUE,
    pais              VARCHAR(100)
);

-- ============================================================
-- 2. RELACIONES DE CATALOGO (virus - via - sintoma)
-- ============================================================

-- virus N:M via_infeccion ("se transmite por")
CREATE TABLE transmision (
    id_virus  INT NOT NULL REFERENCES virus(id_virus) ON DELETE CASCADE,
    id_via    INT NOT NULL REFERENCES via_infeccion(id_via) ON DELETE CASCADE,
    PRIMARY KEY (id_virus, id_via)
);

-- virus N:M sintoma ("produce")
CREATE TABLE sintoma_virus (
    id_virus    INT NOT NULL REFERENCES virus(id_virus) ON DELETE CASCADE,
    id_sintoma  INT NOT NULL REFERENCES sintoma(id_sintoma) ON DELETE CASCADE,
    PRIMARY KEY (id_virus, id_sintoma)
);

-- ============================================================
-- 3. PERSONAS, CENTROS
-- ============================================================

CREATE TABLE persona (
    id_persona        SERIAL PRIMARY KEY,
    nombre            VARCHAR(100) NOT NULL,
    apellido          VARCHAR(100) NOT NULL,
    fecha_nacimiento  DATE NOT NULL,
    sexo              CHAR(1) CHECK (sexo IN ('F', 'M', 'O')),
    email             VARCHAR(255) UNIQUE,
    id_region         INT NOT NULL REFERENCES region(id_region)   -- region de residencia
);

-- CURRENT_DATE no es inmutable y no puede ir en un CHECK.
CREATE FUNCTION validar_fecha_nacimiento() RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.fecha_nacimiento > CURRENT_DATE THEN
        RAISE EXCEPTION 'La fecha de nacimiento no puede ser futura';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_fecha_nacimiento
BEFORE INSERT OR UPDATE OF fecha_nacimiento ON persona
FOR EACH ROW EXECUTE FUNCTION validar_fecha_nacimiento();

-- persona N:M factor_riesgo ("presenta")
CREATE TABLE persona_factor_riesgo (
    id_persona  INT NOT NULL REFERENCES persona(id_persona) ON DELETE CASCADE,
    id_factor   INT NOT NULL REFERENCES factor_riesgo(id_factor),
    PRIMARY KEY (id_persona, id_factor)
);

CREATE TABLE centro (
    id_centro      SERIAL PRIMARY KEY,
    id_region      INT NOT NULL REFERENCES region(id_region),
    nombre_centro  VARCHAR(200) NOT NULL,
    tipo_centro    VARCHAR(30) NOT NULL
        CHECK (tipo_centro IN ('hospital', 'clinica', 'puesto_salud', 'punto_vacunacion')),
    CONSTRAINT uq_centro_region_nombre UNIQUE (id_region, nombre_centro)
);

-- ============================================================
-- 4. CONTAGIO: persona N:M virus  -> entidad asociativa INFECCION
-- ============================================================

CREATE TABLE infeccion (
    id_infeccion  SERIAL PRIMARY KEY,
    id_persona    INT  NOT NULL REFERENCES persona(id_persona),
    id_virus      INT  NOT NULL,
    id_via        INT,                       -- NULL = via desconocida
    id_region     INT  NOT NULL REFERENCES region(id_region),  -- donde ocurrio el contagio
    fecha_inicio  DATE NOT NULL,
    fecha_fin     DATE,
    CONSTRAINT fk_infeccion_virus
        FOREIGN KEY (id_virus) REFERENCES virus(id_virus),
    -- la via registrada debe ser una via de transmision conocida de ESE virus
    CONSTRAINT fk_infeccion_transmision
        FOREIGN KEY (id_virus, id_via) REFERENCES transmision(id_virus, id_via),
    CONSTRAINT chk_infeccion_fechas
        CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio),
    -- una persona no inicia dos veces la misma infeccion el mismo dia
    CONSTRAINT uq_infeccion_evento UNIQUE (id_persona, id_virus, fecha_inicio)
);

-- infeccion N:M sintoma ("manifiesta")
CREATE TABLE sintoma_infeccion (
    id_infeccion  INT NOT NULL REFERENCES infeccion(id_infeccion) ON DELETE CASCADE,
    id_sintoma    INT NOT NULL REFERENCES sintoma(id_sintoma),
    PRIMARY KEY (id_infeccion, id_sintoma)
);

-- ============================================================
-- 5. VACUNACION: persona N:M vacuna -> entidad asociativa DOSIS_APLICADA
-- ============================================================

CREATE TABLE vacuna (
    id_vacuna  SERIAL PRIMARY KEY,
    nombre     VARCHAR(150) NOT NULL UNIQUE,
    tipo       VARCHAR(50),                   -- ARNm, virus atenuado, etc.
    dosis_esquema INT NOT NULL DEFAULT 1 CHECK (dosis_esquema > 0)
);

-- vacuna N:M virus ("previene"): admite vacunas combinadas
CREATE TABLE vacuna_virus (
    id_vacuna  INT NOT NULL REFERENCES vacuna(id_vacuna) ON DELETE CASCADE,
    id_virus   INT NOT NULL REFERENCES virus(id_virus),
    PRIMARY KEY (id_vacuna, id_virus)
);

CREATE TABLE lote (
    id_lote            SERIAL PRIMARY KEY,
    codigo_lote        VARCHAR(50) NOT NULL UNIQUE,
    id_vacuna          INT  NOT NULL REFERENCES vacuna(id_vacuna),
    id_proveedor       INT  NOT NULL REFERENCES proveedor(id_proveedor),
    fecha_fabricacion  DATE NOT NULL,
    fecha_vencimiento  DATE NOT NULL,
    CONSTRAINT chk_lote_fechas CHECK (fecha_vencimiento > fecha_fabricacion),
    -- clave candidata usada por dosis_aplicada para validar lote-vacuna
    CONSTRAINT uq_lote_vacuna UNIQUE (id_lote, id_vacuna)
);

CREATE TABLE dosis_aplicada (
    id_dosis          SERIAL PRIMARY KEY,
    id_persona        INT  NOT NULL REFERENCES persona(id_persona),
    id_vacuna         INT  NOT NULL REFERENCES vacuna(id_vacuna),
    id_lote           INT  NOT NULL,
    id_centro         INT  NOT NULL REFERENCES centro(id_centro),
    numero_dosis      INT  NOT NULL CHECK (numero_dosis > 0),
    fecha_aplicacion  DATE NOT NULL,
    -- el lote aplicado debe pertenecer a la MISMA vacuna
    CONSTRAINT fk_dosis_lote_vacuna
        FOREIGN KEY (id_lote, id_vacuna) REFERENCES lote(id_lote, id_vacuna),
    -- no se registra dos veces la misma dosis de una vacuna a una persona
    CONSTRAINT uq_dosis_persona_vacuna_numero
        UNIQUE (id_persona, id_vacuna, numero_dosis)
);

-- La fecha de aplicacion debe estar dentro de la vigencia del lote.
CREATE FUNCTION validar_fecha_dosis() RETURNS TRIGGER
LANGUAGE plpgsql AS $$
DECLARE
    v_fab DATE;
    v_ven DATE;
BEGIN
    SELECT fecha_fabricacion, fecha_vencimiento INTO v_fab, v_ven
    FROM lote WHERE id_lote = NEW.id_lote;
    IF NEW.fecha_aplicacion < v_fab OR NEW.fecha_aplicacion > v_ven THEN
        RAISE EXCEPTION 'La dosis se aplico fuera de la vigencia del lote %', NEW.id_lote;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_fecha_dosis
BEFORE INSERT OR UPDATE OF fecha_aplicacion, id_lote ON dosis_aplicada
FOR EACH ROW EXECUTE FUNCTION validar_fecha_dosis();

-- dosis_aplicada N:M efecto_secundario ("produce")
CREATE TABLE dosis_efecto (
    id_dosis   INT NOT NULL REFERENCES dosis_aplicada(id_dosis) ON DELETE CASCADE,
    id_efecto  INT NOT NULL REFERENCES efecto_secundario(id_efecto),
    severidad  VARCHAR(10) NOT NULL CHECK (severidad IN ('leve', 'moderado', 'grave')),
    PRIMARY KEY (id_dosis, id_efecto)
);

-- ============================================================
-- 6. CORPUS DEL RAG (documentos e imagenes)
-- ============================================================

CREATE TABLE documento (
    id_documento       SERIAL PRIMARY KEY,
    id_centro          INT REFERENCES centro(id_centro),  -- NULL = fuente externa (INS, OMS)
    titulo             VARCHAR(300) NOT NULL,
    tipo_documento     VARCHAR(30) NOT NULL
        CHECK (tipo_documento IN ('boletin', 'informe_brote', 'guia_vacunacion', 'reporte_campana')),
    idioma             CHAR(2) NOT NULL DEFAULT 'es' CHECK (idioma IN ('es', 'en')),
    fecha_publicacion  DATE NOT NULL,
    fuente             VARCHAR(200) NOT NULL,
    contenido_texto    TEXT NOT NULL
);

-- documento N:M virus ("trata sobre")
CREATE TABLE documento_virus (
    id_documento  INT NOT NULL REFERENCES documento(id_documento) ON DELETE CASCADE,
    id_virus      INT NOT NULL REFERENCES virus(id_virus),
    PRIMARY KEY (id_documento, id_virus)
);

-- documento N:M vacuna ("trata sobre")
CREATE TABLE documento_vacuna (
    id_documento  INT NOT NULL REFERENCES documento(id_documento) ON DELETE CASCADE,
    id_vacuna     INT NOT NULL REFERENCES vacuna(id_vacuna),
    PRIMARY KEY (id_documento, id_vacuna)
);

CREATE TABLE imagen (
    id_imagen     SERIAL PRIMARY KEY,
    id_documento  INT  NOT NULL REFERENCES documento(id_documento) ON DELETE CASCADE,
    ruta_archivo  TEXT NOT NULL UNIQUE,
    descripcion   TEXT NOT NULL
);

CREATE TABLE etiqueta (
    id_etiqueta  SERIAL PRIMARY KEY,
    nombre       VARCHAR(80) NOT NULL UNIQUE
);

-- imagen N:M etiqueta ("se etiqueta con")
CREATE TABLE imagen_etiqueta (
    id_imagen    INT NOT NULL REFERENCES imagen(id_imagen) ON DELETE CASCADE,
    id_etiqueta  INT NOT NULL REFERENCES etiqueta(id_etiqueta),
    PRIMARY KEY (id_imagen, id_etiqueta)
);

-- ============================================================
-- 7. EXPERIMENTO: estrategias, usuarios, preguntas, consultas
-- ============================================================

-- Catalogo de estrategias con sus parametros (plan de experimento).
CREATE TABLE estrategia_chunking (
    id_estrategia    SERIAL PRIMARY KEY,
    nombre           VARCHAR(20) NOT NULL UNIQUE
        CHECK (nombre IN ('fixed-size', 'sentence-aware', 'semantic')),
    chunk_size       INT,            -- tokens (fixed-size)
    overlap_tokens   INT,            -- tokens (fixed-size)
    max_oraciones    INT,            -- sentence-aware
    overlap_oraciones INT,           -- sentence-aware
    umbral_coseno    NUMERIC(3,2),   -- semantic
    CONSTRAINT chk_parametros_estrategia CHECK (
        (nombre = 'fixed-size'     AND chunk_size > 0 AND overlap_tokens >= 0
                                   AND overlap_tokens < chunk_size)
     OR (nombre = 'sentence-aware' AND max_oraciones > 0 AND overlap_oraciones >= 0
                                   AND overlap_oraciones < max_oraciones)
     OR (nombre = 'semantic'       AND umbral_coseno BETWEEN 0 AND 1)
    )
);

CREATE TABLE usuario (
    id_usuario  SERIAL PRIMARY KEY,
    nombre      VARCHAR(150) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    rol         VARCHAR(30)  NOT NULL
        CHECK (rol IN ('analista_epidemiologico', 'coordinador_pai', 'investigador', 'administrador'))
);

-- Texto de la pregunta (una sola vez). ground_truth solo para
-- las preguntas del conjunto de evaluacion.
CREATE TABLE pregunta (
    id_pregunta     SERIAL PRIMARY KEY,
    texto_pregunta  TEXT NOT NULL UNIQUE,
    ground_truth    TEXT,
    tipo_consulta   VARCHAR(10) NOT NULL
        CHECK (tipo_consulta IN ('texto', 'imagen', 'hibrida'))
);

-- Cada consulta es UNA ejecucion del pipeline RAG.
CREATE TABLE consulta (
    id_consulta         SERIAL PRIMARY KEY,
    id_pregunta         INT NOT NULL REFERENCES pregunta(id_pregunta),
    id_usuario          INT NOT NULL REFERENCES usuario(id_usuario),
    id_estrategia       INT NOT NULL REFERENCES estrategia_chunking(id_estrategia),
    top_k               INT NOT NULL DEFAULT 5 CHECK (top_k BETWEEN 1 AND 50),
    modelo_llm          VARCHAR(100) NOT NULL,
    respuesta_generada  TEXT,
    fecha_consulta      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 8. TABLAS VECTORIALES
-- ============================================================

-- Chunks de documentos (multilingue, 384 dimensiones).
CREATE TABLE embeddings_texto (
    id_chunk          SERIAL PRIMARY KEY,
    id_documento      INT  NOT NULL REFERENCES documento(id_documento) ON DELETE CASCADE,
    id_estrategia     INT  NOT NULL REFERENCES estrategia_chunking(id_estrategia),
    numero_chunk      INT  NOT NULL CHECK (numero_chunk > 0),
    contenido_chunk   TEXT NOT NULL,
    num_tokens        INT  NOT NULL CHECK (num_tokens > 0),
    vector_embedding  VECTOR(384) NOT NULL,
    modelo            VARCHAR(100) NOT NULL CHECK (length(trim(modelo)) > 0),
    CONSTRAINT uq_chunk UNIQUE (id_documento, id_estrategia, numero_chunk)
);

-- Descripciones de imagenes en el espacio de texto (384).
CREATE TABLE embeddings_descripcion_imagen (
    id_embedding      SERIAL PRIMARY KEY,
    id_imagen         INT NOT NULL UNIQUE REFERENCES imagen(id_imagen) ON DELETE CASCADE,
    vector_embedding  VECTOR(384) NOT NULL,
    modelo            VARCHAR(100) NOT NULL CHECK (length(trim(modelo)) > 0)
);

-- Pixeles de la imagen en el espacio CLIP (512).
CREATE TABLE embeddings_imagen (
    id_embedding      SERIAL PRIMARY KEY,
    id_imagen         INT NOT NULL UNIQUE REFERENCES imagen(id_imagen) ON DELETE CASCADE,
    vector_embedding  VECTOR(512) NOT NULL,
    modelo            VARCHAR(100) NOT NULL CHECK (length(trim(modelo)) > 0)
);

-- Pregunta en el espacio de texto (384). Se calcula una vez por
-- pregunta: no depende de la estrategia ni de la ejecucion.
CREATE TABLE query_embeddings (
    id_qemb           SERIAL PRIMARY KEY,
    id_pregunta       INT NOT NULL UNIQUE REFERENCES pregunta(id_pregunta) ON DELETE CASCADE,
    vector_embedding  VECTOR(384) NOT NULL,
    modelo            VARCHAR(100) NOT NULL CHECK (length(trim(modelo)) > 0)
);

-- Pregunta en el espacio CLIP (512) para busqueda texto->imagen.
CREATE TABLE query_embeddings_clip (
    id_qemb           SERIAL PRIMARY KEY,
    id_pregunta       INT NOT NULL UNIQUE REFERENCES pregunta(id_pregunta) ON DELETE CASCADE,
    vector_embedding  VECTOR(512) NOT NULL,
    modelo            VARCHAR(100) NOT NULL CHECK (length(trim(modelo)) > 0)
);

-- ============================================================
-- 9. RESULTADOS Y EVALUACION
-- ============================================================

-- Cada fila es UN recurso recuperado: un chunk XOR una imagen.
CREATE TABLE resultado (
    id_resultado     SERIAL PRIMARY KEY,
    id_consulta      INT NOT NULL REFERENCES consulta(id_consulta) ON DELETE CASCADE,
    id_chunk         INT REFERENCES embeddings_texto(id_chunk),
    id_imagen        INT REFERENCES imagen(id_imagen),
    posicion         INT NOT NULL CHECK (posicion > 0),          -- ranking 1..k
    score_similitud  REAL NOT NULL CHECK (score_similitud BETWEEN -1 AND 1), -- 1 - distancia coseno
    CONSTRAINT chk_resultado_xor CHECK (num_nonnulls(id_chunk, id_imagen) = 1)
);

-- Ranking independiente para texto y para imagen dentro de la consulta.
CREATE UNIQUE INDEX uq_resultado_pos_chunk
    ON resultado (id_consulta, posicion) WHERE id_chunk IS NOT NULL;
CREATE UNIQUE INDEX uq_resultado_pos_imagen
    ON resultado (id_consulta, posicion) WHERE id_imagen IS NOT NULL;
CREATE UNIQUE INDEX uq_resultado_chunk
    ON resultado (id_consulta, id_chunk) WHERE id_chunk IS NOT NULL;
CREATE UNIQUE INDEX uq_resultado_imagen
    ON resultado (id_consulta, id_imagen) WHERE id_imagen IS NOT NULL;

-- El chunk recuperado debe pertenecer a la estrategia de la consulta.
CREATE FUNCTION validar_estrategia_resultado() RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.id_chunk IS NOT NULL AND
       (SELECT id_estrategia FROM embeddings_texto WHERE id_chunk = NEW.id_chunk)
       <> (SELECT id_estrategia FROM consulta WHERE id_consulta = NEW.id_consulta) THEN
        RAISE EXCEPTION 'El chunk % no pertenece a la estrategia de la consulta %',
            NEW.id_chunk, NEW.id_consulta;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_estrategia_resultado
BEFORE INSERT OR UPDATE OF id_chunk, id_consulta ON resultado
FOR EACH ROW EXECUTE FUNCTION validar_estrategia_resultado();

-- Metricas RAGAS por consulta (a lo sumo una evaluacion por consulta).
CREATE TABLE evaluacion (
    id_evaluacion       SERIAL PRIMARY KEY,
    id_consulta         INT  NOT NULL UNIQUE REFERENCES consulta(id_consulta) ON DELETE CASCADE,
    faithfulness        REAL NOT NULL CHECK (faithfulness     BETWEEN 0 AND 1),
    answer_relevancy    REAL NOT NULL CHECK (answer_relevancy BETWEEN 0 AND 1),
    context_recall      REAL CHECK (context_recall     BETWEEN 0 AND 1),  -- requiere ground_truth
    context_precision   REAL CHECK (context_precision  BETWEEN 0 AND 1),  -- opcional (nota extra)
    answer_correctness  REAL CHECK (answer_correctness BETWEEN 0 AND 1),  -- opcional (nota extra)
    modelo_eval         VARCHAR(100) NOT NULL,
    fecha_evaluacion    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- context_recall y answer_correctness solo tienen sentido si hay ground_truth.
CREATE FUNCTION validar_metricas_ground_truth() RETURNS TRIGGER
LANGUAGE plpgsql AS $$
BEGIN
    IF (NEW.context_recall IS NOT NULL OR NEW.answer_correctness IS NOT NULL) AND
       (SELECT p.ground_truth FROM consulta c JOIN pregunta p USING (id_pregunta)
        WHERE c.id_consulta = NEW.id_consulta) IS NULL THEN
        RAISE EXCEPTION 'La pregunta de la consulta % no tiene ground_truth', NEW.id_consulta;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_metricas_ground_truth
BEFORE INSERT OR UPDATE ON evaluacion
FOR EACH ROW EXECUTE FUNCTION validar_metricas_ground_truth();

-- ============================================================
-- 10. INDICES
-- ============================================================

-- Vectoriales (HNSW, distancia coseno) sobre las tablas en las que se BUSCA.
CREATE INDEX idx_emb_texto_hnsw
    ON embeddings_texto USING hnsw (vector_embedding vector_cosine_ops);
CREATE INDEX idx_emb_desc_imagen_hnsw
    ON embeddings_descripcion_imagen USING hnsw (vector_embedding vector_cosine_ops);
CREATE INDEX idx_emb_imagen_hnsw
    ON embeddings_imagen USING hnsw (vector_embedding vector_cosine_ops);

-- B-tree para los filtros de las consultas hibridas.
CREATE INDEX idx_emb_texto_estrategia ON embeddings_texto (id_estrategia);
CREATE INDEX idx_documento_idioma_fecha ON documento (idioma, fecha_publicacion);
CREATE INDEX idx_infeccion_virus_region ON infeccion (id_virus, id_region, fecha_inicio);
CREATE INDEX idx_dosis_vacuna_centro ON dosis_aplicada (id_vacuna, id_centro, fecha_aplicacion);
CREATE INDEX idx_documento_virus_virus ON documento_virus (id_virus);
CREATE INDEX idx_consulta_estrategia ON consulta (id_estrategia);

-- ============================================================
-- 11. PARAMETROS DEL EXPERIMENTO DE CHUNKING
-- ============================================================

INSERT INTO estrategia_chunking (nombre, chunk_size, overlap_tokens) VALUES ('fixed-size', 256, 32);
INSERT INTO estrategia_chunking (nombre, max_oraciones, overlap_oraciones) VALUES ('sentence-aware', 5, 1);
INSERT INTO estrategia_chunking (nombre, umbral_coseno) VALUES ('semantic', 0.80);

COMMIT;

-- ============================================================
-- FIN DEL ESQUEMA
-- ============================================================
