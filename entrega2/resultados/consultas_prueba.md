# Resultados de las consultas de prueba


## 1. SQL clasica: imagenes con las etiquetas 'curva epidemica' y 'dengue'

| id_imagen | ruta_archivo | titulo |
|---|---|---|
| 1 | corpus/imagenes/boletin_01_curva.png | Boletín epidemiológico de Caldas, semanas 2 a 6 de 2025 |
| 3 | corpus/imagenes/boletin_02_curva.png | Boletín epidemiológico de Caldas, semanas 7 a 11 de 2025 |
| 5 | corpus/imagenes/boletin_03_curva.png | Boletín epidemiológico de Caldas, semanas 12 a 16 de 2025 |
| 7 | corpus/imagenes/boletin_04_curva.png | Boletín epidemiológico de Caldas, semanas 17 a 21 de 2025 |
| 9 | corpus/imagenes/boletin_05_curva.png | Boletín epidemiológico de Caldas, semanas 22 a 26 de 2025 |
| 11 | corpus/imagenes/boletin_06_curva.png | Boletín epidemiológico de Caldas, semanas 27 a 31 de 2025 |
| 13 | corpus/imagenes/boletin_07_curva.png | Boletín epidemiológico de Caldas, semanas 32 a 36 de 2025 |
| 15 | corpus/imagenes/boletin_08_curva.png | Boletín epidemiológico de Caldas, semanas 37 a 41 de 2025 |
| 17 | corpus/imagenes/boletin_09_curva.png | Boletín epidemiológico de Caldas, semanas 42 a 46 de 2025 |
| 19 | corpus/imagenes/boletin_10_curva.png | Boletín epidemiológico de Caldas, semanas 47 a 51 de 2025 |
| 23 | corpus/imagenes/boletin_12_curva.png | Boletín epidemiológico de Caldas, semanas 5 a 9 de 2026 |
| 25 | corpus/imagenes/boletin_13_curva.png | Boletín epidemiológico de Caldas, semanas 10 a 14 de 2026 |
| 27 | corpus/imagenes/boletin_14_curva.png | Boletín epidemiológico de Caldas, semanas 15 a 19 de 2026 |
| 29 | corpus/imagenes/boletin_15_curva.png | Boletín epidemiológico de Caldas, semanas 20 a 24 de 2026 |
| 31 | corpus/imagenes/boletin_16_curva.png | Boletín epidemiológico de Caldas, semanas 25 a 29 de 2026 |
| 33 | corpus/imagenes/boletin_17_curva.png | Boletín epidemiológico de Caldas, semanas 30 a 34 de 2026 |
| 35 | corpus/imagenes/boletin_18_curva.png | Boletín epidemiológico de Caldas, semanas 35 a 39 de 2026 |
| 37 | corpus/imagenes/boletin_19_curva.png | Boletín epidemiológico de Caldas, semanas 40 a 44 de 2026 |
| 39 | corpus/imagenes/boletin_20_curva.png | Boletín epidemiológico de Caldas, semanas 45 a 48 de 2026 |
| 41 | corpus/imagenes/brote_01_curva.png | Informe de brote de Dengue en La Dorada, 2026 |
| 43 | corpus/imagenes/brote_02_curva.png | Informe de brote de Dengue en Chinchiná, 2026 |
| 45 | corpus/imagenes/brote_03_curva.png | Informe de brote de Dengue en Palestina, 2026 |
| 92 | corpus/imagenes/en_02_chart.png | Dengue situation report: Caldas, February-March 2026 |
| 93 | corpus/imagenes/en_03_chart.png | Dengue situation report: Caldas, April-May 2026 |


## 2. SQL clasica: infecciones de dengue por municipio en 2026

| nombre_region | infecciones | primer_caso | ultimo_caso |
|---|---|---|---|
| La Dorada | 280 | 2026-02-02 | 2026-11-07 |
| Chinchina | 140 | 2026-02-21 | 2026-04-27 |
| Palestina | 80 | 2026-03-02 | 2026-05-01 |
| Victoria | 20 | 2026-06-04 | 2026-10-18 |


## 3. SQL clasica: eventos adversos de la triple viral por lote y severidad

