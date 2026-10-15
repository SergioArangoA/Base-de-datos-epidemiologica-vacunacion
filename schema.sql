-- ============================================================
-- PROYECTO: SISTEMA DE GESTION EPIDEMIOLOGICA Y VACUNACION
-- PostgreSQL + pgvector
--
-- Este script esta pensado para una BASE DE DATOS VACIA.
-- Ejecutarlo una sola vez en esa base.
--
-- Supuestos de implementacion:
-- 1. imagen.imagen almacena una ruta o URL, no bytes binarios.
-- 2. embeddings_texto guarda texto de documentos o descripciones
--    textuales de imagenes; no guarda embeddings de pixeles.
-- 3. resultado referencia exactamente un documento o una imagen.
-- 4. Se conservan 20 tablas conceptuales y 4 tablas vectoriales.
-- ============================================================

CREATE EXTENSION IF NOT EXISTS vector;

BEGIN;

-- ============================================================
-- 1. TABLAS DEL DOMINIO EPIDEMIOLOGICO
-- ============================================================

CREATE TABLE virus (
    id_virus SERIAL PRIMARY KEY,
    nombre_virus VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE persona (
    id_persona SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    fecha_nacimiento DATE NOT NULL,
    factores_riesgo TEXT,
    email VARCHAR(255) UNIQUE
);

-- PostgreSQL no permite CURRENT_DATE en un CHECK porque no es
-- una expresion inmutable. Se valida la fecha mediante un trigger.
CREATE FUNCTION validar_fecha_nacimiento()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.fecha_nacimiento > CURRENT_DATE THEN
        RAISE EXCEPTION 'La fecha de nacimiento no puede ser futura';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_validar_fecha_nacimiento
BEFORE INSERT OR UPDATE OF fecha_nacimiento ON persona
FOR EACH ROW
EXECUTE FUNCTION validar_fecha_nacimiento();

CREATE TABLE via_infeccion (
    id_via SERIAL PRIMARY KEY,
    descripcion TEXT NOT NULL UNIQUE
);

CREATE TABLE transmision (
    id_via INT NOT NULL,
    id_virus INT NOT NULL,
    CONSTRAINT pk_transmision PRIMARY KEY (id_via, id_virus),
    CONSTRAINT fk_transmision_via
        FOREIGN KEY (id_via) REFERENCES via_infeccion(id_via)
        ON DELETE CASCADE,
    CONSTRAINT fk_transmision_virus
        FOREIGN KEY (id_virus) REFERENCES virus(id_virus)
        ON DELETE CASCADE
);

CREATE TABLE region (
    id_region SERIAL PRIMARY KEY,
    nombre_region VARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE infeccion (
    id_infeccion SERIAL PRIMARY KEY,
    id_virus INT NOT NULL,
    id_persona INT NOT NULL,
    id_region INT NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE,
    CONSTRAINT fk_infeccion_virus
        FOREIGN KEY (id_virus) REFERENCES virus(id_virus),
    CONSTRAINT fk_infeccion_persona
        FOREIGN KEY (id_persona) REFERENCES persona(id_persona),
    CONSTRAINT fk_infeccion_region
        FOREIGN KEY (id_region) REFERENCES region(id_region),
    CONSTRAINT chk_infeccion_fechas
        CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio)
);

CREATE TABLE sintoma (
    id_sintoma SERIAL PRIMARY KEY,
    descripcion TEXT NOT NULL UNIQUE
);

CREATE TABLE sintoma_virus (
    id_virus INT NOT NULL,
    id_sintoma INT NOT NULL,
    CONSTRAINT pk_sintoma_virus PRIMARY KEY (id_virus, id_sintoma),
    CONSTRAINT fk_sintoma_virus_virus
        FOREIGN KEY (id_virus) REFERENCES virus(id_virus)
        ON DELETE CASCADE,
    CONSTRAINT fk_sintoma_virus_sintoma
        FOREIGN KEY (id_sintoma) REFERENCES sintoma(id_sintoma)
        ON DELETE CASCADE
);

CREATE TABLE sintoma_infeccion (
    id_infeccion INT NOT NULL,
    id_sintoma INT NOT NULL,
    CONSTRAINT pk_sintoma_infeccion
        PRIMARY KEY (id_infeccion, id_sintoma),
    CONSTRAINT fk_sintoma_infeccion_infeccion
        FOREIGN KEY (id_infeccion) REFERENCES infeccion(id_infeccion)
        ON DELETE CASCADE,
    CONSTRAINT fk_sintoma_infeccion_sintoma
        FOREIGN KEY (id_sintoma) REFERENCES sintoma(id_sintoma)
        ON DELETE CASCADE
);

CREATE TABLE vacuna (
    id_vacuna SERIAL PRIMARY KEY,
    id_virus INT NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    CONSTRAINT fk_vacuna_virus
        FOREIGN KEY (id_virus) REFERENCES virus(id_virus),
    CONSTRAINT uq_vacuna_virus_nombre UNIQUE (id_virus, nombre)
);

CREATE TABLE proveedor (
    id_proveedor SERIAL PRIMARY KEY,
    nombre_proveedor VARCHAR(200) NOT NULL UNIQUE
);

CREATE TABLE lote (
    id_lote SERIAL PRIMARY KEY,
    id_vacuna INT NOT NULL,
    id_proveedor INT NOT NULL,
    CONSTRAINT fk_lote_vacuna
        FOREIGN KEY (id_vacuna) REFERENCES vacuna(id_vacuna),
    CONSTRAINT fk_lote_proveedor
        FOREIGN KEY (id_proveedor) REFERENCES proveedor(id_proveedor)
);

CREATE TABLE centro (
    id_centro SERIAL PRIMARY KEY,
    id_region INT NOT NULL,
    nombre_centro VARCHAR(200) NOT NULL,
    CONSTRAINT fk_centro_region
        FOREIGN KEY (id_region) REFERENCES region(id_region),
    CONSTRAINT uq_centro_region_nombre UNIQUE (id_region, nombre_centro)
);

CREATE TABLE dosis (
    id_dosis SERIAL PRIMARY KEY,
    id_lote INT NOT NULL,
    id_centro INT NOT NULL,
    id_persona INT NOT NULL,
    numero_dosis INT NOT NULL,
    fecha DATE NOT NULL,
    efectos_secundarios TEXT,
    CONSTRAINT fk_dosis_lote
        FOREIGN KEY (id_lote) REFERENCES lote(id_lote),
    CONSTRAINT fk_dosis_centro
        FOREIGN KEY (id_centro) REFERENCES centro(id_centro),
    CONSTRAINT fk_dosis_persona
        FOREIGN KEY (id_persona) REFERENCES persona(id_persona),
    CONSTRAINT chk_dosis_numero CHECK (numero_dosis > 0)
);

-- ============================================================
-- 2. TABLAS DEL COMPONENTE RAG
-- ============================================================

CREATE TABLE usuario (
    id_usuario SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE
);

CREATE TABLE documento (
    id_documento SERIAL PRIMARY KEY,
    id_centro INT NOT NULL,
    titulo VARCHAR(300) NOT NULL,
    contenido_texto TEXT NOT NULL,
    CONSTRAINT fk_documento_centro
        FOREIGN KEY (id_centro) REFERENCES centro(id_centro)
);

CREATE TABLE imagen (
    id_imagen SERIAL PRIMARY KEY,
    id_documento INT NOT NULL,
    imagen TEXT NOT NULL,
    descripcion TEXT,
    CONSTRAINT fk_imagen_documento
        FOREIGN KEY (id_documento) REFERENCES documento(id_documento)
        ON DELETE CASCADE
);

CREATE TABLE consulta (
    id_consulta SERIAL PRIMARY KEY,
    id_usuario INT NOT NULL,
    texto_pregunta TEXT NOT NULL,
    CONSTRAINT fk_consulta_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
        ON DELETE CASCADE
);

-- Un resultado corresponde a exactamente un documento o una imagen.
CREATE TABLE resultado (
    id_resultado SERIAL PRIMARY KEY,
    id_consulta INT NOT NULL,
    id_documento INT,
    id_imagen INT,
    CONSTRAINT fk_resultado_consulta
        FOREIGN KEY (id_consulta) REFERENCES consulta(id_consulta)
        ON DELETE CASCADE,
    CONSTRAINT fk_resultado_documento
        FOREIGN KEY (id_documento) REFERENCES documento(id_documento)
        ON DELETE CASCADE,
    CONSTRAINT fk_resultado_imagen
        FOREIGN KEY (id_imagen) REFERENCES imagen(id_imagen)
        ON DELETE CASCADE,
    CONSTRAINT chk_resultado_una_fuente
        CHECK (num_nonnulls(id_documento, id_imagen) = 1)
);

CREATE TABLE evaluacion (
    id_evaluacion SERIAL PRIMARY KEY,
    id_consulta INT NOT NULL UNIQUE,
    evaluacion TEXT NOT NULL,
    CONSTRAINT fk_evaluacion_consulta
        FOREIGN KEY (id_consulta) REFERENCES consulta(id_consulta)
        ON DELETE CASCADE
);

-- ============================================================
-- 3. TABLAS VECTORIALES
-- ============================================================

-- Embeddings MiniLM para fragmentos textuales.
-- Para documentos: id_documento informado e id_imagen NULL.
-- Para descripciones de imagenes: id_imagen informado e
-- id_documento NULL. Se vectoriza la descripcion, no los pixeles.
CREATE TABLE embeddings_texto (
    id_embedding SERIAL PRIMARY KEY,
    id_documento INT,
    id_imagen INT,
    numero_chunk INT NOT NULL,
    tipo_contenido VARCHAR(30) NOT NULL,
    estrategia_chunking VARCHAR(20) NOT NULL,
    contenido_chunk TEXT NOT NULL,
    vector_embedding VECTOR(384) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    CONSTRAINT fk_embeddings_texto_documento
        FOREIGN KEY (id_documento) REFERENCES documento(id_documento)
        ON DELETE CASCADE,
    CONSTRAINT fk_embeddings_texto_imagen
        FOREIGN KEY (id_imagen) REFERENCES imagen(id_imagen)
        ON DELETE CASCADE,
    CONSTRAINT chk_embeddings_texto_fuente
        CHECK (num_nonnulls(id_documento, id_imagen) = 1),
    CONSTRAINT chk_embeddings_texto_numero_chunk
        CHECK (numero_chunk > 0),
    CONSTRAINT chk_embeddings_texto_tipo_fuente
        CHECK (
            (id_documento IS NOT NULL AND tipo_contenido = 'documento')
            OR
            (id_imagen IS NOT NULL AND tipo_contenido = 'descripcion_imagen')
        ),
    CONSTRAINT chk_embeddings_texto_estrategia
        CHECK (
            estrategia_chunking IN
            ('fixed-size', 'sentence-aware', 'semantic')
        ),
    CONSTRAINT chk_embeddings_texto_modelo
        CHECK (length(trim(modelo)) > 0)
);

-- Evita repetir el numero de chunk por fuente y estrategia.
CREATE UNIQUE INDEX uq_embeddings_texto_documento_chunk
    ON embeddings_texto (id_documento, estrategia_chunking, numero_chunk)
    WHERE id_documento IS NOT NULL;

CREATE UNIQUE INDEX uq_embeddings_texto_imagen_chunk
    ON embeddings_texto (id_imagen, estrategia_chunking, numero_chunk)
    WHERE id_imagen IS NOT NULL;

CREATE TABLE query_embeddings (
    id_embedding SERIAL PRIMARY KEY,
    id_consulta INT NOT NULL UNIQUE,
    vector_embedding VECTOR(384) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    CONSTRAINT fk_query_embeddings_consulta
        FOREIGN KEY (id_consulta) REFERENCES consulta(id_consulta)
        ON DELETE CASCADE,
    CONSTRAINT chk_query_embeddings_modelo
        CHECK (length(trim(modelo)) > 0)
);

CREATE TABLE query_embeddings_clip (
    id_embedding SERIAL PRIMARY KEY,
    id_consulta INT NOT NULL UNIQUE,
    vector_embedding VECTOR(512) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    CONSTRAINT fk_query_embeddings_clip_consulta
        FOREIGN KEY (id_consulta) REFERENCES consulta(id_consulta)
        ON DELETE CASCADE,
    CONSTRAINT chk_query_embeddings_clip_modelo
        CHECK (length(trim(modelo)) > 0)
);

CREATE TABLE embeddings_imagen (
    id_embedding SERIAL PRIMARY KEY,
    id_imagen INT NOT NULL UNIQUE,
    vector_embedding VECTOR(512) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    CONSTRAINT fk_embeddings_imagen_imagen
        FOREIGN KEY (id_imagen) REFERENCES imagen(id_imagen)
        ON DELETE CASCADE,
    CONSTRAINT chk_embeddings_imagen_modelo
        CHECK (length(trim(modelo)) > 0)
);

-- ============================================================
-- 4. INDICES VECTORIALES HNSW (DISTANCIA COSENO)
-- ============================================================

CREATE INDEX idx_embeddings_texto_vector
    ON embeddings_texto USING hnsw (vector_embedding vector_cosine_ops);

CREATE INDEX idx_query_embeddings_vector
    ON query_embeddings USING hnsw (vector_embedding vector_cosine_ops);

CREATE INDEX idx_query_embeddings_clip_vector
    ON query_embeddings_clip USING hnsw (vector_embedding vector_cosine_ops);

CREATE INDEX idx_embeddings_imagen_vector
    ON embeddings_imagen USING hnsw (vector_embedding vector_cosine_ops);

COMMIT;

-- ============================================================
-- FIN DEL ESQUEMA
-- ============================================================
