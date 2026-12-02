# Revisión sistemática de LLM y RAG en el mantenimiento y evolución de software

El [PDF del artículo](Revision_sistematica_LLM_RAG.pdf) sintetiza **322 estudios**. Cada estudio incluido tiene una referencia bibliográfica y un identificador de catálogo. La [matriz fuente](https://docs.google.com/spreadsheets/d/1MujWTOGYJGM0f0hAQaUJsE9zlCNbYcQ5dofeS-j2wYk/edit?gid=1413371975#gid=1413371975) aportó 294 fichas al corte del 2 de diciembre de 2026.

| Procedencia de los estudios incluidos | Estudios |
|---|---:|
| Inclusiones históricas retenidas | 122 |
| Incorporaciones verificadas en la versión anterior | 25 |
| Incorporaciones tras revisar las 139 fichas de la matriz | 87 |
| Incorporaciones de la búsqueda adicional | 88 |
| **Total** | **322** |

De las 139 fichas revisadas, 43 se excluyeron y 9 quedaron pendientes de verificación en texto completo. La búsqueda adicional priorizó 322 candidatos. Además de las inclusiones, quedó un registro de 12 candidatos de reserva y 222 sin decisión de elegibilidad al corte. La búsqueda se cerró al alcanzar el tamaño previsto. Las cinco figuras y las tablas de resultados usan el corpus incluido. El cribado original conserva sus 484 registros y 126 inclusiones de origen.

## Compilación

En Overleaf, seleccione pdfLaTeX y establezca `manuscrito.tex` como archivo principal. En una instalación local de LaTeX:

```sh
latexmk -pdf -interaction=nonstopmode manuscrito.tex
```

El repositorio incluye las cinco figuras vectoriales, las tablas generadas y los archivos de cifras requeridos para compilar.

## Reproducción del análisis

Descargue la matriz fuente como XLSX. Con la exportación del corte:

```sh
python -m pip install -r requirements.txt
python preparar_datos.py ruta/a/matriz.xlsx
python generar_figuras.py
```

El primer script reconstruye las fichas analíticas, las decisiones y el resumen de selección con los dictámenes complementarios versionados. El segundo exporta las figuras, las cifras, el catálogo, las tablas y las entradas bibliográficas vinculadas a los estudios. Puede ejecutar `generar_figuras.py` directamente con los CSV del repositorio.

## Datos de respaldo

| Archivo | Contenido |
|---|---|
| [estudios.csv](datos/estudios.csv) | Las 382 fichas del registro analítico con título, edición, decisión y localizadores. |
| [cribado_complementario.csv](datos/cribado_complementario.csv) | Dictamen de las 139 fichas revisadas y evidencia de las 88 incorporaciones de la nueva búsqueda. |
| [busqueda_adicional.csv](datos/busqueda_adicional.csv) | Consultas de origen, ediciones localizadas y estado de los candidatos priorizados. |
| [referencias_estudios.csv](datos/referencias_estudios.csv) | Correspondencia entre los 322 estudios incluidos y sus claves BibTeX. |
| [decisiones.csv](datos/decisiones.csv) | Las decisiones y motivos del cribado original. |
| [resoluciones_elegibilidad.csv](datos/resoluciones_elegibilidad.csv) | Revisión de cuatro inclusiones históricas y de dos candidatos de la ampliación, con su criterio, motivo y fuente. |
| [verificacion_primaria.csv](datos/verificacion_primaria.csv) | Método, evaluación, fuente y edición de las 25 inclusiones complementarias. |
| [extraccion_primaria.csv](datos/extraccion_primaria.csv) | Campos cotejados en textos de origen. Un valor vacío no sustituye la clasificación derivada de la ficha. |
| [evaluacion_reporte.csv](datos/evaluacion_reporte.csv) | Modelo, benchmarks, entornos, modos de validación y puntuaciones con sus localizadores. |
| [revision_tareas.csv](datos/revision_tareas.csv) y [codificacion_tecnicas.csv](datos/codificacion_tecnicas.csv) | Clasificación histórica y respaldo de casos ambiguos. Las incorporaciones se registran en la verificación primaria y en el cribado complementario. |
| [contrastes.csv](datos/contrastes.csv) | Comparaciones con unidad, condiciones y localizador en la fuente primaria. |
| [cadenas_busqueda.txt](datos/cadenas_busqueda.txt) | Cadenas históricas, consultas de la ampliación y cantidades recuperadas por consulta. |
| [seleccion.json](datos/seleccion.json) y [recuentos.json](datos/recuentos.json) | Selección, procedencia consignada, comprobación léxica retrospectiva y conteos de resultados. |

La tarea principal toma primero la evidencia primaria. Para los casos históricos, se usan fichas revisadas y reglas de título o contexto. La columna `regla_tarea` informa el origen. Una ficha puede tener varias señales de recuperación, benchmarks o modos de validación. La mención de un benchmark es independiente de la indicación de entorno público.

La rúbrica usa 0 para ausencia de evidencia extraída, 1 para mención parcial y 2 para dato explícito. El estado por criterio distingue la falta de información extraída de condiciones documentadas como «no reportado» y «no aplica». El subconjunto de sensibilidad requiere al menos seis puntos y un comparador parcial o explícito. La puntuación describe documentación.
