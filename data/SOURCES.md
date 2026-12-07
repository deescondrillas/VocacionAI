<!-- v0.1.0 | 2026-12-06 | Franco De Escondrillas Vázquez -->
# Fuentes y licencias de los datos

Ningún conjunto contiene datos de alumnos reales. Los archivos descargados se guardan en `data/raw/` (ignorado por git) y se regeneran con `scripts/`.

### Test de intereses (`data/interest_test.json`)
O*NET Mini Interest Profiler (30 reactivos, versión en español de Mi Próximo Paso). Los textos en español y la escala se tomaron **sin modificar** del cliente web oficial https://onetinterestprofiler.org/es/ (referencia: https://services.onetcenter.org/reference/mpp/ip/ip_questions_30). Licencia CC BY-ND 4.0 (https://www.onetcenter.org/license_tools.html): no se modifica el texto, incluso donde suena raro (reactivos 6 y 28).
Atribución: "This page includes information from the O*NET Career Exploration Tools by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA). Used under the CC BY-ND 4.0 license. O*NET® is a trademark of USDOL/ETA." Solo para exploración, nunca para seleccionar.
Puntuación: suma de los 5 reactivos de cada área (de 5 a 25). Es una decisión del proyecto, porque no se encontró una regla oficial publicada para el Mini-IP. El recomendador compara perfiles con similitud coseno, así que solo importa la forma relativa del perfil.

### Carreras del Tec (`data/careers.csv`)
44 programas de licenciatura en español (sin los 7 programas de "Exploración" ni los 15 programas en inglés "B.A./B.S./Bachelor", fuera del alcance del MVP; ver `EXCLUDE_ENGLISH_PROGRAMS` en `config.py`) tomados del índice de planes de estudio del Tec (https://sitios.itesm.mx/va/planes_de_estudio/2_1ES.htm, actualizado el 2025-08-20). El código CIP 2020 es el que publica el Tec en ese índice. Información pública, citada. Se regenera con `scripts/fetch_tec_careers.py`.

### Carrera → RIASEC (`data/careers_riasec.csv`)
Vector RIASEC (escala de 1 a 7) promedio de las ocupaciones O*NET ligadas a cada CIP, con el crosswalk CIP 2020 → SOC 2018 de NCES (https://nces.ed.gov/ipeds/cipcode/Files/CIP2020_SOC2018_Crosswalk.xlsx) y el archivo de intereses (escala OI) de O*NET 31.0 (https://www.onetcenter.org/database.html). Licencia CC BY 4.0; atribución a USDOL/ETA. Se excluyen los profesores postsecundarios (SOC 25-1), porque sesgan todo hacia S. Si un CIP no tiene ocupaciones se usa la familia de 4 dígitos; si tampoco, la carrera queda sin vector. INA usa un CIP propio del proyecto (14.1801), porque el 14.3101 del Tec no existe en CIP 2020, y LAD usa 50.0102 (Digital Arts), porque su 50.9999 del Tec no tiene ocupaciones ligadas; la columna `cip_usado` muestra el CIP aplicado. Se regenera con `scripts/fetch_onet.py` y `scripts/build_careers_riasec.py`.

### Competencias del Tec (`data/tec_competencies.json`)
**Transversales:** 7 competencias y 20 subcompetencias (SEG0100–SEG0702), con niveles A, B y C, tomadas de `DB_CompetenciasTransversales.pdf`, Anexos 1 y 2 (versión aprobada el 10 de enero de 2019).
**Disciplinares:** las de ITC, LED y LDI (Plan 2026) se copiaron de SAMP ("Mostrar competencias" → descripción): https://samp.itesm.mx/Programas/VistaPrograma?clave=ITC26 (y LED26, LDI26). Se consultaron el 2026-12-06 con Claude en Chrome.
El texto es literal (información institucional pública). El campo `area` distingue las disciplinares de las de Educación General.

### Habilidades de prepa (`data/skills.json`)
Nodos académicos ligados a los programas de estudio del Marco Curricular Común de la EMS, Modelo Educativo 2025 (SEP), publicados en https://dgb.sep.gob.mx/informacion-para-docentes/programas-de-estudio (carpeta `data/raw/mccems/`): `https://dgb.sep.gob.mx/storage/recursos/2025/09/` + `C1rup2PyU9-MCC_PENSAMIENTO-MATEMATICO.pdf`, `JZmc8tVhnJ-MCC_LENGUA-Y-COMUNICACION.pdf`, `dXnau4DE8W-MCC_INGLES.pdf`, `Funa9XEQmp-MCC_CULTURA-DIGITAL.pdf`, `7U6gjAhlX6-MCC_CIENCIAS-NATURALES.pdf`, `Pd0FKeX8a2-MCC_CIENCIAS-SOCIALES.pdf`, `9wAH58IzrO-MCC_PENSAMIENTO-FILOSOFICO.pdf` y `H4sa0TNb65-MCC_CONCIENCIA-HISTORICA.pdf`. Las descripciones son paráfrasis y la columna `fuente` cita semestre y propósito formativo; sin licencia abierta explícita (la SEP permite su reproducción sin fines de lucro y sin alterar el contenido), así que no se copia texto. Temario del EXANI-II como complemento. Estos programas reemplazan las "progresiones" de 2024.
No verificado: el PDF `Progresiones_del_MCCEMS_2024_final.pdf` de educacionmediasuperior.sep.gob.mx responde 404 (por curl y por navegador), así que no se contrastó la numeración 2024; las competencias formativas de PrepaTec solo se confirmaron por nombre en https://tec.mx/es/prepatec (sin definiciones); y las marcas "propuesta del proyecto" y "SIN BASE MCCEMS" (CIE-05 circuitos, ING-03 B2) son decisiones de curaduría pendientes de revisión.

### Competencias disciplinares de todas las carreras
- Fuente: SAMP, planes de estudio del Tec (opción "Mostrar competencias"), consultado el 2026-12-06. Índice de planes: https://sitios.itesm.mx/va/planes_de_estudio/2_1ES.htm
- Patrón de URL del plan: `https://samp.itesm.mx/Programas/VistaPrograma?clave=<CLAVE><AA>&modoVista=Default&idioma=ES&cols=0` (AA = año del plan, 26 en las carreras en español). Detalle de cada competencia: `https://samp.itesm.mx/Competencias/VistaPreliminarCompetencia?clave=<codigo>&lang=ES`.
- Se recopilaron las 56 carreras del índice y el 2026-12-07 se integraron en `data/tec_competencies.json` (`disciplinares`) las 44 carreras en español que usa el proyecto; las 15 en inglés se descartaron. Texto de nombre, descripción y área tomado tal cual del sitio.
- Solo ITC, LED y LDI tienen habilidades etiquetadas en `data/skills.json` (ruta completa); las demás muestran sus competencias pero aún no tienen ruta propia.
- Ojo con las claves de dos letras (IC, IE, IM, IQ, LC, MC, MO): en el índice llevan un espacio, `clave=IC%2026`, y sin él SAMP responde "No disponible".
- SAMP devuelve HTTP 400 "Request Too Long" después de unas 60 cargas seguidas porque se acumulan cookies; hay que borrar las cookies del dominio para seguir.