| codigo_lote | severidad | efecto | casos |
|---|---|---|---|
| SRP-2025-02 | leve | fiebre | 21 |
| SRP-2025-02 | leve | dolor en el sitio de inyeccion | 16 |
| SRP-2025-02 | leve | erupcion leve | 13 |
| SRP-2025-02 | leve | linfadenopatia | 13 |
| SRP-2025-02 | grave | reaccion alergica | 2 |
| SRP-2025-02 | moderado | dolor en el sitio de inyeccion | 2 |
| SRP-2025-02 | moderado | linfadenopatia | 1 |
| SRP-2025-02 | moderado | erupcion leve | 1 |
| SRP-2025-02 | moderado | fiebre | 1 |
| SRP-2025-03 | leve | erupcion leve | 14 |
| SRP-2025-03 | moderado | fiebre | 12 |
| SRP-2025-03 | leve | linfadenopatia | 11 |
| SRP-2025-03 | leve | dolor en el sitio de inyeccion | 10 |
| SRP-2025-03 | leve | fiebre | 4 |
| SRP-2025-03 | moderado | linfadenopatia | 2 |
| SRP-2026-01 | leve | dolor en el sitio de inyeccion | 1 |


## 4. SQL clasica: personas vacunadas por vacuna (primeras y segundas dosis)

| vacuna | primeras_dosis | segundas_dosis |
|---|---|---|
| Influenza estacional | 485 | 385 |
| Triple viral (SRP) | 312 | 194 |
| COVID-19 ARNm | 234 | 122 |
| Dengue tetravalente (TAK-003) | 132 | 75 |
| Fiebre amarilla | 103 | 0 |
| Hepatitis A | 64 | 0 |
| Varicela | 56 | 0 |


## 5. SQL clasica: sintomas mas frecuentes en infecciones de sarampion

| sintoma | casos | porcentaje |
|---|---|---|
| fiebre | 95 | 90.5 |
| erupcion cutanea | 92 | 87.6 |
| tos | 83 | 79.0 |
| rinorrea | 68 | 64.8 |
| conjuntivitis | 64 | 61.0 |


## 6. Vectorial texto -> texto: "¿Cuáles son los signos de alarma del dengue?" (top 3 por estrategia)

| estrategia | documento | chunk | score | fragmento |
|---|---|---|---|---|
| fixed-size | Informe de brote de Dengue en Palestina, 2026 | 1 | 0.886 | Informe de brote de Dengue en Palestina. Detección. El primer caso del brote inició síntomas el 2 de marzo de 2026 y fue |
| fixed-size | Informe de brote de Dengue en La Dorada, 2026 | 1 | 0.886 | Informe de brote de Dengue en La Dorada. Detección. El primer caso del brote inició síntomas el 2 de febrero de 2026 y f |
| fixed-size | Informe de brote de Dengue en Chinchiná, 2026 | 1 | 0.884 | Informe de brote de Dengue en Chinchiná. Detección. El primer caso del brote inició síntomas el 21 de febrero de 2026 y  |
| sentence-aware | Informe de brote de Dengue en La Dorada, 2026 | 3 | 0.912 | Signos de alarma. Se insistió en reconocer los signos de alarma del dengue: dolor abdominal intenso y continuo, vómito p |
| sentence-aware | Informe de brote de Dengue en Chinchiná, 2026 | 3 | 0.911 | Signos de alarma. Se insistió en reconocer los signos de alarma del dengue: dolor abdominal intenso y continuo, vómito p |
| sentence-aware | Informe de brote de Dengue en Palestina, 2026 | 3 | 0.910 | Signos de alarma. Se insistió en reconocer los signos de alarma del dengue: dolor abdominal intenso y continuo, vómito p |
| semantic | Informe de brote de Dengue en La Dorada, 2026 | 1 | 0.874 | Informe de brote de Dengue en La Dorada. Detección. El primer caso del brote inició síntomas el 2 de febrero de 2026 y f |
| semantic | Informe de brote de Dengue en Palestina, 2026 | 1 | 0.873 | Informe de brote de Dengue en Palestina. Detección. El primer caso del brote inició síntomas el 2 de marzo de 2026 y fue |
| semantic | Informe de brote de Dengue en Chinchiná, 2026 | 1 | 0.872 | Informe de brote de Dengue en Chinchiná. Detección. El primer caso del brote inició síntomas el 21 de febrero de 2026 y  |


## 7. Vectorial texto -> imagen (CLIP): "gráfica de la curva epidémica de un brote de dengue"

