# Revisión sistemática de LLM y RAG en el mantenimiento y evolución de software

El [PDF del artículo](Revision_sistematica_LLM_RAG.pdf) presenta una síntesis de 147 estudios. La [matriz fuente](https://docs.google.com/spreadsheets/d/1MujWTOGYJGM0f0hAQaUJsE9zlCNbYcQ5dofeS-j2wYk/edit?gid=1413371975#gid=1413371975) contiene 294 fichas al corte del 2 de diciembre de 2026.

| Decisión en el análisis | Fichas |
|---|---:|
| Inclusiones históricas retenidas | 122 |
| Inclusiones complementarias verificadas en texto completo | 25 |
| Excluidas tras revisar las inclusiones históricas | 4 |
| Excluidas en la identificación complementaria | 4 |
| Preseleccionadas sin dictamen al corte | 27 |
| Pendientes de elegibilidad | 112 |

Las 147 inclusiones constituyen el denominador de las gráficas. El cribado original contiene 484 entradas y conserva 126 inclusiones originales. El dictamen revisado se registra aparte para que los conteos históricos puedan reproducirse.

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

La segunda llamada reconstruye las fichas analíticas, las decisiones y el resumen de selección. La tercera exporta figuras, cifras, catálogo y tablas desde esos datos y los contrastes cotejados. Puede ejecutar `generar_figuras.py` directamente con los CSV del repositorio.

## Datos de respaldo

| Archivo | Contenido |
|---|---|
| [estudios.csv](datos/estudios.csv) | Las 294 fichas con título original y edición, estado original, decisión analítica y localizadores. |
| [decisiones.csv](datos/decisiones.csv) | Las decisiones y motivos del cribado original. |
| [resoluciones_elegibilidad.csv](datos/resoluciones_elegibilidad.csv) | Revisión de cuatro inclusiones históricas y de dos candidatos de la ampliación, con su criterio, motivo y fuente. |
| [verificacion_primaria.csv](datos/verificacion_primaria.csv) | Método, evaluación, fuente y edición de las 25 inclusiones complementarias. |
| [extraccion_primaria.csv](datos/extraccion_primaria.csv) | Campos cotejados en textos de origen. Un valor vacío no sustituye la clasificación derivada de la ficha. |
| [evaluacion_reporte.csv](datos/evaluacion_reporte.csv) | Modelo, benchmarks, entornos, modos de validación y puntuaciones con sus localizadores. |
| [revision_tareas.csv](datos/revision_tareas.csv) y [codificacion_tecnicas.csv](datos/codificacion_tecnicas.csv) | Clasificación histórica y respaldo de casos ambiguos. Las incorporaciones se registran en la verificación primaria. |
| [contrastes.csv](datos/contrastes.csv) | Comparaciones con unidad, condiciones y localizador en la fuente primaria. |
| [cadenas_busqueda.txt](datos/cadenas_busqueda.txt) | Cadenas históricas conservadas por el equipo. |
| [seleccion.json](datos/seleccion.json) y [recuentos.json](datos/recuentos.json) | Selección, procedencia consignada, comprobación léxica retrospectiva y conteos de resultados. |

La tarea principal toma primero la evidencia primaria. Para los casos históricos, se usan fichas revisadas y reglas de título o contexto. La columna `regla_tarea` informa el origen. Una ficha puede tener varias señales de recuperación, benchmarks o modos de validación. La mención de un benchmark es independiente de la indicación de entorno público.

La rúbrica usa 0 para ausencia de evidencia extraída, 1 para mención parcial y 2 para dato explícito. El estado por criterio distingue la falta de información extraída de condiciones documentadas como «no reportado» y «no aplica». El subconjunto de sensibilidad requiere al menos seis puntos y un comparador parcial o explícito. La puntuación describe documentación.
