# Revisión sistemática sobre LLM y RAG en mantenimiento de software

El [manuscrito compilado](Revision_sistematica_LLM_RAG.pdf) sintetiza 145 estudios. La [matriz fuente](https://docs.google.com/spreadsheets/d/1MujWTOGYJGM0f0hAQaUJsE9zlCNbYcQ5dofeS-j2wYk/edit?gid=1413371975#gid=1413371975) contiene 294 registros al 2 de diciembre de 2026.

| Estado analítico | Registros |
|---|---:|
| Inclusiones históricas conservadas | 126 |
| Nuevas inclusiones verificadas contra fuentes primarias | 19 |
| Preselecciones con revisión por completar | 33 |
| Pendientes de elegibilidad | 112 |
| Indicios de no elegibilidad | 2 |
| Exclusiones consignadas | 2 |

Las primeras dos filas forman el denominador de los análisis técnicos. El diagrama conserva el cribado histórico de 484 registros y distingue las 168 fichas añadidas. Las fases históricas cuyos conteos se desconocen se declaran en el artículo y en el checklist.

## Compilación

En Overleaf, seleccione pdfLaTeX y establezca **manuscrito.tex** como archivo principal. Localmente, ejecute:

    latexmk -pdf -interaction=nonstopmode manuscrito.tex

También puede ejecutar pdfLaTeX, BibTeX y dos pasadas adicionales de pdfLaTeX. El proyecto incluye las siete figuras vectoriales, las tablas generadas y los archivos de cifras que necesita para compilar.

## Reproducción del análisis

    python -m pip install -r requirements.txt
    python generar_figuras.py

Para regenerar los CSV a partir de la matriz, descargue el archivo como XLSX y ejecute:

    python preparar_datos.py ruta/a/matriz.xlsx
    python generar_figuras.py

## Datos y diccionario

| Archivo | Contenido |
|---|---|
| [estudios.csv](datos/estudios.csv) | Catálogo e identificadores de todas las fichas, fuente, estado original, decisión analítica, edición usada, tarea y familia. |
| [decisiones.csv](datos/decisiones.csv) | Fuente, fila, decisión y motivo del cribado original. |
| [verificacion_primaria.csv](datos/verificacion_primaria.csv) | Año y edición comprobados, sección o tabla, enlace al texto y justificación de cada incorporación. |
| [revision_tareas.csv](datos/revision_tareas.csv) | Categorías revisadas en fichas históricas y celdas que las respaldan. |
| [codificacion_tecnicas.csv](datos/codificacion_tecnicas.csv) | Etiquetas históricas que se conservaron. Las etiquetas de las incorporaciones se guardan en el archivo de verificación. |
| [evaluacion_reporte.csv](datos/evaluacion_reporte.csv) | Modelo registrado, benchmarks, señales de entorno, seis puntuaciones y localizadores en la matriz o texto. |
| [contrastes.csv](datos/contrastes.csv) | Valores cotejados por estudio, unidad, comparador, intervención, condiciones y localizador primario. |
| [cadenas_busqueda.txt](datos/cadenas_busqueda.txt) | Cadenas históricas conservadas por el equipo. |
| [seleccion.json](datos/seleccion.json) y [recuentos.json](datos/recuentos.json) | Conteos de selección, prueba de títulos, características, calidad y sensibilidad. |

La tarea se toma de la verificación, la revisión de fichas ambiguas, una regla de título o el contexto consignado, siguiendo esa prioridad. La columna **regla_tarea** conserva el origen. Las familias de recuperación y condiciones de evaluación son etiquetas múltiples. El campo **sin asignar** en las figuras indica insuficiencia de evidencia para clasificar la familia.

Para la rúbrica, 0 significa dato ausente en los campos analizados, 1 mención parcial y 2 detalle explícito según las reglas del apéndice C. El máximo es 12. El análisis de sensibilidad usa fichas con seis puntos o más y algún comparador identificado. Las puntuaciones describen el reporte disponible y el campo **respaldo_matriz** permite volver a la información extraída.
