"""Concilia una exportación XLSX de la revisión y prepara tablas auditables."""
import argparse
from collections import Counter, defaultdict
import csv
import html
import json
from pathlib import Path
import re
import unicodedata

from openpyxl import load_workbook

from revision_complementaria import apply_review, review_counts

DATA = Path(__file__).resolve().parent / "datos"
FAMILIES = ("lexica", "semantica", "estructural", "hibrida")
MAIN = ("Incluido histórico", "Verificado en fuente primaria")
HISTORICAL_REVIEW = "Excluido tras revisión histórica"
VALIDATION = ("ejecucion", "referencia", "humana")
RUBRIC = ("modelo", "benchmark", "recuperador", "comparador", "validacion", "artefactos")
TASKS = ("Reparación", "Localización de fallos", "Autocompletado", "Refactorización y migración",
         "Pruebas", "Revisión y calidad", "Comprensión y documentación",
         "Incidencias y requisitos", "Seguridad defensiva", "Asistencia técnica", "Configuración y observabilidad",
         "Implementación en repositorios", "Otros / indeterminado")
BENCHMARKS = {
    "SWE-bench Lite": r"(?<![a-z])swe[\s-]*bench[\s-]+lite\b",
    "SWE-bench Verified": r"(?<![a-z])swe[\s-]*bench[\s-]+verified\b",
    "SWT-bench Lite": r"swt[\s-]*bench[\s-]+lite\b",
    "CrossCodeLongEval": r"cross[\s-]*code[\s-]*long[\s-]*eval\b",
    "CoderEval": r"\bcoder[\s-]*eval\b",
    "RepoExec": r"\brepo[\s-]*exec\b",
    "Defects4J": r"defects[\s-]*4[\s-]*j\b",
    "HumanEvalFix": r"humaneval[\s-]*fix\b",
    "CrossCodeEval": r"cross[\s-]*code[\s-]*eval\b",
    "RepoEval": r"\brepo[\s-]*eval\b",
    "RepoBench": r"\brepo[\s-]*bench\b",
    "BugsInPy": r"\bbugs[\s-]*in[\s-]*py\b",
    "RepoBugs": r"\brepobugs\b",
    "ReccEval": r"\brecceval\b",
    "Loc-Bench": r"\bloc[\s-]*bench\b",
    "CodeXGLUE": r"code[\s-]*x[\s-]*glue\b",
    "TFix": r"\btfix\b",
    "Vul4J": r"\bvul4j\b",
    "CodAgentBench": r"\bcode?agentbench\b",
}
MISSING = r"^(?:nd\b|no (?:aplica|verificad|informad|especificad|reportad|disponible)|sin dato|celda vac)"
SOURCES = {
    "codigo": r"repositori|archivos? de c[oó]digo|file-level|source code|c[oó]digo fuente",
    "historial": r"bug[\s-]*fix|hist[oó]ri|historial|commits?|parches previos|pull requests?",
    "documentacion": r"documentaci[oó]n|documentation|guidelines|manual(?:es)? t[eé]cnico",
    "incidencias": r"\bissues?\b|\bincidencias?\b|bug reports?|reportes? de error",
    "pruebas": r"casos? de pruebas?|test cases?|pruebas? unitarias?|unit tests?",
}


def clean(value):
    return " ".join(html.unescape(str(value if value is not None else "")).split())


def key(value):
    text = unicodedata.normalize("NFKD", clean(value)).casefold()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def identifier(value):
    v = clean(value).casefold().removeprefix("https://doi.org/")
    m = re.search(r"arxiv[.:/\s]+(\d{4}\.\d{4,5})(?:v\d+)?", v)
    return f"arxiv:{m[1]}" if m else v


def present(value):
    return bool(value and not re.search(MISSING, value, re.I))


def partly(value):
    return bool(re.search(r"por verificar|no especificad|sin (?:detalle|identifica)|no identificad|no se (?:indica|especifica)|pendiente", value, re.I))


def cells(sheet, first, title_column):
    for line, row in enumerate(sheet.values, 1):
        if line >= first and clean(row[title_column]):
            yield line, tuple(clean(v) for v in row)


