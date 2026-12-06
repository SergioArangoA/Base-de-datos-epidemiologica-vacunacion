"""Catalogos del dominio (datos simulados para el proyecto academico)."""

REGIONES = [  # (municipio, peso poblacional, coordenada x, y aproximadas para el mapa)
    ("Manizales", 30, 5.0, 5.0), ("Villamaria", 8, 5.6, 4.6), ("Chinchina", 7, 4.2, 5.4),
    ("La Dorada", 8, 9.2, 6.2), ("Riosucio", 6, 2.4, 7.6), ("Anserma", 5, 2.6, 6.2),
    ("Aguadas", 4, 4.8, 9.4), ("Salamina", 4, 5.4, 8.2), ("Supia", 4, 2.6, 8.6),
    ("Palestina", 4, 4.0, 4.6), ("Neira", 4, 5.2, 6.4), ("Victoria", 3, 8.4, 5.4),
]

VIRUS = [  # nombre, familia
    ("Dengue", "Flaviviridae"), ("Chikungunya", "Togaviridae"), ("Zika", "Flaviviridae"),
    ("Fiebre amarilla", "Flaviviridae"), ("Sarampion", "Paramyxoviridae"), ("Rubeola", "Matonaviridae"),
    ("Paperas", "Paramyxoviridae"), ("Influenza A", "Orthomyxoviridae"), ("SARS-CoV-2", "Coronaviridae"),
    ("Varicela", "Herpesviridae"), ("Hepatitis A", "Picornaviridae"),
]

VIAS = ["vectorial (mosquito Aedes)", "respiratoria (gotas)", "aerea (aerosoles)", "contacto directo",
        "fecal-oral", "vertical (madre a hijo)", "sexual"]

TRANSMISION = {
    "Dengue": ["vectorial (mosquito Aedes)", "vertical (madre a hijo)"],
    "Chikungunya": ["vectorial (mosquito Aedes)", "vertical (madre a hijo)"],
    "Zika": ["vectorial (mosquito Aedes)", "sexual", "vertical (madre a hijo)"],
    "Fiebre amarilla": ["vectorial (mosquito Aedes)"],
    "Sarampion": ["aerea (aerosoles)", "respiratoria (gotas)"],
    "Rubeola": ["respiratoria (gotas)", "vertical (madre a hijo)"],
    "Paperas": ["respiratoria (gotas)", "contacto directo"],
    "Influenza A": ["respiratoria (gotas)", "contacto directo"],
    "SARS-CoV-2": ["respiratoria (gotas)", "aerea (aerosoles)", "contacto directo"],
    "Varicela": ["aerea (aerosoles)", "contacto directo"],
    "Hepatitis A": ["fecal-oral", "contacto directo"],
}

SINTOMAS = ["fiebre", "cefalea", "dolor retroocular", "mialgias", "artralgias", "erupcion cutanea",
            "conjuntivitis", "tos", "rinorrea", "odinofagia", "dolor abdominal", "vomito", "ictericia",
            "inflamacion de parotidas", "ganglios inflamados", "fatiga", "perdida del olfato", "vesiculas",
            "sangrado de mucosas", "diarrea"]

# sintomas por virus con probabilidad de aparecer en una infeccion
SINTOMAS_VIRUS = {
    "Dengue": {"fiebre": .95, "cefalea": .8, "dolor retroocular": .6, "mialgias": .75, "artralgias": .5,
               "erupcion cutanea": .35, "dolor abdominal": .25, "vomito": .2, "sangrado de mucosas": .08},
    "Chikungunya": {"fiebre": .9, "artralgias": .9, "mialgias": .5, "cefalea": .5, "erupcion cutanea": .4},
    "Zika": {"erupcion cutanea": .8, "conjuntivitis": .6, "fiebre": .5, "artralgias": .4, "cefalea": .3},
    "Fiebre amarilla": {"fiebre": .95, "cefalea": .7, "mialgias": .6, "ictericia": .3, "vomito": .4, "sangrado de mucosas": .1},
    "Sarampion": {"fiebre": .95, "erupcion cutanea": .95, "tos": .85, "conjuntivitis": .7, "rinorrea": .7},
    "Rubeola": {"erupcion cutanea": .9, "ganglios inflamados": .7, "fiebre": .6, "artralgias": .3},
    "Paperas": {"inflamacion de parotidas": .9, "fiebre": .7, "cefalea": .4, "fatiga": .4},
    "Influenza A": {"fiebre": .9, "tos": .85, "mialgias": .7, "cefalea": .6, "odinofagia": .5, "fatiga": .6, "rinorrea": .5},
    "SARS-CoV-2": {"fiebre": .6, "tos": .7, "fatiga": .7, "perdida del olfato": .3, "odinofagia": .4, "cefalea": .5},
    "Varicela": {"vesiculas": .95, "fiebre": .7, "fatiga": .4, "cefalea": .3},
    "Hepatitis A": {"ictericia": .7, "fatiga": .8, "dolor abdominal": .6, "vomito": .5, "fiebre": .5, "diarrea": .3},
}

