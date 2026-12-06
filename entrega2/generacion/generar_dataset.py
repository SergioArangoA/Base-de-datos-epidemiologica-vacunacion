"""
Genera el dataset completo de la Entrega 2 a partir de una semilla fija:
  datos/datos_dominio.sql        -> personas, infecciones, dosis y catalogos (INSERTs)
  corpus/documentos.json         -> 60 documentos (metadatos + contenido)
  corpus/imagenes/*.png          -> 100 imagenes asociadas a los documentos
  corpus/imagenes.json           -> metadatos de imagenes (descripcion, etiquetas)
  preguntas/preguntas.json       -> 20 preguntas con ground_truth y filtros

Todos los datos son SIMULADOS con fines academicos.
Uso: python generacion/generar_dataset.py   (desde la carpeta entrega2)
"""
import json, math, os, random, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from catalogos import *
from guias import GUIAS
from acentos import acentuar

R = random.Random(2026)
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIN_DATOS = date(2026, 11, 30)
NOTA = "Documento simulado con fines academicos."

os.makedirs(f"{BASE}/datos", exist_ok=True)
os.makedirs(f"{BASE}/corpus/imagenes", exist_ok=True)
os.makedirs(f"{BASE}/preguntas", exist_ok=True)

def d(s): return date.fromisoformat(s)
def semana(f): return f.isocalendar()[1]
def lunes(f): return f - timedelta(days=f.weekday())
def pct(a, b): return round(100 * a / b) if b else 0
def fmt(f):
    meses = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
    return f"{f.day} de {meses[f.month-1]} de {f.year}"
def fmt_en(f): return f.strftime("%B %d, %Y").replace(" 0", " ")

# ------------------------------------------------------------------ catalogos con ids
reg_id = {n: i + 1 for i, (n, *_ ) in enumerate(REGIONES)}
vir_id = {n: i + 1 for i, (n, _) in enumerate(VIRUS)}
via_id = {n: i + 1 for i, n in enumerate(VIAS)}
sin_id = {n: i + 1 for i, n in enumerate(SINTOMAS)}
fac_id = {n: i + 1 for i, n in enumerate(FACTORES)}
efe_id = {n: i + 1 for i, n in enumerate(EFECTOS)}
vac_id = {n: i + 1 for i, (n, *_ ) in enumerate(VACUNAS)}
prov_id = {n: i + 1 for i, (n, _) in enumerate(PROVEEDORES)}

lotes = []  # (id, codigo, vacuna, proveedor_idx, fab, ven)
for vac, (pidx, ls) in LOTES.items():
    for cod, fab, ven in ls:
        lotes.append(dict(id=len(lotes) + 1, codigo=cod, vacuna=vac, prov=pidx + 1, fab=d(fab), ven=d(ven)))
lote_por_cod = {l["codigo"]: l for l in lotes}

centros = []  # id, region, nombre, tipo
for n, *_ in REGIONES:
    centros.append(dict(id=len(centros) + 1, region=n, nombre=f"Hospital Municipal de {n}" if n != "Manizales" else "Hospital Universitario de Manizales", tipo="hospital"))
for n, nom, tipo in [("Manizales", "Centro de Salud La Enea", "puesto_salud"), ("Manizales", "Clinica San Rafael de Manizales", "clinica"),
                     ("Manizales", "Punto de Vacunacion Cable Plaza", "punto_vacunacion"), ("La Dorada", "Punto de Vacunacion Puerto La Dorada", "punto_vacunacion"),
                     ("Chinchina", "Centro de Salud El Trebol", "puesto_salud"), ("Villamaria", "Punto de Vacunacion Villamaria Centro", "punto_vacunacion")]:
    centros.append(dict(id=len(centros) + 1, region=n, nombre=nom, tipo=tipo))
centros_reg = defaultdict(list)
for c in centros: centros_reg[c["region"]].append(c)
hospital = {c["region"]: c for c in centros if c["tipo"] == "hospital"}

# ------------------------------------------------------------------ personas
NOMBRES_F = "Maria Laura Valentina Daniela Camila Sofia Paula Andrea Natalia Juliana Carolina Luisa Diana Sara Gloria Martha Ana Lucia Isabela Mariana".split()
NOMBRES_M = "Juan Carlos Andres Santiago Sebastian Felipe Jose Luis Diego Alejandro Jorge Mateo Samuel David Miguel Oscar Fernando Julian Esteban Nicolas".split()
APELLIDOS = "Garcia Rodriguez Lopez Martinez Gonzalez Gomez Hernandez Ramirez Torres Ospina Giraldo Arango Valencia Cardona Restrepo Osorio Zuluaga Henao Mejia Castano Salazar Marin Correa Rios Duque".split()

personas = []
pesos = [w for _, w, *_ in REGIONES]
regiones_n = [n for n, *_ in REGIONES]
for i in range(1, 1001):
    sexo = R.choice("FM") if R.random() > 0.01 else "O"
    edad = int(min(92, max(0, R.gauss(34, 21))))
    nac = date(2026, 6, 30) - timedelta(days=edad * 365 + R.randint(0, 364))
    nombre = R.choice(NOMBRES_F if sexo == "F" else NOMBRES_M)
    ape = R.choice(APELLIDOS)
    reg = R.choices(regiones_n, weights=pesos)[0]
    email = f"{nombre.lower()}.{ape.lower()}{i}@correo.co" if R.random() < 0.6 else None
    facs = set()
    if edad > 45 and R.random() < 0.22: facs.add("diabetes")
    if edad > 40 and R.random() < 0.3: facs.add("hipertension")
    if sexo == "F" and 18 <= edad <= 40 and R.random() < 0.08: facs.add("embarazo")
    if R.random() < 0.07: facs.add("asma")
    if edad > 55 and R.random() < 0.08: facs.add("EPOC")
    if R.random() < 0.03: facs.add("inmunosupresion")
    if edad > 18 and R.random() < 0.18: facs.add("obesidad")
    if edad > 50 and R.random() < 0.05: facs.add("enfermedad renal cronica")
    if edad > 40 and R.random() < 0.02: facs.add("cancer en tratamiento")
    personas.append(dict(id=i, nombre=nombre, apellido=ape, nac=nac, sexo=sexo, email=email, region=reg, edad=edad, facs=sorted(facs)))
pers_reg = defaultdict(list)
for p in personas: pers_reg[p["region"]].append(p)

