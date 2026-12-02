"""Vincula el catálogo con una entrada BibTeX por estudio incluido."""
import csv
import re
import unicodedata

from preparar_datos import key

MARKER = "% Entradas de estudios generadas desde el catálogo.\n"
PUNCTUATION = str.maketrans({
    "^": r"\textasciicircum{}", "~": r"\textasciitilde{}",
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "--", "—": "---", "−": "-", "‑": "-", "‐": "-", "→": r"\ensuremath{\rightarrow}",
    "ł": r"\l{}", "Ł": r"\L{}", "ø": r"\o{}", "Ø": r"\O{}",
    "đ": r"\dj{}", "Đ": r"\DJ{}", "ı": r"\i{}", "ß": r"\ss{}",
    "α": r"\ensuremath{\alpha}", "π": r"\ensuremath{\pi}",
})
ACCENTS = dict(zip("\u0300\u0301\u0302\u0303\u0304\u0306\u0307\u0308\u030a\u030b\u030c\u0327\u0328",
                   (chr(96), "'", "^", "~", "=", "u", ".", '"', "r", "H", "v", "c", "k")))


def escape(value):
    value = re.sub(r"([\\&%$#_{}])", lambda m: r"\textbackslash{}" if m[0] == "\\" else "\\" + m[0], str(value))
    value = unicodedata.normalize("NFC", value).translate(PUNCTUATION)
    for char in set(value):
        decomposed = unicodedata.normalize("NFD", char)
        if char == decomposed or not char.isalpha() or not decomposed[0].isascii():
            continue
        base, *marks = decomposed
        if all(mark in ACCENTS for mark in marks):
            if base == "i":
                base = r"\i"
            for mark in marks:
                base = "\\" + ACCENTS[mark] + "{" + base + "}"
            value = value.replace(char, "{" + base + "}")
    return value


def study_url(row):
    if row.identificador_edicion.startswith("10."):
        return "https://doi.org/" + row.identificador_edicion
    return row.url_texto or row.url_matriz


def bib_entry(row, citation_key):
    authors = [name.strip() for name in row.autores.split(";") if name.strip()]
    if not authors or not study_url(row).startswith(("https://", "http://")):
        raise ValueError(f"Referencia incompleta para {row.id}")
    kind, venue_field = {
        "conferencePaper": ("inproceedings", "booktitle"),
        "journalArticle": ("article", "journal"),
    }.get(row.tipo_documento, ("misc", "howpublished"))
    fields = {
        "author": " and ".join(map(escape, authors)),
        "title": "{" + escape(row.titulo) + "}",
        "year": str(row.anio),
    }
    if row.publicacion:
        fields[venue_field] = escape(row.publicacion)
    elif row.identificador_edicion.lower().startswith("arxiv:"):
        kind = "misc"
        fields["howpublished"] = "arXiv"
    else:
        kind = "misc"
    link_label = escape(row.identificador_edicion or "Registro bibliográfico")
    url = study_url(row).replace("%", r"\%").replace("#", r"\#")
    fields["note"] = rf"\href{{{url}}}{{{link_label}}}"
    entries = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items())
    return f"@{kind}{{{citation_key},\n{entries}\n}}\n"


def generate(root, pool):
    path = root / "referencias.bib"
    base = path.read_text(encoding="utf-8").split(MARKER, 1)[0].rstrip() + "\n"
    catalog_keys = {}
    by_title = {}
    by_doi = {}
    for block in re.split(r"(?m)^@", base)[1:]:
        citation_key = block.split("{", 1)[1].split(",", 1)[0]
        title = re.search(r"^\s*title\s*=\s*\{(.*)\},?\s*$", block, re.M)
        if title:
            by_title[key(title[1])] = citation_key
        for doi in re.findall(r"https://doi\.org/([^}]+)", block):
            by_doi[doi.lower()] = citation_key
    generated = []
    for row in pool.sort_values("id").itertuples():
        existing = by_doi.get(row.identificador_edicion.lower()) or by_title.get(key(row.titulo)) or by_title.get(key(row.titulo_matriz))
        citation_key = existing or "estudio" + row.id.removeprefix("ART-")
        if not existing:
            generated.append(bib_entry(row, citation_key))
        catalog_keys[row.id] = citation_key
    if len(catalog_keys) != len(set(catalog_keys.values())):
        raise ValueError("Dos fichas incluidas apuntan a la misma referencia")
    path.write_text(base + "\n" + MARKER + "\n".join(generated), encoding="utf-8")
    with (root / "datos" / "referencias_estudios.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("id", "clave_bibtex"))
        writer.writerows(catalog_keys.items())
    return catalog_keys
