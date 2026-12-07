<!-- v0.3.1 | 2026-12-07 | Franco De Escondrillas Vázquez -->
# Fuentes y licencias de los datos

### Test de intereses (`data/interest_test.json`)
O*NET Mini Interest Profiler (30 reactivos, versión en español de Mi Próximo Paso), tomado sin modificar de https://onetinterestprofiler.org/es/. Licencia [CC BY-ND 4.0](https://www.onetcenter.org/license_tools.html).
"Esta página incluye información de O*NET Career Exploration Tools, de la U.S. Department of Labor, Employment and Training Administration (USDOL/ETA). La información se utiliza bajo la licencia CC BY-ND 4.0. O*NET® es una marca registrada de USDOL/ETA."
Solo para exploración, nunca para seleccionar. La puntuación (suma por área, de 5 a 25) es decisión del proyecto.

### Carreras del Tec (`data/careers.csv`)
44 programas de licenciatura en español tomados del índice de planes de estudio del Tec (https://sitios.itesm.mx/va/planes_de_estudio/2_1ES.htm, actualizado el 2025-08-20). El código CIP 2020 es el que publica el Tec en ese índice. Información pública, citada.

### Carrera → RIASEC (columnas `R` a `C`, `n_ocupaciones` y `cip_usado` de `data/careers.csv`)
Promedio de los intereses (escala 1 a 7) de las ocupaciones ligadas a cada CIP, sin profesores postsecundarios (SOC 25-1). Fuentes: [crosswalk CIP 2020 → SOC 2018](https://nces.ed.gov/ipeds/cipcode/Files/CIP2020_SOC2018_Crosswalk.xlsx) (NCES) y [O*NET 31.0](https://www.onetcenter.org/database.html) (USDOL/ETA, CC BY 4.0).
INA y LAD usan un CIP asignado por el proyecto; la columna `cip_usado` muestra el aplicado.

### Competencias del Tec (`data/tec_competencies.json`)
**Transversales:** 7 competencias y 20 subcompetencias (SEG0100–SEG0702), con niveles A, B y C, tomadas de [https://www.researchgate.net/](https://www.researchgate.net/profile/Norma-Tapia-Gardner/publication/348635250_Competencias_transversales_Una_vision_desde_el_modelo_educativo_TEC21/links/64cd396740a524707b958d54/Competencias-transversales-Una-vision-desde-el-modelo-educativo-TEC21.pdf).  
**Disciplinares:** las de ITC, LED y LDI (Plan 2026) se copiaron de SAMP ("Mostrar competencias" → descripción): https://samp.itesm.mx/Programas/VistaPrograma?clave=ITC26

### Habilidades de prepa (`data/skills.json`)
Basadas en los [programas de estudio del MCCEMS 2025](https://dgb.sep.gob.mx/informacion-para-docentes/programas-de-estudio) (SEP), con el temario del EXANI-II como complemento. Las descripciones son paráfrasis; la columna `fuente` cita semestre y propósito formativo.
Pendiente de revisión: las marcas "propuesta del proyecto" y "SIN BASE MCCEMS".

### Competencias disciplinares de todas las carreras
Texto tomado tal cual de SAMP ("Mostrar competencias"), a partir del [índice de planes de estudio del Tec](https://sitios.itesm.mx/va/planes_de_estudio/2_1ES.htm), consultado el 2026-12-06. Cubre las 44 carreras en español; solo ITC, LED y LDI tienen ruta de habilidades.