# ------------------------------------------------------------------ infecciones (brotes + casos esporadicos)
BROTES = [  # virus, regiones, inicio, fin, pico, n, nombre
    ("Dengue", ["La Dorada"], "2026-02-02", "2026-04-26", "2026-03-16", 260),
    ("Dengue", ["Chinchina"], "2026-02-16", "2026-05-03", "2026-03-30", 140),
    ("Dengue", ["Palestina"], "2026-03-01", "2026-05-10", "2026-04-06", 80),
    ("Dengue", ["La Dorada", "Victoria", "Chinchina"], "2025-01-06", "2025-12-21", "2025-06-15", 120),
    ("Sarampion", ["Manizales"], "2025-03-03", "2025-05-25", "2025-04-07", 70),
    ("Sarampion", ["Villamaria"], "2025-03-17", "2025-05-18", "2025-04-14", 35),
    ("Hepatitis A", ["Riosucio"], "2025-08-25", "2025-10-26", "2025-09-22", 60),
    ("Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], "2025-04-01", "2025-06-15", "2025-05-05", 220),
    ("Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], "2026-04-06", "2026-06-21", "2026-05-11", 180),
    ("Chikungunya", ["Supia"], "2025-06-02", "2025-08-10", "2025-07-07", 45),
    ("Varicela", ["Anserma"], "2026-08-03", "2026-09-27", "2026-08-31", 40),
    ("SARS-CoV-2", regiones_n, "2025-01-06", "2025-12-28", "2025-08-01", 100),
    ("SARS-CoV-2", regiones_n, "2026-01-05", "2026-11-22", "2026-07-15", 80),
    ("Dengue", ["La Dorada", "Victoria"], "2026-06-01", "2026-11-22", "2026-08-15", 40),
    ("Zika", ["La Dorada"], "2026-02-09", "2026-06-28", "2026-04-01", 20),
    ("Fiebre amarilla", ["Victoria", "La Dorada"], "2025-05-05", "2025-08-31", "2025-06-30", 6),
    ("Rubeola", ["Manizales", "Salamina"], "2025-02-03", "2025-11-30", "2025-06-01", 10),
    ("Paperas", ["Salamina"], "2025-09-29", "2025-11-30", "2025-10-27", 30),
]

def fecha_brote(ini, fin, pico):
    ini, fin, pico = d(ini), d(fin), d(pico)
    while True:
        t = R.triangular(0, (fin - ini).days, (pico - ini).days)
        f = ini + timedelta(days=int(t))
        if ini <= f <= fin: return f

infecciones, sint_inf, usados = [], [], set()
for virus, regs, ini, fin, pico, n in BROTES:
    for _ in range(n):
        while True:
            reg = R.choice(regs)
            p = R.choice(pers_reg[reg])
            f = fecha_brote(ini, fin, pico)
            if (p["id"], virus, f) not in usados: break
        usados.add((p["id"], virus, f))
        vias = TRANSMISION[virus]
        via = None if R.random() < 0.15 else (vias[0] if R.random() < 0.85 else R.choice(vias))
        ffin = f + timedelta(days=R.randint(5, 14))
        ffin = None if ffin > FIN_DATOS else ffin
        iid = len(infecciones) + 1
        infecciones.append(dict(id=iid, persona=p["id"], virus=virus, via=via, region=reg, ini=f, fin=ffin, edad=p["edad"], sexo=p["sexo"]))
        if R.random() > 0.05:
            ss = [s for s, pr in SINTOMAS_VIRUS[virus].items() if R.random() < pr] or [max(SINTOMAS_VIRUS[virus], key=SINTOMAS_VIRUS[virus].get)]
            for s in ss: sint_inf.append((iid, s))
sint_por_inf = defaultdict(list)
for iid, s in sint_inf: sint_por_inf[iid].append(s)

# ------------------------------------------------------------------ dosis aplicadas (campanas)
CAMPANAS = [  # vacuna, regiones, inicio, fin, n, filtro edad, lotes por region (None = cualquiera), dosis2 (fraccion, dias min, dias max, lote)
    ("Triple viral (SRP)", ["Manizales", "Villamaria", "Neira"], "2025-05-12", "2025-07-18", 500, (1, 39),
     {"Manizales": "SRP-2025-02", "Villamaria": "SRP-2025-03", "Neira": "SRP-2025-03"}, (0.62, 30, 50, None)),
    ("Triple viral (SRP)", regiones_n, "2026-01-12", "2026-10-30", 120, (1, 5), "SRP-2026-01", None),
    ("Influenza estacional", regiones_n, "2025-04-01", "2025-06-27", 450, "influenza", "FLU-2025-A", None),
    ("Influenza estacional", regiones_n, "2026-03-09", "2026-05-29", 420, "influenza", "FLU-2026-A", None),
    ("COVID-19 ARNm", regiones_n, "2025-02-03", "2025-04-25", 150, (18, 92), "COV-2025-01", (0.8, 21, 28, "COV-2025-01")),
    ("COVID-19 ARNm", regiones_n, "2026-02-02", "2026-04-30", 100, (60, 92), "COV-2026-01", None),
    ("Dengue tetravalente (TAK-003)", ["La Dorada", "Chinchina", "Palestina"], "2026-05-04", "2026-07-31", 350, (6, 45), "DEN-2026-01", (0.6, 90, 100, "DEN-2026-02")),
    ("Fiebre amarilla", ["La Dorada", "Victoria"], "2025-07-07", "2025-09-26", 150, (1, 59), "FA-2025-01", None),
    ("Hepatitis A", ["Riosucio"], "2025-10-06", "2025-11-28", 180, (1, 59), "HEPA-2025-01", None),
    ("Varicela", ["Anserma"], "2026-09-07", "2026-10-23", 120, (1, 30), "VAR-2026-01", None),
    ("Varicela", regiones_n, "2025-02-03", "2025-11-28", 80, (1, 6), "VAR-2025-01", None),
]
PRIORIDAD_FLU = {"diabetes", "embarazo", "asma", "EPOC", "enfermedad renal cronica", "inmunosupresion", "obesidad", "hipertension"}

dosis, dosis_efe, ya = [], [], set()
def rand_fecha(a, b): return a + timedelta(days=R.randint(0, (b - a).days))

def efectos_para(vac, lote):
    out = []
    base = {"Triple viral (SRP)": 0.14, "COVID-19 ARNm": 0.35, "Dengue tetravalente (TAK-003)": 0.22, "Fiebre amarilla": 0.15}.get(vac, 0.10)
    if lote == "SRP-2025-03": base = 0.34
    if R.random() < base:
        pool = {"Triple viral (SRP)": ["fiebre", "erupcion leve", "dolor en el sitio de inyeccion", "linfadenopatia"],
                "COVID-19 ARNm": ["dolor en el sitio de inyeccion", "fatiga", "cefalea", "mialgias", "fiebre"],
                "Dengue tetravalente (TAK-003)": ["dolor en el sitio de inyeccion", "cefalea", "mialgias", "fatiga", "erupcion leve"],
                "Fiebre amarilla": ["cefalea", "mialgias", "fiebre"]}.get(vac, ["dolor en el sitio de inyeccion", "enrojecimiento local", "fatiga"])
        k = 1 if R.random() < 0.7 else 2
        for e in R.sample(pool, k):
            sev = "leve"
            if lote == "SRP-2025-03" and e == "fiebre" and R.random() < 0.55: sev = "moderado"
            elif R.random() < 0.08: sev = "moderado"
            out.append((e, sev))
    if R.random() < 0.002: out.append(("reaccion alergica", "grave"))
    return out

for vac, regs, ini, fin, n, filtro, lotes_c, d2 in CAMPANAS:
    cand = [p for p in personas if p["region"] in regs]
    if filtro == "influenza":
        prio = [p for p in cand if p["edad"] >= 60 or PRIORIDAD_FLU & set(p["facs"])]
        otros = [p for p in cand if p not in prio]
        R.shuffle(prio); R.shuffle(otros); elegidos = (prio + otros)
    else:
        lo, hi = filtro
        elegidos = [p for p in cand if lo <= p["edad"] <= hi]; R.shuffle(elegidos)
    count = 0
    for p in elegidos:
        if count >= n: break
        if (p["id"], vac, 1) in ya and vac not in ("Influenza estacional", "COVID-19 ARNm"): continue
        num = 1
        if vac in ("Influenza estacional", "COVID-19 ARNm"):
            while (p["id"], vac, num) in ya: num += 1
        lote = lotes_c[p["region"]] if isinstance(lotes_c, dict) else lotes_c
        f = rand_fecha(d(ini), d(fin))
        c = R.choice(centros_reg[p["region"]])
        ya.add((p["id"], vac, num))
        did = len(dosis) + 1
        dosis.append(dict(id=did, persona=p["id"], vacuna=vac, lote=lote, centro=c["id"], region=p["region"], num=num, fecha=f))
        for e, sev in efectos_para(vac, lote): dosis_efe.append((did, e, sev))
        count += 1
        if d2 and R.random() < d2[0]:
            f2 = f + timedelta(days=R.randint(d2[1], d2[2]))
            l2 = d2[3] or lote
            if f2 <= min(FIN_DATOS, lote_por_cod[l2]["ven"]) and (p["id"], vac, num + 1) not in ya:
                ya.add((p["id"], vac, num + 1))
                did = len(dosis) + 1
                dosis.append(dict(id=did, persona=p["id"], vacuna=vac, lote=l2, centro=c["id"], region=p["region"], num=num + 1, fecha=f2))
                for e, sev in efectos_para(vac, l2): dosis_efe.append((did, e, sev))
for x in dosis:
    l = lote_por_cod[x["lote"]]; assert l["fab"] <= x["fecha"] <= l["ven"] and l["vacuna"] == x["vacuna"], x

# ------------------------------------------------------------------ SQL del dominio
def q(v):
    if v is None: return "NULL"
    if isinstance(v, (int, float)): return str(v)
    return "'" + str(v).replace("'", "''") + "'"

def inserts(tabla, cols, filas, lote=500):
    out = []
    for i in range(0, len(filas), lote):
        vals = ",\n".join("(" + ", ".join(q(v) for v in f) + ")" for f in filas[i:i + lote])
        out.append(f"INSERT INTO {tabla} ({', '.join(cols)}) VALUES\n{vals};")
    return "\n".join(out)

sql = ["-- Datos SIMULADOS del dominio (generados con generacion/generar_dataset.py, semilla 2026)", "BEGIN;"]
sql.append(inserts("region", ["id_region", "nombre_region"], [(reg_id[n], n) for n, *_ in REGIONES]))
sql.append(inserts("virus", ["id_virus", "nombre_virus", "familia"], [(vir_id[n], n, f) for n, f in VIRUS]))
sql.append(inserts("via_infeccion", ["id_via", "descripcion"], [(via_id[n], n) for n in VIAS]))
sql.append(inserts("sintoma", ["id_sintoma", "descripcion"], [(sin_id[n], n) for n in SINTOMAS]))
sql.append(inserts("factor_riesgo", ["id_factor", "descripcion"], [(fac_id[n], n) for n in FACTORES]))
sql.append(inserts("efecto_secundario", ["id_efecto", "descripcion"], [(efe_id[n], n) for n in EFECTOS]))
sql.append(inserts("proveedor", ["id_proveedor", "nombre_proveedor", "pais"], [(prov_id[n], n, p) for n, p in PROVEEDORES]))
sql.append(inserts("transmision", ["id_virus", "id_via"], [(vir_id[v], via_id[x]) for v, xs in TRANSMISION.items() for x in xs]))
sql.append(inserts("sintoma_virus", ["id_virus", "id_sintoma"], [(vir_id[v], sin_id[s]) for v, ss in SINTOMAS_VIRUS.items() for s in ss]))
sql.append(inserts("persona", ["id_persona", "nombre", "apellido", "fecha_nacimiento", "sexo", "email", "id_region"],
                   [(p["id"], p["nombre"], p["apellido"], p["nac"].isoformat(), p["sexo"], p["email"], reg_id[p["region"]]) for p in personas]))
sql.append(inserts("persona_factor_riesgo", ["id_persona", "id_factor"], [(p["id"], fac_id[f]) for p in personas for f in p["facs"]]))
sql.append(inserts("centro", ["id_centro", "id_region", "nombre_centro", "tipo_centro"], [(c["id"], reg_id[c["region"]], c["nombre"], c["tipo"]) for c in centros]))
sql.append(inserts("infeccion", ["id_infeccion", "id_persona", "id_virus", "id_via", "id_region", "fecha_inicio", "fecha_fin"],
                   [(x["id"], x["persona"], vir_id[x["virus"]], via_id[x["via"]] if x["via"] else None, reg_id[x["region"]], x["ini"].isoformat(), x["fin"].isoformat() if x["fin"] else None) for x in infecciones]))
sql.append(inserts("sintoma_infeccion", ["id_infeccion", "id_sintoma"], [(i, sin_id[s]) for i, s in sint_inf]))
sql.append(inserts("vacuna", ["id_vacuna", "nombre", "tipo", "dosis_esquema"], [(vac_id[n], n, t, e) for n, t, e, _ in VACUNAS]))
sql.append(inserts("vacuna_virus", ["id_vacuna", "id_virus"], [(vac_id[n], vir_id[v]) for n, _, _, vs in VACUNAS for v in vs]))
sql.append(inserts("lote", ["id_lote", "codigo_lote", "id_vacuna", "id_proveedor", "fecha_fabricacion", "fecha_vencimiento"],
                   [(l["id"], l["codigo"], vac_id[l["vacuna"]], l["prov"], l["fab"].isoformat(), l["ven"].isoformat()) for l in lotes]))
sql.append(inserts("dosis_aplicada", ["id_dosis", "id_persona", "id_vacuna", "id_lote", "id_centro", "numero_dosis", "fecha_aplicacion"],
                   [(x["id"], x["persona"], vac_id[x["vacuna"]], lote_por_cod[x["lote"]]["id"], x["centro"], x["num"], x["fecha"].isoformat()) for x in dosis]))
sql.append(inserts("dosis_efecto", ["id_dosis", "id_efecto", "severidad"], [(i, efe_id[e], s) for i, e, s in dosis_efe]))
sql.append(inserts("etiqueta", ["id_etiqueta", "nombre"], [(i + 1, e) for i, e in enumerate(ETIQUETAS)]))
sql.append(inserts("usuario", ["id_usuario", "nombre", "email", "rol"], [
    (1, "Evaluador del experimento", "evaluador@proyecto.local", "investigador"),
    (2, "Analista de vigilancia 1", "analista1@proyecto.local", "analista_epidemiologico"),
    (3, "Analista de vigilancia 2", "analista2@proyecto.local", "analista_epidemiologico"),
    (4, "Coordinadora PAI", "coordinacion.pai@proyecto.local", "coordinador_pai"),
    (5, "Administrador", "admin@proyecto.local", "administrador")]))
for t, c in [("region", "id_region"), ("virus", "id_virus"), ("via_infeccion", "id_via"), ("sintoma", "id_sintoma"), ("factor_riesgo", "id_factor"),
             ("efecto_secundario", "id_efecto"), ("proveedor", "id_proveedor"), ("persona", "id_persona"), ("centro", "id_centro"),
             ("infeccion", "id_infeccion"), ("vacuna", "id_vacuna"), ("lote", "id_lote"), ("dosis_aplicada", "id_dosis"),
             ("etiqueta", "id_etiqueta"), ("usuario", "id_usuario")]:
    sql.append(f"SELECT setval(pg_get_serial_sequence('{t}', '{c}'), (SELECT MAX({c}) FROM {t}));")
sql.append("COMMIT;")
open(f"{BASE}/datos/datos_dominio.sql", "w", encoding="utf-8").write("\n".join(sql) + "\n")

# ------------------------------------------------------------------ utilidades de estadistica
def casos(virus=None, regs=None, a=None, b=None):
    return [x for x in infecciones if (virus is None or x["virus"] == virus) and (regs is None or x["region"] in regs)
            and (a is None or x["ini"] >= a) and (b is None or x["ini"] <= b)]

def top_sintomas(cs, k=5):
    c = Counter(s for x in cs for s in sint_por_inf[x["id"]])
    return [(s, pct(n, len(cs))) for s, n in c.most_common(k)]

def via_pred(cs):
    c = Counter(x["via"] for x in cs if x["via"])
    return c.most_common(1)[0] if c else (None, 0)

def por_semana(cs, a, b):
    semanas = []; f = lunes(a)
    while f <= b:
        semanas.append(f); f += timedelta(days=7)
    cnt = Counter(lunes(x["ini"]) for x in cs)
    return semanas, [cnt.get(s, 0) for s in semanas]

# ------------------------------------------------------------------ imagenes
imagenes = []  # dict(archivo, doc_idx, descripcion, etiquetas)
COL = ["#2b6cb0", "#c05621", "#2f855a", "#9b2c2c", "#6b46c1", "#b7791f"]

def guardar(fig, nombre):
    fig.tight_layout(); fig.savefig(f"{BASE}/corpus/imagenes/{nombre}", dpi=100); plt.close(fig)

def img_curva(nombre, series, a, b, titulo, ylabel="Casos por semana"):
    fig, ax = plt.subplots(figsize=(9, 5))
    for i, (lab, cs) in enumerate(series):
        sem, val = por_semana(cs, a, b)
        ax.plot(sem, val, marker="o", ms=3, color=COL[i % len(COL)], label=lab)
    ax.set_title(titulo); ax.set_ylabel(ylabel); ax.grid(alpha=.3); ax.legend(); fig.autofmt_xdate()
    guardar(fig, nombre)

def img_barras_semana(nombre, cs, a, b, titulo, color="#c05621"):
    sem, val = por_semana(cs, a, b)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(sem, val, width=6, color=color); ax.set_title(titulo); ax.set_ylabel("Casos nuevos por semana")
    ax.grid(axis="y", alpha=.3); fig.autofmt_xdate(); guardar(fig, nombre)
    i = max(range(len(val)), key=val.__getitem__)
    return sem[i], val[i]

def img_mapa(nombre, cnt, titulo):
    fig, ax = plt.subplots(figsize=(8, 7))
    for n, _, x, y in REGIONES:
        v = cnt.get(n, 0)
        ax.scatter(x, -y, s=60 + v * 18, color="#c53030" if v else "#cbd5e0", alpha=.6, edgecolor="k")
        ax.annotate(f"{acentuar(n)}\n{v}", (x, -y), ha="center", va="center", fontsize=8)
    ax.set_title(titulo); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(1, 10.5); ax.set_ylim(-10.5, -3.5)
    guardar(fig, nombre)

def img_hbar(nombre, pares, titulo, xlabel, color="#2b6cb0"):
    fig, ax = plt.subplots(figsize=(9, 5))
    etq = [acentuar(p[0]) for p in pares][::-1]; val = [p[1] for p in pares][::-1]
    ax.barh(etq, val, color=color); ax.set_title(titulo); ax.set_xlabel(xlabel); ax.grid(axis="x", alpha=.3)
    for i, v in enumerate(val): ax.text(v, i, f" {v}", va="center", fontsize=9)
    guardar(fig, nombre)

def img_barras_grupo(nombre, cats, series, titulo, ylabel):
    fig, ax = plt.subplots(figsize=(9, 5)); w = 0.8 / len(series)
    for i, (lab, vals) in enumerate(series):
        ax.bar([j + i * w for j in range(len(cats))], vals, width=w, label=lab, color=COL[i])
    ax.set_xticks([j + w * (len(series) - 1) / 2 for j in range(len(cats))]); ax.set_xticklabels([acentuar(c) for c in cats], rotation=20)
    ax.set_title(titulo); ax.set_ylabel(ylabel); ax.legend(); ax.grid(axis="y", alpha=.3); guardar(fig, nombre)

def img_esquema(nombre, titulo, hitos, nota):
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.axhline(0, color="#2d3748", lw=2)
    for i, (lab, sub) in enumerate(hitos):
        x = i / max(1, len(hitos) - 1)
        ax.scatter(x, 0, s=900, color="#3182ce", zorder=3)
        ax.text(x, 0, str(i + 1), color="white", ha="center", va="center", fontsize=14, weight="bold", zorder=4)
        ax.text(x, 0.35, acentuar(lab), ha="center", fontsize=11, weight="bold"); ax.text(x, -0.4, acentuar(sub), ha="center", fontsize=9)
    ax.text(0.5, -0.85, acentuar(nota), ha="center", fontsize=9, style="italic")
    ax.set_xlim(-0.2, 1.2); ax.set_ylim(-1.1, 0.8); ax.axis("off"); ax.set_title(acentuar(titulo), fontsize=13)
    guardar(fig, nombre)

def add_img(archivo, doc_idx, desc, etiquetas):
    imagenes.append(dict(archivo=archivo, doc=doc_idx, descripcion=acentuar(desc), etiquetas=etiquetas))

TAG = {"Dengue": "dengue", "Sarampion": "sarampion", "Influenza A": "influenza", "Hepatitis A": "hepatitis A", "Chikungunya": "chikungunya",
       "Varicela": "varicela", "Fiebre amarilla": "fiebre amarilla", "SARS-CoV-2": "covid-19", "Zika": "zika"}

# ------------------------------------------------------------------ documentos
docs = []
def add_doc(titulo, tipo, idioma, fecha, fuente, centro, virus, vacunas, texto):
    docs.append(dict(titulo=acentuar(titulo) if idioma == "es" else titulo, tipo_documento=tipo, idioma=idioma, fecha_publicacion=fecha.isoformat(),
                     fuente=fuente, centro=centro, virus=virus, vacunas=vacunas,
                     contenido_texto=(acentuar(texto) if idioma == "es" else texto).strip() + "\n\n" + (acentuar(NOTA) if idioma == "es" else "Simulated document for academic purposes.")))
    return len(docs) - 1

RECO = {
    "vectorial (mosquito Aedes)": "eliminar los criaderos del mosquito Aedes (recipientes con agua estancada, llantas, floreros), usar toldillo y repelente, y apoyar las jornadas de fumigacion focal",
    "respiratoria (gotas)": "lavarse las manos con frecuencia, usar tapabocas si hay sintomas respiratorios, ventilar los espacios y completar el esquema de vacunacion",
    "aerea (aerosoles)": "aislar a los casos sospechosos, revisar el carne de vacunacion de los contactos y vacunar a los susceptibles dentro de las 72 horas",
    "fecal-oral": "hervir el agua de consumo, lavar frutas y verduras con agua potable y lavarse las manos antes de preparar alimentos",
    "contacto directo": "evitar compartir objetos personales, aislar a los casos y lavarse las manos con frecuencia",
}

# ---- boletines (20)
FUENTE_BOL = "Vigilancia Epidemiologica Departamental de Caldas (simulado)"
periodos = []
f = d("2025-01-06")
while f < d("2026-11-23"):
    periodos.append((f, f + timedelta(days=34))); f += timedelta(days=35)
periodos = [(a, min(b, d("2026-11-29"))) for a, b in periodos[:20]]
for k, (a, b) in enumerate(periodos):
    cs = casos(a=a, b=b)
    prev = casos(a=a - timedelta(days=35), b=a - timedelta(days=1))
    cv = Counter(x["virus"] for x in cs); pv = Counter(x["virus"] for x in prev)
    vir_list = [v for v, _ in cv.most_common()][:5]
    lines = [f"Boletin epidemiologico departamental. Periodo de vigilancia: semanas {semana(a)} a {semana(b)} de {b.year} (del {fmt(a)} al {fmt(b)}).",
             f"Resumen. En el periodo se notificaron {len(cs)} casos de enfermedades de interes en salud publica en los municipios de Caldas, frente a {len(prev)} " + ("caso" if len(prev) == 1 else "casos") + " en el periodo anterior."]
    alertas = []
    for v in vir_list:
        cr = Counter(x["region"] for x in cs if x["virus"] == v)
        tops = ", ".join(f"{acentuar(r)} ({n})" for r, n in cr.most_common(3))
        var = pct(cv[v] - pv[v], pv[v]) if pv[v] else None
        tend = (f"un aumento del {var} %" if var and var > 0 else f"una disminucion del {abs(var)} %" if var and var < 0 else "un comportamiento estable") if var is not None else "casos nuevos frente a un periodo anterior sin notificaciones"
        via, _ = via_pred([x for x in cs if x["virus"] == v])
        lines.append(f"{acentuar(v)}. Se notificaron {cv[v]} " + ("caso" if cv[v] == 1 else "casos") + f", con {tend} respecto al periodo anterior ({pv[v]} " + ("caso" if pv[v] == 1 else "casos") + f"). Los municipios con mas casos fueron {tops}." +
                     (f" La via de transmision predominante fue {via}." if via else ""))
        if cv[v] >= 15 and (pv[v] == 0 or cv[v] > 1.5 * pv[v]):
            alertas.append((v, cr.most_common(3), via))
    if alertas:
        for v, tops, via in alertas:
            lines.append(f"Alerta. Se emite alerta por aumento de casos de {acentuar(v)} en " + ", ".join(acentuar(r) for r, _ in tops) +
                         f". Se recomienda a la poblacion {RECO.get(via, RECO['contacto directo'])}.")
    else:
        lines.append("Alerta. No se emitieron alertas nuevas en el periodo; se mantiene la vigilancia rutinaria.")
    lines.append("Recomendaciones generales. Consultar de inmediato ante fiebre con signos de alarma, mantener al dia el esquema de vacunacion y notificar los casos sospechosos al sistema de vigilancia dentro de las 24 horas.")
    idx = add_doc(f"Boletin epidemiologico de Caldas, semanas {semana(a)} a {semana(b)} de {b.year}", "boletin", "es", b + timedelta(days=4),
                  FUENTE_BOL, None, vir_list, [], "\n\n".join(lines))
    top3 = vir_list[:3]
    nom = f"boletin_{k+1:02d}_curva.png"
    img_curva(nom, [(acentuar(v), [x for x in cs if x["virus"] == v]) for v in top3], a, b, acentuar(f"Casos semanales por virus, semanas {semana(a)}-{semana(b)} de {b.year}"))
    add_img(nom, idx, f"Grafica de lineas con los casos semanales de {', '.join(top3)} en Caldas entre el {fmt(a)} y el {fmt(b)}. " +
            "; ".join(f"{v}: {cv[v]} casos en el periodo" for v in top3) + ".", ["curva epidemica", "boletin"] + [TAG[v] for v in top3 if v in TAG])
    v0 = vir_list[0]; cr0 = Counter(x["region"] for x in cs if x["virus"] == v0)
    nom = f"boletin_{k+1:02d}_mapa.png"
    img_mapa(nom, cr0, acentuar(f"Casos de {v0} por municipio, semanas {semana(a)}-{semana(b)} de {b.year}"))
    add_img(nom, idx, f"Mapa esquematico de Caldas con circulos proporcionales al numero de casos de {v0} por municipio entre el {fmt(a)} y el {fmt(b)}. Municipios con mas casos: " +
            ", ".join(f"{r} ({n})" for r, n in cr0.most_common(3)) + ".", ["mapa de casos", "boletin"] + ([TAG[v0]] if v0 in TAG else []))

# ---- informes de brote (10)
BROTE_DOCS = [  # virus, regiones, inicio, fin, titulo
    ("Dengue", ["La Dorada"], "2026-02-02", "2026-04-26"), ("Dengue", ["Chinchina"], "2026-02-16", "2026-05-03"),
    ("Dengue", ["Palestina"], "2026-03-01", "2026-05-10"), ("Sarampion", ["Manizales"], "2025-03-03", "2025-05-25"),
    ("Sarampion", ["Villamaria"], "2025-03-17", "2025-05-18"), ("Hepatitis A", ["Riosucio"], "2025-08-25", "2025-10-26"),
    ("Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], "2025-04-01", "2025-06-15"),
    ("Chikungunya", ["Supia"], "2025-06-02", "2025-08-10"), ("Varicela", ["Anserma"], "2026-08-03", "2026-09-27"),
    ("Paperas", ["Salamina"], "2025-09-29", "2025-11-30"),
]
EXTRA_BROTE = {
    "Dengue": "Signos de alarma. Se insistio en reconocer los signos de alarma del dengue: dolor abdominal intenso y continuo, vomito persistente, sangrado de mucosas (encias o nariz), somnolencia o irritabilidad, y disminucion de la orina. Ante cualquiera de ellos la persona debe ser remitida de inmediato a urgencias. Tambien se recomendo no automedicarse con acido acetilsalicilico ni antiinflamatorios.",
    "Sarampion": "Acciones de control. Se realizo busqueda activa de casos en un radio de cinco manzanas alrededor de cada caso, se vacuno a los contactos susceptibles dentro de las 72 horas y se adelanto una dosis cero de triple viral a los ninos de 6 a 11 meses. Los casos permanecieron aislados hasta cuatro dias despues del inicio de la erupcion.",
    "Hepatitis A": "Origen probable. La investigacion de campo asocio el brote al consumo de agua de un tanque de almacenamiento comunitario sin cloracion en el sector rural. Se clausuro temporalmente el tanque, se entregaron filtros y pastillas de cloro, y se programo vacunacion de contactos con la vacuna de hepatitis A.",
    "Influenza A": "Acciones de control. Se reforzo la campana de vacunacion contra influenza para mayores de 60 anos, gestantes y personas con enfermedades cronicas, se activaron salas de enfermedad respiratoria en los hospitales y se recomendo el uso de tapabocas en los servicios de urgencias.",
    "Chikungunya": "Acciones de control. Se hicieron jornadas de eliminacion de criaderos casa a casa y fumigacion focal en los barrios con mas casos. Muchos pacientes refirieron dolor articular intenso que persistio varias semanas, por lo que se reforzo el seguimiento en consulta externa.",
    "Varicela": "Acciones de control. El brote comenzo en una institucion educativa. Se aislaron los casos hasta que todas las lesiones estuvieran en costra, se reviso el carne de vacunacion de los estudiantes y se vacuno a los contactos sin dos dosis dentro de los cinco dias posteriores a la exposicion.",
    "Paperas": "Acciones de control. Se recomendo aislamiento de cinco dias desde el inicio de la inflamacion de parotidas y se verifico el esquema de triple viral en estudiantes y docentes del municipio.",
}
for k, (v, regs, ini, fin) in enumerate(BROTE_DOCS):
    a, b = d(ini), d(fin)
    cs = casos(v, regs, a, b)
    reg_txt = ", ".join(acentuar(r) for r in regs)
    edades = [x["edad"] for x in cs]; fem = pct(sum(1 for x in cs if x["sexo"] == "F"), len(cs))
    sts = top_sintomas(cs); via, nvia = via_pred(cs)
    primero, ultimo = min(x["ini"] for x in cs), max(x["ini"] for x in cs)
    semp, valp = por_semana(cs, a, b); ip = max(range(len(valp)), key=valp.__getitem__)
    cr = Counter(x["region"] for x in cs)
    centro = hospital[regs[0]]["nombre"]
    texto = [f"Informe de brote de {v} en {reg_txt}.",
             f"Deteccion. El primer caso del brote inició sintomas el {fmt(primero)} y fue notificado por el {centro}. El ultimo caso asociado inició sintomas el {fmt(ultimo)}.",
             f"Magnitud. Se confirmaron {len(cs)} casos" + (f", distribuidos asi: " + ", ".join(f"{acentuar(r)} {n}" for r, n in cr.most_common()) if len(regs) > 1 else "") +
             f". El pico se presento en la semana del {fmt(semp[ip])}, con {valp[ip]} casos nuevos. La mediana de edad fue de {int(statistics.median(edades))} anos y el {fem} % de los casos fueron mujeres.",
             "Sintomas. Los sintomas mas frecuentes fueron " + ", ".join(f"{s} ({p} %)" for s, p in sts) + ".",
             f"Transmision. La via de transmision predominante fue {via} ({pct(nvia, len(cs))} % de los casos con via conocida o registrada)." if via else "Transmision. La via de transmision no pudo establecerse en la mayoria de los casos.",
             EXTRA_BROTE.get(v, ""),
             f"Medidas recomendadas. Se recomienda a la poblacion {RECO.get(via, RECO['contacto directo'])}. Los servicios de salud deben notificar todo caso sospechoso dentro de las 24 horas.",
             f"Estado. El brote se considero controlado despues de dos periodos de incubacion sin casos nuevos, a partir del {fmt(ultimo + timedelta(days=28))}."]
    idx = add_doc(f"Informe de brote de {v} en {reg_txt}, {a.year}", "informe_brote", "es", ultimo + timedelta(days=30), f"{centro} (simulado)", centro, [v],
                  [n for n, _, _, vs in VACUNAS if v in vs], "\n\n".join(t for t in texto if t))
    nom = f"brote_{k+1:02d}_curva.png"
    pico_s, pico_v = img_barras_semana(nom, cs, a, b, acentuar(f"Curva epidemica del brote de {v} en {reg_txt}"))
    add_img(nom, idx, f"Curva epidemica en barras del brote de {v} en {', '.join(regs)} entre el {fmt(a)} y el {fmt(b)}: casos nuevos por semana, con el pico en la semana del {fmt(pico_s)} ({pico_v} casos) y {len(cs)} casos en total.",
            ["curva epidemica", "brote"] + ([TAG[v]] if v in TAG else []))
    nom = f"brote_{k+1:02d}_sintomas.png"
    img_hbar(nom, sts, acentuar(f"Sintomas mas frecuentes, brote de {v} ({reg_txt})"), "% de casos", "#2f855a")
    add_img(nom, idx, f"Grafica de barras horizontales con el porcentaje de casos que presento cada sintoma en el brote de {v} en {', '.join(regs)}: " +
            ", ".join(f"{s} {p} %" for s, p in sts) + ".", ["sintomas", "brote"] + ([TAG[v]] if v in TAG else []))

# ---- guias (10)
ESQUEMAS = {
    "Guia de vacunacion: triple viral (SRP)": [("Dosis 1", "12 meses"), ("Dosis 2 (refuerzo)", "18 meses")],
    "Guia de vacunacion: fiebre amarilla": [("Dosis unica", "1 a 59 anos en zonas de riesgo")],
    "Guia de vacunacion: influenza estacional": [("Dosis anual", "antes de abril"), ("Repetir", "cada ano")],
    "Guia de vacunacion: COVID-19 con vacuna ARNm": [("Dosis 1", "inicio"), ("Dosis 2", "21 a 28 dias"), ("Refuerzo", "anual en grupos de riesgo")],
    "Guia de vacunacion: varicela": [("Dosis 1", "12 meses"), ("Dosis 2", "5 anos")],
    "Guia de vacunacion: hepatitis A": [("Dosis unica", "12 meses")],
    "Guia de vacunacion: dengue con vacuna tetravalente TAK-003": [("Dosis 1", "mes 0"), ("Dosis 2", "mes 3")],
    "Lineamientos de vacunacion para grupos de riesgo": [("Diabetes", "influenza + COVID-19"), ("Embarazo", "influenza + COVID-19 + Tdap"), ("Inmunosupresion", "solo inactivadas")],
    "Manejo de eventos supuestamente atribuidos a la vacunacion (ESAVI)": [("Leve", "cede solo"), ("Moderado", "requiere consulta"), ("Grave", "notificar en 24 h")],
    "Cadena de frio y manejo de lotes de vacunas": [("Recepcion", "verificar lote"), ("Nevera", "+2 a +8 grados"), ("Aplicacion", "registrar lote y fecha")],
}
for k, g in enumerate(GUIAS):
    centro = hospital["Manizales"]["nombre"]
    idx = add_doc(g["titulo"], "guia_vacunacion", "es", d(g["fecha"]), "Programa Ampliado de Inmunizaciones de Caldas (simulado)", None, g["virus"], g["vacunas"], g["texto"])
    nom = f"guia_{k+1:02d}_esquema.png"
    hitos = ESQUEMAS[g["titulo"]]
    img_esquema(nom, g["titulo"], hitos, "Infografia simulada con fines academicos")
    add_img(nom, idx, f"Infografia de la {g['titulo'].lower()}: linea de tiempo con los pasos " + "; ".join(f"{i+1}) {a} - {b}" for i, (a, b) in enumerate(hitos)) + ".",
            ["esquema de vacunacion"] + [TAG[v] for v in g["virus"] if v in TAG][:2])

# ---- reportes de campana (10)
REPORTES = [  # titulo, vacuna, regiones, desde, hasta
    ("Reporte de la campana de vacunacion triple viral (SRP) 2025 en Manizales, Villamaria y Neira", "Triple viral (SRP)", ["Manizales", "Villamaria", "Neira"], "2025-05-12", "2025-09-30"),
    ("Reporte de vacunacion contra influenza estacional 2025", "Influenza estacional", regiones_n, "2025-04-01", "2025-06-27"),
    ("Reporte de vacunacion contra influenza estacional 2026", "Influenza estacional", regiones_n, "2026-03-09", "2026-05-29"),
    ("Reporte de vacunacion COVID-19 ARNm 2025", "COVID-19 ARNm", regiones_n, "2025-02-03", "2025-05-31"),
    ("Reporte de vacunacion COVID-19 ARNm para mayores de 60 anos, 2026", "COVID-19 ARNm", regiones_n, "2026-02-02", "2026-04-30"),
    ("Reporte de la campana de vacunacion contra el dengue (TAK-003) 2026", "Dengue tetravalente (TAK-003)", ["La Dorada", "Chinchina", "Palestina"], "2026-05-04", "2026-11-30"),
    ("Reporte de vacunacion contra fiebre amarilla 2025 en La Dorada y Victoria", "Fiebre amarilla", ["La Dorada", "Victoria"], "2025-07-07", "2025-09-26"),
    ("Reporte de vacunacion contra hepatitis A en Riosucio, 2025", "Hepatitis A", ["Riosucio"], "2025-10-06", "2025-11-28"),
    ("Reporte de vacunacion contra varicela en Anserma, 2026", "Varicela", ["Anserma"], "2026-09-07", "2026-10-23"),
    ("Reporte de vacunacion de rutina con triple viral, 2026", "Triple viral (SRP)", regiones_n, "2026-01-12", "2026-10-30"),
]
efe_por_dosis = defaultdict(list)
for i, e, s in dosis_efe: efe_por_dosis[i].append((e, s))
rep_stats = {}
for k, (tit, vac, regs, a, b) in enumerate(REPORTES):
    a, b = d(a), d(b)
    ds = [x for x in dosis if x["vacuna"] == vac and x["region"] in regs and a <= x["fecha"] <= b]
    if k == 9: ds = [x for x in ds if x["lote"] == "SRP-2026-01"]
    if k == 0: ds = [x for x in ds if x["lote"] != "SRP-2026-01"]
    porreg = Counter(x["region"] for x in ds)
    d1 = Counter(x["region"] for x in ds if x["num"] == 1); d2c = Counter(x["region"] for x in ds if x["num"] == 2)
    lotes_u = Counter(x["lote"] for x in ds)
    efl = {}
    for l in lotes_u:
        dl = [x for x in ds if x["lote"] == l]
        con = [x for x in dl if efe_por_dosis[x["id"]]]
        ev = Counter(e for x in dl for e, _ in efe_por_dosis[x["id"]])
        mod = sum(1 for x in dl for e, s in efe_por_dosis[x["id"]] if s != "leve")
        efl[l] = dict(n=len(dl), con=len(con), pct=pct(len(con), len(dl)), top=ev.most_common(3), mod=mod)
    rep_stats[k] = dict(ds=ds, porreg=porreg, d1=d1, d2=d2c, efl=efl)
    centro = None if len(regs) > 3 else hospital[regs[0]]["nombre"]
    lines = [f"{tit}.", f"Periodo. Del {fmt(a)} al {fmt(b)}.",
             f"Dosis aplicadas. Se aplicaron {len(ds)} dosis de {vac} en total."]
    if any(d2c.values()):
        lines.append("Por municipio (primeras dosis / segundas dosis): " + "; ".join(f"{acentuar(r)}: {d1[r]} / {d2c[r]}, es decir, {pct(d2c[r], d1[r])} % de las personas con primera dosis completó la segunda" for r in sorted(d1, key=d1.get, reverse=True)) + ".")
    else:
        lines.append("Por municipio: " + ", ".join(f"{acentuar(r)} {n}" for r, n in porreg.most_common()) + ".")
    if vac == "Influenza estacional":
        pr = sum(1 for x in ds if (personas[x["persona"] - 1]["edad"] >= 60 or PRIORIDAD_FLU & set(personas[x["persona"] - 1]["facs"])))
        dia = sum(1 for x in ds if "diabetes" in personas[x["persona"] - 1]["facs"])
        rep_stats[k]["prio"] = (pr, dia)
        lines.append(f"Grupos priorizados. El {pct(pr, len(ds))} % de las dosis ({pr}) se aplico a personas de grupos priorizados: mayores de 60 anos, gestantes y personas con enfermedades cronicas como diabetes, hipertension, asma, EPOC u obesidad. De ellas, {dia} personas tenian diabetes.")
    lines.append("Lotes utilizados y eventos adversos. " + " ".join(
        f"Lote {l}: {s['n']} dosis; {s['con']} personas ({s['pct']} %) reportaron algun evento, principalmente " + ", ".join(e for e, _ in s["top"]) +
        (f"; {s['mod']} eventos fueron de severidad moderada o grave." if s["mod"] else "; todos los eventos fueron leves.") for l, s in sorted(efl.items()) if s["n"]))
    if vac == "Triple viral (SRP)" and "SRP-2025-03" in efl:
        lines.append("Seguimiento del lote SRP-2025-03. Este lote, usado en Villamaria y Neira, acumulo una proporcion de eventos mayor que el lote SRP-2025-02, sobre todo fiebre de severidad moderada y erupcion leve. Siguiendo el protocolo de ESAVI se reviso la cadena de frio en los centros que lo aplicaron; no se encontraron fallas de calidad y el lote se mantuvo en observacion hasta terminar la campana.")
    lines.append("Recomendacion. Completar los esquemas pendientes, mantener el registro del lote en cada dosis aplicada y notificar los eventos moderados o graves dentro de las 24 horas.")
    idx = add_doc(tit, "reporte_campana", "es", b + timedelta(days=10), "Programa Ampliado de Inmunizaciones de Caldas (simulado)", centro,
                  next(vs for n, _, _, vs in VACUNAS if n == vac), [vac], "\n\n".join(lines))
    nom = f"campana_{k+1:02d}_dosis.png"
    if any(d2c.values()):
        cats = sorted(d1, key=d1.get, reverse=True)
        img_barras_grupo(nom, cats, [("Primera dosis", [d1[c] for c in cats]), ("Segunda dosis", [d2c[c] for c in cats])], acentuar(f"Dosis aplicadas por municipio: {vac}"), "Dosis")
        desc = f"Grafica de barras agrupadas con las primeras y segundas dosis de {vac} aplicadas por municipio: " + "; ".join(f"{r} {d1[r]} primeras y {d2c[r]} segundas" for r in cats) + "."
    else:
        img_hbar(nom, porreg.most_common(), acentuar(f"Dosis aplicadas por municipio: {vac}"), "Dosis", "#2b6cb0")
        desc = f"Grafica de barras con las dosis de {vac} aplicadas por municipio: " + ", ".join(f"{r} {n}" for r, n in porreg.most_common(5)) + "."
    tags = ["cobertura de vacunacion", "campana"] + [TAG[v] for v in next(vs for n, _, _, vs in VACUNAS if n == vac) if v in TAG][:2]
    add_img(nom, idx, desc + f" Periodo: {fmt(a)} a {fmt(b)}.", tags)
    nom = f"campana_{k+1:02d}_eventos.png"
    pares = [(l, s["pct"]) for l, s in sorted(efl.items())]
    img_hbar(nom, pares, acentuar(f"Porcentaje de personas con eventos adversos por lote: {vac}"), "% de dosis con algún evento", "#9b2c2c")
    add_img(nom, idx, f"Grafica de barras con el porcentaje de dosis de {vac} que tuvieron algun evento adverso, por lote: " + ", ".join(f"{l} {p} %" for l, p in pares) + ".",
            ["eventos adversos", "campana"] + tags[2:])

# ---- documentos en ingles (10)
FUENTE_EN = "Regional Health Observatory (simulated)"
EN_DOCS = [
    ("Epidemiological update: measles in Caldas, Colombia (2025)", "Sarampion", ["Manizales", "Villamaria"], "2025-03-01", "2025-05-31", "measles"),
    ("Dengue situation report: Caldas, February-March 2026", "Dengue", ["La Dorada", "Chinchina", "Palestina"], "2026-02-01", "2026-03-31", "dengue"),
    ("Dengue situation report: Caldas, April-May 2026", "Dengue", ["La Dorada", "Chinchina", "Palestina"], "2026-04-01", "2026-05-31", "dengue"),
    ("Influenza season summary 2025: central Caldas", "Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], "2025-04-01", "2025-06-30", "influenza"),
    ("Influenza season summary 2026: central Caldas", "Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], "2026-04-01", "2026-06-30", "influenza"),
    ("Hepatitis A outbreak in Riosucio, Caldas (2025)", "Hepatitis A", ["Riosucio"], "2025-08-15", "2025-10-31", "hepatitis A"),
    ("Yellow fever surveillance and vaccination in the Magdalena Medio, 2025", "Fiebre amarilla", ["La Dorada", "Victoria"], "2025-05-01", "2025-09-30", "yellow fever"),
    ("Chikungunya update: Supia, Caldas (2025)", "Chikungunya", ["Supia"], "2025-06-01", "2025-08-31", "chikungunya"),
    ("COVID-19 activity in Caldas, January 2025 to November 2026", "SARS-CoV-2", regiones_n, "2025-01-01", "2026-11-30", "COVID-19"),
    ("Varicella outbreak in a school in Anserma, Caldas (2026)", "Varicela", ["Anserma"], "2026-08-01", "2026-09-30", "varicella"),
]
SYM_EN = {"fiebre": "fever", "cefalea": "headache", "dolor retroocular": "retro-orbital pain", "mialgias": "myalgia", "artralgias": "arthralgia",
          "erupcion cutanea": "skin rash", "conjuntivitis": "conjunctivitis", "tos": "cough", "rinorrea": "runny nose", "odinofagia": "sore throat",
          "dolor abdominal": "abdominal pain", "vomito": "vomiting", "ictericia": "jaundice", "inflamacion de parotidas": "parotid swelling",
          "ganglios inflamados": "swollen lymph nodes", "fatiga": "fatigue", "perdida del olfato": "loss of smell", "vesiculas": "vesicles",
          "sangrado de mucosas": "mucosal bleeding", "diarrea": "diarrhoea"}
VIA_EN = {"vectorial (mosquito Aedes)": "vector-borne (Aedes mosquito)", "respiratoria (gotas)": "respiratory droplets", "aerea (aerosoles)": "airborne (aerosols)",
          "contacto directo": "direct contact", "fecal-oral": "faecal-oral", "vertical (madre a hijo)": "vertical (mother to child)", "sexual": "sexual"}
en_stats = {}
for k, (tit, v, regs, a, b, name) in enumerate(EN_DOCS):
    a, b = d(a), d(b)
    cs = casos(v, regs, a, b); cr = Counter(x["region"] for x in cs); sts = top_sintomas(cs, 4); via, _ = via_pred(cs)
    sem, val = por_semana(cs, a, b); ip = max(range(len(val)), key=val.__getitem__)
    en_stats[k] = dict(n=len(cs), cr=cr, pico=(sem[ip], val[ip]))
    lines = [f"{tit}.", f"Situation. Between {fmt_en(a)} and {fmt_en(b)}, {len(cs)} cases of {name} were reported in " +
             ", ".join(f"{r} ({n})" for r, n in cr.most_common(4)) + f". Weekly cases peaked in the week of {fmt_en(sem[ip])} with {val[ip]} new cases.",
             "Clinical picture. The most frequent symptoms were " + ", ".join(f"{SYM_EN[s]} ({p}%)" for s, p in sts) + ".",
             f"Transmission. The predominant route of transmission was {VIA_EN[via]}." if via else "Transmission. The route of transmission was not recorded for most cases."]
    vac = [n for n, _, _, vs in VACUNAS if v in vs]
    if vac:
        vd = [x for x in dosis if x["vacuna"] == vac[0] and x["region"] in regs and a <= x["fecha"] <= b + timedelta(days=120)]
        if vd:
            lines.append(f"Vaccination response. Health authorities administered {len(vd)} doses of the {vac[0]} vaccine in the affected municipalities during and after the event.")
            en_stats[k]["dosis"] = len(vd)
    lines.append({"dengue": "Recommendations. Eliminate mosquito breeding sites, use bed nets and repellent, and seek urgent care if warning signs appear: severe abdominal pain, persistent vomiting, mucosal bleeding or lethargy.",
                  "measles": "Recommendations. Verify two doses of MMR vaccine, isolate suspected cases and vaccinate susceptible contacts within 72 hours of exposure.",
                  "influenza": "Recommendations. Annual vaccination of older adults, pregnant women and people with chronic diseases such as diabetes, plus hand hygiene and masks for people with respiratory symptoms.",
                  "hepatitis A": "Recommendations. Boil drinking water, chlorinate community water tanks, wash hands before preparing food and vaccinate close contacts.",
                  "yellow fever": "Recommendations. A single dose of yellow fever vaccine provides lifelong protection; it is contraindicated in infants under 6 months and in immunosuppressed people.",
                  "chikungunya": "Recommendations. Control Aedes breeding sites; joint pain may persist for weeks and requires follow-up.",
                  "COVID-19": "Recommendations. Annual booster for people over 60 and those with chronic conditions; stay home when symptomatic.",
                  "varicella": "Recommendations. Isolate cases until all lesions have crusted and vaccinate contacts without two doses within five days."}[name])
    idx = add_doc(tit, "informe_brote" if v != "SARS-CoV-2" else "boletin", "en", b + timedelta(days=12), FUENTE_EN, None, [v], vac, "\n\n".join(lines))
    nom = f"en_{k+1:02d}_chart.png"
    fig, ax = plt.subplots(figsize=(9, 5)); ax.plot(sem, val, color="#6b46c1", marker="o", ms=3)
    ax.set_title(f"Weekly reported cases of {name}"); ax.set_ylabel("Cases per week"); ax.grid(alpha=.3); fig.autofmt_xdate(); guardar(fig, nom)
    add_img(nom, idx, f"Grafica en ingles de los casos semanales de {v} reportados en {', '.join(regs[:4])} entre el {fmt(a)} y el {fmt(b)}, con el pico en la semana del {fmt(sem[ip])} ({val[ip]} casos).",
            ["ingles", "curva epidemica"] + ([TAG[v]] if v in TAG else []))

assert len(docs) == 60, len(docs)
assert len(imagenes) == 100, len(imagenes)
json.dump(docs, open(f"{BASE}/corpus/documentos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for im in imagenes: im["documento"] = docs[im.pop("doc")]["titulo"]
json.dump(imagenes, open(f"{BASE}/corpus/imagenes.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------------ preguntas con ground_truth
def doc_por(prefijo): return next(x for x in docs if x["titulo"].startswith(acentuar(prefijo)))
br = {(v, tuple(r)): i for i, (v, r, *_ ) in enumerate(BROTE_DOCS)}
def bstats(i):
    v, regs, a, b = BROTE_DOCS[i]; cs = casos(v, regs, d(a), d(b))
    sem, val = por_semana(cs, d(a), d(b)); ip = max(range(len(val)), key=val.__getitem__)
    return dict(n=len(cs), sts=top_sintomas(cs), via=via_pred(cs)[0], pico=(sem[ip], val[ip]), primero=min(x["ini"] for x in cs))
den = [bstats(0), bstats(1), bstats(2)]
sar = bstats(3); hep = bstats(5); var_ = bstats(8)
srp = rep_stats[0]; flu25 = rep_stats[1]; flu26 = rep_stats[2]; denv = rep_stats[5]
c_flu25 = len(casos("Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], d("2025-04-01"), d("2025-06-30")))
c_flu26 = len(casos("Influenza A", ["Manizales", "Villamaria", "Neira", "Chinchina"], d("2026-04-01"), d("2026-06-30")))

F = lambda **k: dict(virus=None, vacuna=None, idioma=None, fecha_desde=None, fecha_hasta=None, tipo_documento=None) | k
P = [
    ("hibrida", "¿Qué municipios de Caldas reportaron aumento de casos de dengue en 2026 y qué medidas se recomendaron?",
     f"En 2026 hubo brotes de dengue en La Dorada ({den[0]['n']} casos), Chinchiná ({den[1]['n']} casos) y Palestina ({den[2]['n']} casos). Se recomendó eliminar los criaderos del mosquito Aedes, usar toldillo y repelente, apoyar la fumigación focal, reconocer los signos de alarma y vacunar con la vacuna TAK-003 a las personas de 6 a 45 años de esos municipios.",
     F(virus="Dengue", idioma="es", fecha_desde="2026-01-01")),
    ("texto", "¿Cuáles son los signos de alarma del dengue?",
     "Los signos de alarma del dengue son dolor abdominal intenso y continuo, vómito persistente, sangrado de mucosas (encías o nariz), somnolencia o irritabilidad y disminución de la orina. Ante cualquiera de ellos se debe acudir de inmediato a urgencias y no automedicarse con ácido acetilsalicílico ni antiinflamatorios.", F()),
    ("imagen", "Muéstrame la curva epidémica del brote de dengue en La Dorada",
     f"La curva epidémica del brote de dengue en La Dorada en 2026 muestra los casos nuevos por semana entre febrero y abril, con el pico en la semana del {fmt(den[0]['pico'][0])} ({den[0]['pico'][1]} casos) y {den[0]['n']} casos en total.", F()),
    ("hibrida", "¿Qué efectos adversos se reportaron con la vacuna triple viral y en qué lotes?",
     "En la campaña de triple viral de 2025 se usaron los lotes SRP-2025-02 (Manizales) y SRP-2025-03 (Villamaría y Neira). " +
     " ".join(f"El lote {l} tuvo eventos en el {s['pct']} % de las dosis, principalmente {', '.join(e for e, _ in s['top'])}." for l, s in sorted(srp['efl'].items())) +
     " El lote SRP-2025-03 acumuló más eventos, sobre todo fiebre moderada y erupción leve; se revisó la cadena de frío, no se encontraron fallas de calidad y el lote quedó en observación.",
     F(vacuna="Triple viral (SRP)")),
    ("hibrida", "¿Qué porcentaje de personas completó la segunda dosis de triple viral en cada municipio durante la campaña de 2025?",
     "En la campaña de triple viral de 2025: " + "; ".join(f"{acentuar(r)} aplicó {srp['d1'][r]} primeras dosis y {srp['d2'][r]} segundas ({pct(srp['d2'][r], srp['d1'][r])} % completó la segunda dosis)" for r in sorted(srp['d1'], key=srp['d1'].get, reverse=True)) + ".",
     F(vacuna="Triple viral (SRP)", tipo_documento="reporte_campana")),
    ("texto", "¿Qué recomiendan las guías sobre vacunar contra la influenza a personas con diabetes?",
     "Las personas con diabetes deben vacunarse contra la influenza cada año, aunque su enfermedad esté controlada, y al inicio de la campaña, porque tienen mayor riesgo de complicaciones como neumonía y descompensación de la glucosa (hasta tres veces más riesgo de hospitalización). La vacuna es inactivada, segura en este grupo y puede aplicarse el mismo día que otras vacunas; también se recomienda el refuerzo anual de COVID-19.", F()),
    ("hibrida", "According to the 2025 English-language reports, how did measles evolve in Caldas?",
     f"Between March and May 2025, {en_stats[0]['n']} measles cases were reported in Manizales ({en_stats[0]['cr']['Manizales']}) and Villamaría ({en_stats[0]['cr']['Villamaria']}). Weekly cases peaked in the week of {fmt_en(en_stats[0]['pico'][0])} with {en_stats[0]['pico'][1]} new cases. Transmission was mainly airborne, and the response included MMR vaccination of susceptible contacts within 72 hours" +
     (f" ({en_stats[0]['dosis']} doses administered)." if en_stats[0].get('dosis') else "."), F(virus="Sarampion", idioma="en", fecha_desde="2025-01-01", fecha_hasta="2025-12-31")),
    ("texto", "¿Por qué vías se transmite el chikungunya y qué medidas de control se aplicaron en Supía?",
     "El chikungunya se transmite principalmente por la picadura del mosquito Aedes (vía vectorial) y también puede transmitirse de madre a hijo. En el brote de Supía de 2025 se hicieron jornadas de eliminación de criaderos casa a casa y fumigación focal en los barrios con más casos, y se reforzó el seguimiento de los pacientes con dolor articular persistente.", F()),
    ("texto", "¿Cuáles son las contraindicaciones de la vacuna contra la fiebre amarilla?",
     "La vacuna contra la fiebre amarilla está contraindicada en menores de 6 meses, en personas con inmunosupresión (VIH avanzado, cáncer en tratamiento, corticoides en dosis altas), en personas con alergia grave al huevo y en quienes tienen antecedentes de enfermedad del timo. En embarazadas, lactantes y mayores de 60 años solo se aplica si el riesgo es alto y tras valoración médica.", F()),
    ("texto", "¿Cuál es el esquema de la vacuna contra el dengue TAK-003 y a quién se prioriza?",
     "La vacuna TAK-003 se aplica en dos dosis separadas por tres meses (meses 0 y 3) por vía subcutánea. El lineamiento departamental prioriza a las personas de 6 a 45 años que residen en La Dorada, Chinchiná y Palestina. Está contraindicada en embarazo, lactancia e inmunosupresión.", F()),
    ("hibrida", "¿Cuál fue el origen del brote de hepatitis A en Riosucio y cuántos casos hubo?",
     f"El brote de hepatitis A en Riosucio en 2025 tuvo {hep['n']} casos, con pico en la semana del {fmt(hep['pico'][0])}. Se asoció al consumo de agua de un tanque de almacenamiento comunitario sin cloración en el sector rural (transmisión fecal-oral). Se clausuró el tanque, se entregaron filtros y pastillas de cloro y se vacunó a los contactos.",
     F(virus="Hepatitis A", tipo_documento="informe_brote")),
    ("texto", "¿A qué temperatura se deben conservar las vacunas?",
     "La mayoría de las vacunas del programa se conservan entre +2 y +8 °C; las vacunas inactivadas nunca deben congelarse. Las vacunas ARNm se almacenan congeladas y, después de descongeladas, entre +2 y +8 °C por el tiempo autorizado. La temperatura se registra dos veces al día y, si sale del rango, las vacunas quedan en cuarentena.", F()),
    ("texto", "¿Qué es un ESAVI grave y qué se debe hacer ante uno?",
     "Un ESAVI grave es un evento después de la vacunación que requiere hospitalización, pone en riesgo la vida, causa discapacidad o la muerte, como una anafilaxia. Se debe estabilizar y remitir al paciente, notificar al sistema de vigilancia dentro de las 24 horas, registrar la vacuna, el lote, la fecha y el centro, conservar el frasco y dejar el lote en observación hasta terminar la investigación.", F()),
    ("imagen", "Muéstrame una gráfica de las dosis de la vacuna contra el dengue aplicadas por municipio",
     "La gráfica de barras agrupadas muestra las primeras y segundas dosis de la vacuna TAK-003 aplicadas en 2026 por municipio: " + "; ".join(f"{acentuar(r)} {denv['d1'][r]} primeras y {denv['d2'][r]} segundas" for r in sorted(denv['d1'], key=denv['d1'].get, reverse=True)) + ".", F()),
    ("imagen", "Muéstrame la infografía del esquema de vacunación de la triple viral",
     "La infografía de la guía de vacunación triple viral (SRP) muestra una línea de tiempo con dos pasos: dosis 1 a los 12 meses y dosis 2 (refuerzo) a los 18 meses.", F()),
    ("hibrida", "¿Cómo se comparó la temporada de influenza de 2026 con la de 2025 en el centro de Caldas?",
     f"En la temporada de influenza de 2025 (abril a junio) se reportaron {c_flu25} casos en Manizales, Villamaría, Neira y Chinchiná, y en 2026 se reportaron {c_flu26}, es decir, {'menos' if c_flu26 < c_flu25 else 'más'} casos que en 2025. En ambos años se vacunó prioritariamente a mayores de 60 años, gestantes y personas con enfermedades crónicas ({len(flu25['ds'])} dosis en 2025 y {len(flu26['ds'])} en 2026).",
     F(virus="Influenza A", fecha_desde="2025-01-01")),
    ("texto", "¿Cuáles fueron los síntomas más frecuentes en el brote de sarampión de Manizales?",
     "En el brote de sarampión de Manizales de 2025 los síntomas más frecuentes fueron " + ", ".join(f"{acentuar(s)} ({p} %)" for s, p in sar['sts']) + f". Hubo {sar['n']} casos y la transmisión fue principalmente aérea.", F()),
    ("hibrida", "¿Qué pasó con el brote de varicela en Anserma en 2026 y qué medidas se tomaron?",
     f"El brote de varicela en Anserma en 2026 comenzó en una institución educativa y tuvo {var_['n']} casos, con pico en la semana del {fmt(var_['pico'][0])}. Se aislaron los casos hasta que todas las lesiones estuvieran en costra, se revisó el carné de vacunación de los estudiantes y se vacunó a los contactos sin dos dosis dentro de los cinco días posteriores a la exposición.",
     F(virus="Varicela", fecha_desde="2026-01-01")),
    ("hibrida", "¿Cuántas dosis de influenza se aplicaron en la campaña de 2026 y a qué grupos se priorizó?",
     f"En la campaña de influenza estacional de 2026 (marzo a mayo) se aplicaron {len(flu26['ds'])} dosis. El {pct(flu26['prio'][0], len(flu26['ds']))} % ({flu26['prio'][0]}) se aplicó a grupos priorizados: mayores de 60 años, gestantes y personas con enfermedades crónicas como diabetes, hipertensión, asma, EPOC u obesidad; {flu26['prio'][1]} personas vacunadas tenían diabetes.",
     F(vacuna="Influenza estacional", tipo_documento="reporte_campana", fecha_desde="2026-01-01")),
    ("hibrida", "What yellow fever vaccination response took place in the Magdalena Medio in 2025?",
     f"In 2025, {en_stats[6]['n']} yellow fever cases were reported in La Dorada and Victoria, and health authorities administered {en_stats[6].get('dosis', len(rep_stats[6]['ds']))} doses of yellow fever vaccine in those municipalities. A single dose provides lifelong protection; it is contraindicated in infants under 6 months and immunosuppressed people.",
     F(virus="Fiebre amarilla", idioma="en")),
]
preguntas = [dict(id=i + 1, tipo_consulta=t, texto_pregunta=q_, ground_truth=gt, filtros=fl) for i, (t, q_, gt, fl) in enumerate(P)]
json.dump(preguntas, open(f"{BASE}/preguntas/preguntas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"personas={len(personas)} infecciones={len(infecciones)} sintomas_inf={len(sint_inf)} dosis={len(dosis)} efectos={len(dosis_efe)}")
print(f"documentos={len(docs)} imagenes={len(imagenes)} preguntas={len(preguntas)}")
print("palabras por documento:", min(len(x['contenido_texto'].split()) for x in docs), "-", max(len(x['contenido_texto'].split()) for x in docs),
      "total", sum(len(x['contenido_texto'].split()) for x in docs))
