"""Restaura tildes en palabras frecuentes del corpus (los textos se escriben sin tildes en el codigo)."""
import re

_PALABRAS = """vacunacion:vacunación aplicacion:aplicación infeccion:infección infecciones:infecciones poblacion:población
anos:años ano:año dias:días sintomas:síntomas sintoma:síntoma epidemiologico:epidemiológico epidemiologica:epidemiológica
epidemiologicos:epidemiológicos epidemica:epidémica region:región regiones:regiones ademas:además tambien:también segun:según
mas:más   despues:después numero:número semana:semana semanas:semanas transmision:transmisión
vigilancia:vigilancia notificacion:notificación proteccion:protección reaccion:reacción reacciones:reacciones
alergica:alérgica alergico:alérgico inyeccion:inyección conservacion:conservación indicacion:indicación
contraindicacion:contraindicación contraindicaciones:contraindicaciones exposicion:exposición erupcion:erupción
vomito:vómito cefalea:cefalea mialgias:mialgias inflamacion:inflamación perdida:pérdida parotidas:parótidas
olfato:olfato hepatica:hepática cronica:crónica cronicas:crónicas medico:médico medica:médica valoracion:valoración
neumonia:neumonía glucosa:glucosa intramuscular:intramuscular subcutanea:subcutánea via:vía vias:vías
ninos:niños nino:niño campana:campaña campanas:campañas companeros:compañeros ensena:enseña celulas:células
proteina:proteína genetico:genético fabricacion:fabricación codigo:código minimo:mínimo maximo:máximo
deteccion:detección confirmacion:confirmación situacion:situación evolucion:evolución distribucion:distribución
disminucion:disminución recomendacion:recomendación recomendaciones:recomendaciones intervencion:intervención
fumigacion:fumigación eliminacion:eliminación educacion:educación investigacion:investigación comunicacion:comunicación
clasificacion:clasificación hospitalizacion:hospitalización discapacidad:discapacidad unica:única unico:único
selvaticos:selváticos timo:timo excepcionales:excepcionales neurologica:neurológica viscerotropica:viscerotrópica
centigrados:centígrados frio:frío programatico:programático rapido:rápido rapida:rápida ultimo:último ultima:última
proximo:próximo proxima:próxima periodo:período mediana:mediana porcentaje:porcentaje sangrado:sangrado
encias:encías nariz:nariz somnolencia:somnolencia articulos:artículos catalogo:catálogo tecnica:técnica
caracteristicas:características basico:básico basica:básica analisis:análisis sistematico:sistemático
publico:público publica:pública paises:países pais:país hospitalario:hospitalario esquema:esquema refuerzo:refuerzo
lineamiento:lineamiento lactancia:lactancia gestantes:gestantes adolescentes:adolescentes riesgo:riesgo
Magdalena:Magdalena Chinchina:Chinchiná Villamaria:Villamaría Supia:Supía Sarampion:Sarampión sarampion:sarampión
rubeola:rubéola Rubeola:Rubéola informe:informe boletin:boletín Boletin:Boletín Guia:Guía guia:guía guias:guías
Vacunacion:Vacunación Campana:Campaña Evolucion:Evolución Situacion:Situación Distribucion:Distribución
Contraindicaciones:Contraindicaciones Conservacion:Conservación Indicaciones:Indicaciones Prevencion:Prevención
prevencion:prevención Clasificacion:Clasificación Comunicacion:Comunicación Analisis:Análisis  Recomendaciones:Recomendaciones
Esquema:Esquema Deteccion:Detección Sintomas:Síntomas Vias:Vías Via:Vía Medidas:Medidas Hipertension:Hipertensión
hipertension:hipertensión Obesidad:Obesidad Embarazo:Embarazo Inmunosupresion:Inmunosupresión inmunosupresion:inmunosupresión
Asma:Asma Mayores:Mayores Temperaturas:Temperaturas Trazabilidad:Trazabilidad Registro:Registro Manejo:Manejo
Frascos:Frascos Diabetes:Diabetes Indicaciones:Indicaciones vesiculas:vesículas aerea:aérea Aerea:Aérea
garganta:garganta categoria:categoría tendencia:tendencia notifico:notificó notificaron:notificaron
acumulo:acumuló acumularon:acumularon presento:presentó presentaron:presentaron 
aplico:aplicó aplicaron:aplicaron reporto:reportó reportaron:reportaron  identifico:identificó
alcanzo:alcanzó concentro:concentró dosis:dosis movil:móvil moviles:móviles jornadas:jornadas tecnico:técnico
tecnicos:técnicos busqueda:búsqueda activa:activa estudio:estudio deposito:depósito depositos:depósitos
agua:agua acueducto:acueducto mosquitero:mosquitero toldillo:toldillo criaderos:criaderos interes:interés dia:día Tambien:También recomendo:recomendó considero:consideró incubacion:incubación algun:algún proporcion:proporción reviso:revisó observacion:observación Recomendacion:Recomendación academicos:académicos Transmision:Transmisión acido:ácido acetilsalicilico:acetilsalicílico periodos:períodos insistio:insistió cloracion:cloración clausuro:clausuró asocio:asoció realizo:realizó vacuno:vacunó programo:programó reforzo:reforzó comenzo:comenzó verifico:verificó tapabocas:tapabocas carne:carné Periodo:Período periodo:período""".split()

_MAPA = dict(p.split(":", 1) for p in _PALABRAS if ":" in p)
_RE = re.compile(r"\b(" + "|".join(sorted(map(re.escape, _MAPA), key=len, reverse=True)) + r")\b")


def acentuar(texto: str) -> str:
    return _RE.sub(lambda m: _MAPA[m.group(1)], texto)