| id_imagen | archivo | score | descripcion |
|---|---|---|---|
| 93 | corpus/imagenes/en_03_chart.png | 0.338 | Grafica en ingles de los casos semanales de Dengue reportados en La Dorada, Chinchiná, Palestina entre el 1 de abril de  |
| 41 | corpus/imagenes/brote_01_curva.png | 0.336 | Curva epidémica en barras del brote de Dengue en La Dorada entre el 2 de febrero de 2026 y el 26 de abril de 2026: casos |
| 92 | corpus/imagenes/en_02_chart.png | 0.334 | Grafica en ingles de los casos semanales de Dengue reportados en La Dorada, Chinchiná, Palestina entre el 1 de febrero d |
| 43 | corpus/imagenes/brote_02_curva.png | 0.333 | Curva epidémica en barras del brote de Dengue en Chinchiná entre el 16 de febrero de 2026 y el 3 de mayo de 2026: casos  |
| 51 | corpus/imagenes/brote_06_curva.png | 0.325 | Curva epidémica en barras del brote de Hepatitis A en Riosucio entre el 25 de agosto de 2025 y el 26 de octubre de 2025: |


## 8. Vectorial imagen -> imagen (CLIP): imagenes parecidas a corpus/imagenes/brote_01_curva.png

| id_imagen | archivo | score | descripcion |
|---|---|---|---|
| 43 | corpus/imagenes/brote_02_curva.png | 0.872 | Curva epidémica en barras del brote de Dengue en Chinchiná entre el 16 de febrero de 2026 y el 3 de mayo de 2026: casos  |
| 45 | corpus/imagenes/brote_03_curva.png | 0.807 | Curva epidémica en barras del brote de Dengue en Palestina entre el 1 de marzo de 2026 y el 10 de mayo de 2026: casos nu |
| 57 | corpus/imagenes/brote_09_curva.png | 0.792 | Curva epidémica en barras del brote de Varicela en Anserma entre el 3 de agosto de 2026 y el 27 de septiembre de 2026: c |
| 47 | corpus/imagenes/brote_04_curva.png | 0.778 | Curva epidémica en barras del brote de Sarampión en Manizales entre el 3 de marzo de 2025 y el 25 de mayo de 2025: casos |
| 51 | corpus/imagenes/brote_06_curva.png | 0.754 | Curva epidémica en barras del brote de Hepatitis A en Riosucio entre el 25 de agosto de 2025 y el 26 de octubre de 2025: |


## 9. Vectorial texto -> imagen por descripcion (e5): "infografía con el esquema de dosis de una vacuna"

| id_imagen | archivo | score | descripcion |
|---|---|---|---|
| 68 | corpus/imagenes/guia_08_esquema.png | 0.894 | Infografia de la lineamientos de vacunación para grupos de riesgo: linea de tiempo con los pasos 1) Diabetes - influenza |
| 67 | corpus/imagenes/guia_07_esquema.png | 0.890 | Infografia de la guía de vacunación: dengue con vacuna tetravalente tak-003: linea de tiempo con los pasos 1) Dosis 1 -  |
| 63 | corpus/imagenes/guia_03_esquema.png | 0.888 | Infografia de la guía de vacunación: influenza estacional: linea de tiempo con los pasos 1) Dosis anual - antes de abril |
| 61 | corpus/imagenes/guia_01_esquema.png | 0.876 | Infografia de la guía de vacunación: triple viral (srp): linea de tiempo con los pasos 1) Dosis 1 - 12 meses; 2) Dosis 2 |
| 66 | corpus/imagenes/guia_06_esquema.png | 0.874 | Infografia de la guía de vacunación: hepatitis a: linea de tiempo con los pasos 1) Dosis única - 12 meses. |


## 10. Hibrida: imagenes de dengue asociadas a documentos en espanol publicados en 2026, similares a "gráfica de casos de dengue por semana"

