# Revisión sistemática sobre LLM y RAG en mantenimiento y evolución de software

## Compilación

Abra el proyecto en Overleaf, seleccione pdfLaTeX y establezca **manuscrito.tex** como archivo principal. En un equipo con TeX Live o MiKTeX, ejecute:

    latexmk -pdf -interaction=nonstopmode manuscrito.tex

También puede usar pdfLaTeX, BibTeX y dos pasadas adicionales de pdfLaTeX. Las figuras vectoriales están incluidas en la carpeta figuras. La compilación del artículo utiliza esas figuras directamente.

## Material suplementario

| Archivo | Contenido |
|---|---|
| datos/estudios.csv | Catálogo de los 126 estudios y variables analizadas. Incluye las filas de origen, el contexto registrado y los indicadores por familia de recuperación. |
| datos/decisiones.csv | 484 decisiones y motivos registrados por fuente. Los registros incluidos enlazan con el catálogo por identificador. |
| datos/codificacion_tecnicas.csv | Identificadores numéricos asignados a cada familia. Un mismo estudio puede aparecer en varias familias. |
| datos/cadenas_busqueda.txt | Estrategias por fuente tal como se documentaron en el planteamiento del equipo. |
| datos/recuentos.json | Totales y cruces que respaldan el manuscrito. |
| preparar_datos.py | Reconcilia títulos e identificadores y reconstruye los CSV desde la exportación XLSX de la matriz del equipo. |
| generar_figuras.py | Genera las figuras y los recuentos a partir de los CSV. |

Las fuentes de procedencia son la [matriz del equipo](https://docs.google.com/spreadsheets/d/1MujWTOGYJGM0f0hAQaUJsE9zlCNbYcQ5dofeS-j2wYk/edit), el [avance de introducción y resumen](https://docs.google.com/document/d/1pdPzAuLIGS_qTcIhR8rA6bbU7wA3lYyxuj1qY1KRPBg/edit), el [planteamiento metodológico](https://docs.google.com/document/d/1TIsCCJRkIKj-JEoRF6RPwjTcnldtihlKx-wY2dyTZRg/edit) y el [documento PICO](https://docs.google.com/document/d/1CL46HWdm3B7BZD0VBduS0nQWcUaCM7zb59FeEG7SENg/edit). Las citas académicas están en referencias.bib.

## Regeneración de los resultados

    python -m pip install -r requirements.txt
    python generar_figuras.py

Para reconstruir los CSV desde la exportación actual de la hoja, ejecute:

    python preparar_datos.py ruta/al/archivo.xlsx

### Criterios de codificación

La Hoja 4 aporta año, tipo de publicación, contexto principal y tipo de evidencia. Los campos AK (Arquitectura / Tecnología) y X (Recuperación) de la hoja [2] aportan las evidencias de clasificación técnica. Cada asignación se consulta mediante el ID y la fila de extracción de estudios.csv. Los indicadores con valor 0 representan familias sin asignación en la ficha. Los campos de disponibilidad reflejan el contenido registrado. La prueba de sensibilidad usa las tres categorías de evidencia empírica o evaluada, como subconjunto analítico de 122 fichas.

| Familia | Regla aplicada |
|---|---|
| Léxica | Se selecciona con términos, identificadores o un método léxico explícito. Las palabras clave usadas solo para formular la consulta no bastan por sí solas. |
| Semántica o vectorial | Una representación vectorial o similitud semántica interviene en la recuperación del contexto. |
| Estructural | Se selecciona o navega por relaciones del software, estructura sintáctica o señales de ejecución. Representar el código en un grafo o usar AST para trocearlo es insuficiente por sí solo. |
| Híbrida | La ficha documenta la combinación de criterios en la recuperación. Dos recuperadores evaluados por separado conservan sus etiquetas individuales. |
| Sin asignar | La ficha no ofrece evidencia suficiente para aplicar cualquiera de las cuatro familias. |

Los porcentajes generales utilizan los 126 estudios incluidos. Los conteos de familias pueden superponerse. La Figura 1 conserva la decisión global por registro porque la matriz no desglosa cada etapa PRISMA.