def load_csv(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(name, rows):
    if not rows:
        raise ValueError(f"Conjunto vacío: {name}")
    with (DATA / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def task(title, context):
    name = key(title)
    tests = (
        (r"fault localization|bug locali[sz]ation|code locali[sz]ation|issue locali[sz]ation", TASKS[1]),
        (r"code completion|method body completion|type inference", TASKS[2]),
        (r"refactor|migration|code translation|model evolution|moderniz", TASKS[3]),
        (r"test case|test generation|test migration|mutation generation|bug reproduction|reproducing", TASKS[4]),
        (r"code review|review comment|code smell|technical debt|code quality", TASKS[5]),
        (r"document|summar|code understand|code comprehension", TASKS[6]),
        (r"requirement|traceability|issue specification|triage", TASKS[7]),
        (r"vulnerab|security|infrastructure as code security|smart contract", TASKS[8]),
        (r"repair|patch generation|bug fix|debug|issue resolution", TASKS[0]),
    )
    for pattern, label in tests:
        if re.search(pattern, name):
            return label, "título"
    fallbacks = (
        ("refactor", TASKS[3]), ("pruebas", TASKS[4]), ("calidad", TASKS[5]),
        ("documentaci", TASKS[6]), ("requisitos", TASKS[7]), ("seguridad", TASKS[8]),
    )
    for pattern, label in fallbacks:
        if pattern in context.casefold():
            return label, "contexto registrado"
    return TASKS[-1], "indeterminado"


def rubric(model, dataset, method, evaluation, engines, benchmarks):
    implementation = f"{method} {evaluation}"
    model_score = 0 if not present(model) else 1 if partly(model) else 2 if re.search(
        r"(?:gpt|claude|qwen|llama|deepseek|mistral|gemini|codestral|code[- ]?t5|codet5|starcoder|codellama|codegen|codebert|palm|phi|qwen)[\w .:-]{0,20}(?:\d|base|small|turbo|sonnet)", model, re.I
    ) else 1
    dataset_score = 2 if benchmarks or (present(dataset) and re.search(r"\b\d+\s+(?:proyectos|repositorios|incidencias|casos|ejemplos|archives|repositories|projects)\b", dataset, re.I)) else int(present(dataset))
    retrieval_score = 2 if any(engines.values()) and any(re.search(p, method, re.I) for p in SOURCES.values()) else int(bool(re.search(r"recupera|retriev|(?<!\w)rag(?!\w)", method, re.I)))
    baseline = re.search(r"compar|base[- ]?line|ablaci|ablation|sin recuperaci[oó]n|zero[- ]shot", evaluation, re.I)
    baseline_score = 2 if baseline and re.search(r"sin (?:rag|recuperaci[oó]n)|zero[- ]shot|misma configuraci[oó]n|mismo (?:llm|modelo)|ablaci[oó]n|ablation|swe-agent|repoformer|bm25|baseline[: ]+[A-Z][a-z]+", evaluation, re.I) else int(bool(baseline))
    validation_score = 2 if re.search(r"pruebas? (?:automatizadas?|unitarias?|funcionales?)|ejecuci[oó]n de pruebas|compilaci[oó]n|revisi[oó]n (?:manual|humana)|evaluaci[oó]n humana|human evaluation|test suite|unit tests?|fail.to.pass|fallan.+pasan", evaluation, re.I) else int(present(evaluation))
    artifacts_score = 2 if re.search(r"(?:c[oó]digo|code|dataset|artefactos?).{0,65}(?:p[uú]blico|publicly available|github\.com|disponible en github)|github\.com/[\w-]+/[\w-]+", implementation, re.I) else int(bool(re.search(r"artefactos?|r[eé]plica|replicaci[oó]n|reproducib", implementation, re.I)))
    return dict(zip(RUBRIC, (model_score, dataset_score, retrieval_score, baseline_score, validation_score, artifacts_score)))


def status(value, audited):
    if audited:
        if not value.startswith("Apto preliminar"):
            raise ValueError(f"Validación contradictoria con estado de la ficha: {value}")
        return MAIN[1]
    if value.startswith("Incluido en base original"):
        return MAIN[0]
    mapping = {
        "Excluido": "Excluido",
        "No apto preliminar": "Indicio de no elegibilidad",
        "Apto preliminar": "Preseleccionado",
        "Pendiente de elegibilidad": "Pendiente",
    }
    for start, state in mapping.items():
        if value.startswith(start):
            return state
    raise ValueError(f"Estado de elegibilidad sin correspondencia: {value}")


def validation_signals(evaluation):
    patterns = {
        "ejecucion": r"fail.to.pass|pass@[1kn]|test suite|unit tests?|pruebas? (?:automatizadas?|unitarias?|funcionales?)|ejecuci[oó]n de pruebas|compilaci[oó]n|errores corregidos",
        "referencia": r"exact match|coincidencia exacta|edit similarity|similaridad de edici[oó]n|\bbleu\b|\bf1\b|\bground truth\b",
        "humana": r"evaluaci[oó]n (?:humana|manual)|revisi[oó]n (?:humana|manual)|human evaluation|user study|encuesta a (?:los )?desarrolladores|\b\d+ (?:evaluadores|desarrolladores|expertos)",
    }
    return {k for k,p in patterns.items() if re.search(p, evaluation, re.I)}


def complement_reason(value, note):
    if value == "Excluido":
        return "EC7" if "EC7" in note else "Registro retirado" if "retirad" in note.casefold() else "Exclusión consignada"
    if value == "Indicio de no elegibilidad":
        return "EC2 por confirmar"
    return ""


def main(workbook):
    book = load_workbook(workbook, read_only=True, data_only=True)
    assert "Cribado" in book.worksheets[0].title or book.worksheets[0].title.startswith("1 Matriz")
    assert "Seleccion de datos" in book.worksheets[2].title and "Síntesis descriptiva" in book.worksheets[3].title
    screening = list(cells(book.worksheets[0], 5, 3))
    accepted = {key(row[3]): (line, row) for line, row in screening if row[16] == "Incluido"}
    extraction = {key(row[3]): (line, row) for line, row in cells(book.worksheets[2], 5, 3)}
    audit = {int(row["numero"]): row for row in load_csv("verificacion_primaria.csv")}
    extraction_audit = {int(row["numero"]): row for row in load_csv("extraccion_primaria.csv")}
    resolutions = {int(row["numero"]): row for row in load_csv("resoluciones_elegibilidad.csv")}
    reviewed_tasks = {int(row["numero"]): row for row in load_csv("revision_tareas.csv")}
    codes = {row["tecnica"]: set(map(int, row["estudios"].split())) for row in load_csv("codificacion_tecnicas.csv")}
    original_ids = defaultdict(list)
    for line, row in screening:
        if row[13]:
            original_ids[identifier(row[13])].append(line)
    studies, report = [], []
    seen_titles, seen_identifiers = set(), set()
    for line, s in cells(book.worksheets[3], 4, 17):
        n = int(float(s[1]))
        title = key(s[17])
        item = audit.get(n)
        original_label = status(s[21], item)
        resolution = resolutions.get(n)
        if resolution and original_label not in (MAIN[0], "Indicio de no elegibilidad"):
            raise ValueError(f"Resolución incompatible con el estado original: {n}")
        label = (HISTORICAL_REVIEW if original_label == MAIN[0] else "Excluido") if resolution else original_label
        if title in seen_titles:
            raise ValueError(f"Título duplicado en Hoja 4, fila {line}")
        seen_titles.add(title)
        doc_id = identifier(item["id_edicion"] if item else s[19])
        if doc_id and doc_id in seen_identifiers:
            raise ValueError(f"Identificador duplicado en Hoja 4, fila {line}")
        if doc_id:
            seen_identifiers.add(doc_id)
        if item and (any(key(v[3]) == title for _, v in screening) or original_ids.get(doc_id)):
            raise ValueError(f"Auditoría con posible duplicado del cribado histórico, fila {line}")
        ix, e = extraction.get(title, (0, ()))
        sx, c = accepted.get(title, (0, ()))
        if original_label == MAIN[0] and (not ix or not sx or e[2] != f"ART-{n:03d}"):
            raise ValueError(f"Registro histórico sin unión de las tres hojas, fila {line}")
        name, task_assigned_by = (item["tarea"], "verificación primaria") if item else task(s[17], s[8])
        if n in reviewed_tasks and not item:
            review = reviewed_tasks[n]
            name, task_assigned_by = review["tarea"], review["respaldo"]
        assert name in TASKS
        technique = {k: int(k in item["tecnicas"].split(";")) if item else int(n in codes.get(k, set())) if e else 0 for k in FAMILIES}
        study = {
            "id": f"ART-{n:03d}", "titulo": (item.get("titulo_edicion") or s[17]) if item else s[17],
            "titulo_matriz": s[17], "autores": (item["autores_edicion"] or s[18]) if item else s[18],
            "publicacion": e[6] if e else "",
            "anio_matriz": int(float(s[2])), "anio": int(item["anio_edicion"]) if item else int(float(s[2])),
            "tipo_matriz": s[4], "tipo_documento": item["tipo_edicion"] if item else s[4],
            "fuente": c[2] if c else s[3], "identificador_matriz": s[19],
            "identificador_edicion": item["id_edicion"] if item else s[19], "url_matriz": s[20],
            "tipo_evidencia": s[5], "estado_matriz": s[21], "estado_analisis": label,
            "motivo": resolution["criterio"] if resolution else complement_reason(label, s[22]),
            "justificacion_analitica": resolution["decision"] if resolution else "",
            "fuente_decision": resolution["url"] if resolution else "",
            "contexto": s[8], "tarea": name,
            "regla_tarea": task_assigned_by, "fila_cribado": sx or "", "fila_extraccion": ix or "",
            "fila_sintesis": line, "acceso_registrado": (c[15] or "sin registrar") if c else "sin registrar",
            "localizador_primario": item["localizador"] if item else "",
            "url_texto": item["url_texto"] if item else "",
            **technique,
        }
        studies.append(study)
        if label not in MAIN:
            continue
        model, dataset, method, evaluation = (e[35], e[18], f"{e[23]} {e[36]}", e[37]) if e else (s[11], s[14], s[13], s[14])
        primary = extraction_audit.get(n, {})
        if item:
            method = f"{method} {item['evidencia']}"
            evaluation = f"{evaluation} {item['evidencia']}"
        model = primary.get("modelo") or model
        benchmarks = [k for k, p in BENCHMARKS.items() if re.search(p, f"{dataset} {evaluation}", re.I)]
        if not any(k.startswith("SWE-bench") for k in benchmarks) and re.search(r"\bswe[\s-]*bench\b", f"{dataset} {evaluation}", re.I):
            benchmarks.append("SWE-bench sin variante")
        if item and n == 130:
            benchmarks.append("Home Assistant Core")
        if item and n == 129:
            benchmarks.append("Firefox y VS Code")
        if primary.get("benchmarks"):
            benchmarks = primary["benchmarks"].split("|")
        public = bool(re.search(r"benchmarks? (?:p[uú]blico|public)|(?:repositorios|proyectos) (?:p[uú]blicos|de c[oó]digo abierto)|open[- ]source (?:repos|projects)", f"{dataset} {evaluation}", re.I))
        industrial = bool(re.search(r"(?:repositorios?|proyectos?|casos?|c[oó]digo|datos|entornos?) (?:reales? )?(?:industrial(?:es)?|empresarial(?:es)?|privado|propietario)|\bwechat\b|\bubisoft\b", f"{dataset} {evaluation}", re.I))
        resources = bool(re.search(r"latencia|tiempo de (?:respuesta|inferencia|ejecuci[oó]n)|costo|coste|tokens", f"{e[38]} {e[39]}" if e else s[12], re.I))
        validation = validation_signals(evaluation)
        if primary.get("validaciones"):
            validation = set(primary["validaciones"].split("|"))
            if not validation <= set(VALIDATION):
                raise ValueError(f"Tipo de validación desconocido: {n}")
        source_types = [k for k, p in SOURCES.items() if re.search(p, method, re.I)]
        flags = rubric(model, dataset, method, evaluation, technique, benchmarks)
        for criterion in RUBRIC:
            if primary.get(criterion) and criterion != "modelo":
                flags[criterion] = int(primary[criterion])
        zero_states = {
            f"estado_{k}": primary.get(f"estado_{k}") or
            ("sin_dato_extraido" if flags[k] == 0 else "mencion_parcial" if flags[k] == 1 else "explicito")
            for k in RUBRIC
        }
        report.append({
            "id": study["id"], "modelo_registrado": model if present(model) else "",
            "benchmarks": "|".join(dict.fromkeys(benchmarks)),
            "fuentes_contexto_mencionadas": "|".join(source_types),
            "entorno_publico": int(primary.get("publico") or public),
            "entorno_industrial": int(primary.get("industrial") or industrial),
            "evaluacion_humana": int("humana" in validation),
            "mencion_costo_tiempo_tokens": int(primary.get("recursos") or resources),
            **{f"validacion_{k}": int(k in validation) for k in VALIDATION},
            **flags, **zero_states, "suma_calidad": sum(flags.values()),
            "respaldo_matriz": f"[2]!AJ{ix}:AN{ix} y X{ix}" if ix else f"[3]!L{line}:P{line}",
            "respaldo_primario": primary.get("localizador") or (item["localizador"] if item else ""),
            "url_respaldo_primario": primary.get("url") or (item["url_texto"] if item else ""),
        })
    if set(audit) != {int(s["id"].split("-")[1]) for s in studies if s["estado_analisis"] == MAIN[1]}:
        raise ValueError("La auditoría contiene identificadores que faltan en la matriz")
    if len({s["id"] for s in studies}) != len(studies):
        raise ValueError("Hay números de estudio duplicados")
    lookup = {key(s["titulo_matriz"]): s["id"] for s in studies if s["estado_analisis"] in (MAIN[0], HISTORICAL_REVIEW)}
    if set(lookup) != set(accepted):
        raise ValueError("La Hoja 4 y el cribado histórico no contienen la misma lista incluida")
    decisions = []
    for line, row in screening:
        reason = row[17].split(":", 1)[0]
        decisions.append({
            "fila": line, "fuente": row[2], "decision": row[16],
            "motivo": "Duplicado" if reason.casefold().startswith("duplicad") else reason,
            "id_incluido": lookup.get(key(row[3]), "") if row[16] == "Incluido" else "",
        })
    additional_review = apply_review(DATA, studies, report)
    write_csv("estudios.csv", studies)
    write_csv("decisiones.csv", decisions)
    write_csv("evaluacion_reporte.csv", report)
    main_studies = [s for s in studies if s["estado_analisis"] in MAIN]
    now = Counter(s["estado_analisis"] for s in studies)
    rx = (
        r"\bllm\b|\blarge language models?\b|\bcode language models?\b|\bfoundation models?\b|\bgenerative ai\b|\bgpt\b",
        r"\brag\b|retrieval augmented generation|context retrieval|code retrieval|repository level|repo level",
        r"software maintenance|software evolution|bug fix|program repair|fault localization|refactoring|legacy code|code comprehension|issue resolution|software engineering",
    )
    wide = (rx[0]+r"|coder|codet5|agent", rx[1]+r"|retriev|graph|context", rx[2]+r"|repository|completion|code review|issue|test")
    lexical = {}
    for label, scope in (("historicos", [s for s in main_studies if s["estado_analisis"] == MAIN[0]]), ("verificados", [s for s in main_studies if s["estado_analisis"] == MAIN[1]])):
        lexical[label] = {
            "n": len(scope),
            "tres_bloques": sum(all(re.search(p, key(s["titulo"])) for p in rx) for s in scope),
            "ampliada": sum(all(re.search(p, key(s["titulo"])) for p in wide) for s in scope),
        }
    search_path = DATA / "busqueda_adicional.csv"
    search_counts = Counter(row["estado"] for row in load_csv(search_path.name)) if search_path.exists() else Counter()
    new_states = review_counts(additional_review)
    if search_counts and search_counts["Incluido"] != new_states["Búsqueda adicional"].get(MAIN[1], 0):
        raise ValueError("El registro de búsqueda y los dictámenes adicionales deben conciliar")
    summary = {
        "n_matriz": len(studies), "estados": now, "n_principal": len(main_studies),
        "revision_complementaria": new_states, "busqueda_adicional": search_counts,
        "n_cribado": len(decisions),
        "cribado": dict(Counter(row["decision"] for row in decisions)),
        "duplicados_registrados": sum(row["motivo"] == "Duplicado" for row in decisions),
        "motivos_originales": dict(Counter(row["motivo"] for row in decisions if row["decision"] == "Excluido")),
        "fuentes_ampliacion": dict(Counter(s["fuente"] for s in studies if s["estado_analisis"] not in (MAIN[0], HISTORICAL_REVIEW))),
        "prueba_lexica_titulo": lexical,
    }
    (DATA / "seleccion.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    main(parser.parse_args().workbook)