| id_imagen | documento | score | descripcion |
|---|---|---|---|
| 42 | Informe de brote de Dengue en La Dorada, 2026 | 0.349 | Grafica de barras horizontales con el porcentaje de casos que presentó cada síntoma en el brote de Dengue en L |
| 41 | Informe de brote de Dengue en La Dorada, 2026 | 0.344 | Curva epidémica en barras del brote de Dengue en La Dorada entre el 2 de febrero de 2026 y el 26 de abril de 2 |
| 46 | Informe de brote de Dengue en Palestina, 2026 | 0.343 | Grafica de barras horizontales con el porcentaje de casos que presentó cada síntoma en el brote de Dengue en P |
| 43 | Informe de brote de Dengue en Chinchiná, 2026 | 0.332 | Curva epidémica en barras del brote de Dengue en Chinchiná entre el 16 de febrero de 2026 y el 3 de mayo de 20 |
| 44 | Informe de brote de Dengue en Chinchiná, 2026 | 0.330 | Grafica de barras horizontales con el porcentaje de casos que presentó cada síntoma en el brote de Dengue en C |


## 11. Hibrida: fragmentos de informes de brote de dengue de 2026 similares a "medidas de control recomendadas durante el brote" (estrategia semantic)

| documento | chunk | score | fragmento |
|---|---|---|---|
| Informe de brote de Dengue en Palestina, 2026 | 1 | 0.870 | Informe de brote de Dengue en Palestina. Detección. El primer caso del brote inició síntomas el 2 de marzo de 2026 y fue notificad |
| Informe de brote de Dengue en La Dorada, 2026 | 1 | 0.869 | Informe de brote de Dengue en La Dorada. Detección. El primer caso del brote inició síntomas el 2 de febrero de 2026 y fue notific |
| Informe de brote de Dengue en Chinchiná, 2026 | 1 | 0.867 | Informe de brote de Dengue en Chinchiná. Detección. El primer caso del brote inició síntomas el 21 de febrero de 2026 y fue notifi |


## 12. Hibrida: imagenes de documentos en ingles publicados en 2025, similares a "measles weekly cases chart"

| id_imagen | documento | score | descripcion |
|---|---|---|---|
| 91 | Epidemiological update: measles in Caldas, Colombia (2025) | 0.407 | Grafica en ingles de los casos semanales de Sarampión reportados en Manizales, Villamaría entre el 1 de marzo  |
| 96 | Hepatitis A outbreak in Riosucio, Caldas (2025) | 0.369 | Grafica en ingles de los casos semanales de Hepatitis A reportados en Riosucio entre el 15 de agosto de 2025 y |
| 94 | Influenza season summary 2025: central Caldas | 0.347 | Grafica en ingles de los casos semanales de Influenza A reportados en Manizales, Villamaría, Neira, Chinchiná  |
| 97 | Yellow fever surveillance and vaccination in the Magdalena Medio, 2025 | 0.310 | Grafica en ingles de los casos semanales de Fiebre amarilla reportados en La Dorada, Victoria entre el 1 de ma |
| 98 | Chikungunya update: Supia, Caldas (2025) | 0.273 | Grafica en ingles de los casos semanales de Chikungunya reportados en Supía entre el 1 de junio de 2025 y el 3 |


## 13. Hibrida: reportes de campana de la triple viral similares a "eventos adversos por lote" (estrategia sentence-aware)

| documento | chunk | score | fragmento |
|---|---|---|---|
| Reporte de vacunación de rutina con triple viral, 2026 | 2 | 0.888 | Lotes utilizados y eventos adversos. Lote SRP-2026-01: 15 dosis; 1 personas (7 %) reportaron algún evento, principalmente dolor en |
| Reporte de la campaña de vacunación triple viral (SRP) 2025 en Manizales, Villamaría y Neira | 2 | 0.868 | Lotes utilizados y eventos adversos. Lote SRP-2025-02: 369 dosis; 54 personas (15 %) reportaron algún evento, principalmente fiebr |
| Reporte de la campaña de vacunación triple viral (SRP) 2025 en Manizales, Villamaría y Neira | 3 | 0.860 | Este lote, usado en Villamaría y Neira, acumuló una proporción de eventos mayor que el lote SRP-2025-02, sobre todo fiebre de seve |
| Reporte de vacunación de rutina con triple viral, 2026 | 1 | 0.826 | Reporte de vacunación de rutina con triple viral, 2026. Período. Del 12 de enero de 2026 al 30 de octubre de 2026. Dosis aplicadas |
| Reporte de la campaña de vacunación triple viral (SRP) 2025 en Manizales, Villamaría y Neira | 1 | 0.804 | Reporte de la campaña de vacunación triple viral (SRP) 2025 en Manizales, Villamaría y Neira. Período. Del 12 de mayo de 2025 al 3 |
