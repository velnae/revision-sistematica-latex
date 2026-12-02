"""Extrae las variables auditadas de la exportación XLSX de la matriz de revisión."""
import argparse
import csv
import html
import re
import unicodedata
from pathlib import Path

from openpyxl import load_workbook


DATA = Path(__file__).resolve().parent / "datos"


def clean(value):
    return " ".join(html.unescape(str(value if value is not None else "")).split())


def title_key(value):
    text = unicodedata.normalize("NFKD", clean(value)).casefold()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def tab_rows(sheet, start, title_col):
    return [
        (line, row)
        for line, row in enumerate(sheet.values, 1)
        if line >= start and clean(row[title_col])
    ]


def put_csv(filename, rows):
    with (DATA / filename).open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def coverage(value):
    value = clean(value).casefold()
    if not value:
        return "vacío"
    if value.startswith(("no especificad", "no informad", "no reportad", "celda vac", "sin dato", "no disponible")):
        return "sin detalle registrado"
    if value == "no aplicable":
        return "no aplicable"
    return "con contenido"


def main(workbook):
    wb = load_workbook(workbook, read_only=True, data_only=True)
    sheets = wb.worksheets
    assert "Cribado" in sheets[0].title or sheets[0].title.startswith("1 Matriz")
    assert "Seleccion de datos" in sheets[2].title
    assert "Síntesis descriptiva" in sheets[3].title
    screening = tab_rows(sheets[0], 5, 3)
    extraction = {title_key(r[3]): (line, r) for line, r in tab_rows(sheets[2], 5, 3)}
    synthesis = tab_rows(sheets[3], 4, 17)
    accepted = {title_key(r[3]): (line, r) for line, r in screening if clean(r[16]) == "Incluido"}
    assert len(screening) == 484 and len(accepted) == len(extraction) == len(synthesis) == 126
    with (DATA / "codificacion_tecnicas.csv").open(encoding="utf-8") as f:
        codes = {r["tecnica"]: set(map(int, r["estudios"].split())) for r in csv.DictReader(f)}
    assert all(ids <= set(range(1, 127)) for ids in codes.values())
    selected = []
    for line, s in synthesis:
        key = title_key(s[17])
        line_e, e = extraction[key]
        line_c, c = accepted[key]
        n = int(s[1])
        assert clean(e[2]) == f"ART-{n:03d}" and int(e[5]) == int(s[2])
        selected.append({
            "id": clean(e[2]), "año": int(s[2]), "título": clean(s[17]),
            "autores": clean(s[18]), "publicación": clean(e[6]),
            "doi_identificador": clean(s[19]), "url": clean(s[20]), "fuente": clean(c[2]),
            "tipo_documento": clean(s[4]), "tipo_evidencia": clean(s[5]),
            "metodologia": clean(s[7]), "contexto": clean(s[8]),
            "estado_acceso_matriz": clean(c[15]) or "sin registrar",
            "campo_benchmark": coverage(e[18]), "campo_metricas": coverage(e[38]),
            "campo_instrumento": coverage(e[37]), "campo_resultados": coverage(e[39]),
            "campo_limitaciones": coverage(e[41]), "campo_recuperacion": coverage(e[23]),
            "fila_cribado": line_c, "fila_extraccion": line_e, "fila_sintesis": line,
            **{label: int(n in studies) for label, studies in codes.items()}
        })
    assert len({r["id"] for r in selected}) == 126
    study_lookup = {title_key(r["título"]): r["id"] for r in selected}
    decisions = []
    for row, r in screening:
        state = clean(r[16])
        raw_reason = clean(r[17]).split(":", 1)[0]
        reason = "Duplicado" if raw_reason.casefold().startswith("duplicad") else raw_reason
        decisions.append({
            "fila": row, "fuente": clean(r[2]), "decisión": state,
            "motivo": reason, "id_incluido": study_lookup[title_key(r[3])] if state == "Incluido" else "",
        })
    assert sum(r["decisión"] == "Excluido" for r in decisions) == 358
    put_csv("estudios.csv", selected)
    put_csv("decisiones.csv", decisions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    main(parser.parse_args().workbook)
