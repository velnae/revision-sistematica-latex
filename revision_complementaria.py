"""Incorpora decisiones con evidencia de la ampliación sin modificar el cribado histórico."""
from collections import Counter
import csv

BIBLIOGRAPHIC_UPDATES = {
    "ART-091": ("PMLR:v267/sohrabizadeh25a", "https://proceedings.mlr.press/v267/sohrabizadeh25a.html"),
    "ART-095": ("", "https://ejournal.seaninstitute.or.id/index.php/esaprom/article/view/8886"),
}


def apply_review(data, studies, report):
    path = data / "cribado_complementario.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    by_id = {row["id"]: row for row in studies}
    reviewed = set()
    for record in rows:
        study_id = record["id"]
        if study_id in reviewed:
            raise ValueError(f"Más de un dictamen para {study_id}")
        reviewed.add(study_id)
        if record["origen"] == "Matriz previa":
            study = by_id[study_id]
            if study["estado_analisis"] not in ("Pendiente", "Preseleccionado"):
                raise ValueError(f"Dictamen incompatible con el estado original de {study_id}")
        elif record["origen"] == "Búsqueda adicional" and study_id not in by_id:
            study = dict.fromkeys(studies[0], "")
            study.update({
                "id": study_id, "titulo_matriz": record["titulo"],
                "anio_matriz": record["anio"], "tipo_matriz": record["tipo_documento"],
                "identificador_matriz": record["identificador"], "url_matriz": record["fuente"],
                "estado_matriz": "Identificado en la búsqueda adicional",
                "fuente": record["indice"], "tipo_evidencia": "Estudio primario",
            })
            studies.append(study)
            by_id[study_id] = study
        else:
            raise ValueError(f"Origen o identificador incompatible: {study_id}")
        study.update({
            "estado_analisis": record["dictamen"],
            "motivo": record["criterio"],
            "justificacion_analitica": record["evidencia"],
            "fuente_decision": record["fuente"],
            "localizador_primario": record["localizador"],
            "acceso_registrado": record["acceso"],
        })
        if record["dictamen"] != "Verificado en fuente primaria":
            continue
        if record["acceso"] != "Texto completo" or not all(record[f] for f in ("autores", "identificador", "tarea", "fuente", "localizador")):
            raise ValueError(f"Falta respaldo primario o bibliográfico en {study_id}")
        from preparar_datos import FAMILIES, TASKS, VALIDATION, RUBRIC, BENCHMARKS, SOURCES
        import re
        techniques = set(record["tecnicas"].split("|"))
        if record["tarea"] not in TASKS or not techniques <= set(FAMILIES):
            raise ValueError(f"Clasificación desconocida en {study_id}")
        evidence = record["evidencia"]
        study.update({
            "titulo": record["titulo"], "autores": record["autores"],
            "publicacion": record["publicacion"] or study["publicacion"],
            "anio": int(record["anio"]), "tipo_documento": record["tipo_documento"],
            "identificador_edicion": record["identificador"], "url_texto": record["fuente"],
            "tarea": record["tarea"], "regla_tarea": "verificación primaria complementaria",
            **{family: int(family in techniques) for family in FAMILIES},
        })
        benchmarks = [name for name, pattern in BENCHMARKS.items() if re.search(pattern, evidence, re.I)]
        if not any(name.startswith("SWE-bench") for name in benchmarks) and re.search(r"SWE-bench\b", evidence, re.I):
            benchmarks.append("SWE-bench sin variante")
        reported = {
            "modelo": 1 if re.search(r"GPT-|DeepSeek|Claude|Llama", evidence, re.I) else 0,
            "benchmark": 2 if benchmarks else 1,
            "recuperador": 2,
            "comparador": int(bool(re.search(r"compar[ae]|contrasta", evidence, re.I))),
            "validacion": 2 if re.search(r"compilaci[oó]n|ejecuci[oó]n|revisi[oó]n (?:humana|experta)|pruebas A/B|fail-to-pass", evidence, re.I) else 1,
            "artefactos": 0,
        }
        validation_evidence = {
            "ejecucion": r"con (?:ejecuci[oó]n|pruebas)|compilaci[oó]n|mediante (?:pruebas|ejecuci[oó]n)|fail-to-pass",
            "referencia": r"exact match|coincidencia|similitud de edici[oó]n|rouge|codebleu",
            "humana": r"revisi[oó]n (?:humana|experta)|evaluaci[oó]n humana|pruebas A/B",
        }
        matched_models = re.findall(r"\b(?:GPT-[\w.]+|DeepSeek(?:-[\w.]+)?|Claude(?:-[\w.]+)?|(?:Code )?Llama)\b", evidence, re.I)
        report.append({
            "id": study_id, "modelo_registrado": "|".join(dict.fromkeys(matched_models)),
            "benchmarks": "|".join(benchmarks),
            "fuentes_contexto_mencionadas": "|".join(tag for tag, pattern in SOURCES.items() if re.search(pattern, evidence, re.I)),
            "entorno_publico": int(bool(re.search(r"open source|repositorios? abiertos?|conjunto p[uú]blico", evidence, re.I))),
            "entorno_industrial": int(bool(re.search(r"industrial|repositorios? privados?|Google", evidence, re.I))),
            "evaluacion_humana": int(bool(re.search(validation_evidence["humana"], evidence, re.I))),
            "mencion_costo_tiempo_tokens": int(bool(re.search(r"costo|latencia|presupuesto|tiempo de ejecuci[oó]n|consumo de tokens", evidence, re.I))),
            **{f"validacion_{v}": int(bool(re.search(validation_evidence[v], evidence, re.I))) for v in VALIDATION},
            **reported,
            **{f"estado_{k}": ("sin_dato_extraido", "mencion_parcial", "explicito")[reported[k]] for k in RUBRIC},
            "suma_calidad": sum(reported.values()),
            "respaldo_matriz": f"[3]!R{study['fila_sintesis']}:W{study['fila_sintesis']}" if study["fila_sintesis"] else "",
            "respaldo_primario": record["localizador"], "url_respaldo_primario": record["fuente"],
        })
    seen_titles, seen_ids = set(), set()
    from preparar_datos import key, identifier
    included = [s for s in studies if s["estado_analisis"] in ("Incluido histórico", "Verificado en fuente primaria")]
    for study in included:
        if study["id"] == "ART-110":
            study["autores"] = study["autores"].replace("吴丽", "Wu, Li")
        if study["id"] in BIBLIOGRAPHIC_UPDATES:
            doi, url = BIBLIOGRAPHIC_UPDATES[study["id"]]
            study["identificador_edicion"] = doi
            study["url_matriz"] = url
        title = key(study["titulo"])
        doc_id = identifier(study["identificador_edicion"])
        if title in seen_titles or (doc_id and doc_id in seen_ids):
            raise ValueError(f"Posible duplicado incluido: {study['id']} {study['titulo']}")
        seen_titles.add(title)
        if doc_id:
            seen_ids.add(doc_id)
    return rows


def review_counts(rows):
    return {
        origin: dict(Counter(r["dictamen"] for r in rows if r["origen"] == origin))
        for origin in ("Matriz previa", "Búsqueda adicional")
    }