FACTORES = ["diabetes", "hipertension", "embarazo", "asma", "EPOC", "inmunosupresion", "obesidad",
            "enfermedad renal cronica", "cancer en tratamiento"]

EFECTOS = ["dolor en el sitio de inyeccion", "enrojecimiento local", "fiebre", "fatiga", "cefalea", "mialgias",
           "erupcion leve", "nauseas", "linfadenopatia", "reaccion alergica"]

VACUNAS = [  # nombre, tipo, dosis_esquema, virus que previene
    ("Triple viral (SRP)", "virus atenuado", 2, ["Sarampion", "Rubeola", "Paperas"]),
    ("Fiebre amarilla", "virus atenuado", 1, ["Fiebre amarilla"]),
    ("Influenza estacional", "inactivada", 1, ["Influenza A"]),
    ("COVID-19 ARNm", "ARNm", 2, ["SARS-CoV-2"]),
    ("Varicela", "virus atenuado", 2, ["Varicela"]),
    ("Hepatitis A", "inactivada", 1, ["Hepatitis A"]),
    ("Dengue tetravalente (TAK-003)", "virus atenuado tetravalente", 2, ["Dengue"]),
]

PROVEEDORES = [("BioVac Andina", "Colombia"), ("Instituto Serologico del Sur", "India"),
               ("Laboratorios Meridiano", "Francia"), ("GenRNA Pharma", "Estados Unidos"),
               ("Vacunas del Pacifico", "Japon")]

# vacuna -> proveedor (indice) y lotes (codigo, fabricacion, vencimiento)
LOTES = {
    "Triple viral (SRP)": (1, [("SRP-2025-01", "2024-11-10", "2026-11-10"), ("SRP-2025-02", "2025-01-20", "2027-01-20"),
                               ("SRP-2025-03", "2025-03-05", "2027-03-05"), ("SRP-2026-01", "2025-12-01", "2027-12-01")]),
    "Fiebre amarilla": (2, [("FA-2025-01", "2024-10-01", "2027-10-01"), ("FA-2026-01", "2025-10-15", "2028-10-15")]),
    "Influenza estacional": (2, [("FLU-2025-A", "2025-02-01", "2026-02-01"), ("FLU-2026-A", "2026-02-01", "2027-02-01")]),
    "COVID-19 ARNm": (3, [("COV-2025-01", "2025-01-15", "2026-01-15"), ("COV-2025-02", "2025-06-01", "2026-06-01"),
                          ("COV-2026-01", "2026-01-10", "2027-01-10")]),
    "Varicela": (0, [("VAR-2025-01", "2024-12-01", "2026-12-01"), ("VAR-2026-01", "2025-12-15", "2027-12-15")]),
    "Hepatitis A": (0, [("HEPA-2025-01", "2025-03-01", "2027-03-01")]),
    "Dengue tetravalente (TAK-003)": (4, [("DEN-2026-01", "2025-11-01", "2027-11-01"), ("DEN-2026-02", "2026-02-01", "2028-02-01")]),
}

ETIQUETAS = ["curva epidemica", "mapa de casos", "cobertura de vacunacion", "eventos adversos", "sintomas",
             "esquema de vacunacion", "vias de transmision", "boletin", "brote", "campana", "ingles",
             "dengue", "sarampion", "influenza", "hepatitis A", "chikungunya", "varicela", "fiebre amarilla",
             "covid-19", "zika"]
