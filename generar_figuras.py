"""Genera las figuras vectoriales y los recuentos usados en el manuscrito."""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import MaxNLocator


ROOT = Path(__file__).resolve().parent
FIGURES = ROOT / "figuras"
NAVY = "#172d42"
TEAL = "#126f66"
PALE = "#e8f2f0"
GRAY = "#4c5c68"
LINE = "#dce6eb"
AMBER = "#a75418"
HEAT = LinearSegmentedColormap.from_list("teal", ["#ffffff", "#b9dfd8", "#126f66", "#084941"])
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": NAVY,
    "axes.labelcolor": GRAY, "xtick.color": GRAY, "ytick.color": NAVY,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.spines.bottom": False, "pdf.fonttype": 42,
})

CONTEXTS = {
    "Reparación y depuración de software": "Reparación y depuración",
    "Refactorización y evolución de software": "Refactorización y evolución",
    "Asistencia al desarrollo y generación de código": "Asistencia y generación",
    "Seguridad de software": "Seguridad de software",
    "Análisis y calidad del código": "Análisis y calidad del código",
    "Documentación y comprensión de software": "Documentación y comprensión",
    "Requisitos, trazabilidad y gestión de incidencias": "Requisitos y trazabilidad",
    "DevOps, CI/CD y sistemas cloud/distribuidos": "DevOps, CI/CD y nube",
    "Hardware, diseño electrónico y sistemas basados en modelos": "Hardware, diseño y modelos",
    "Pruebas y aseguramiento de calidad": "Pruebas y calidad",
    "Educación y aprendizaje de programación": "Educación",
    "Ciencia de datos y computación científica": "Ciencia de datos",
    "Aplicaciones móviles y multiplataforma": "Móviles y multiplataforma",
    "Desarrollo de software industrial y automotriz": "Software industrial y automotriz",
}
EVIDENCE = {
    "Propuesta de solución evaluada": "Propuesta evaluada",
    "Estudio empírico": "Estudio empírico",
    "Estudio empírico + propuesta de solución": "Empírico + propuesta",
    "Propuesta de solución sin evaluación": "Propuesta sin evaluación",
    "Revisión de literatura": "Revisión de literatura",
}
TECHNIQUES = {
    "lexica": "Léxica",
    "semantica": "Semántica",
    "estructural": "Estructural",
    "hibrida": "Híbrida",
    "sin_asignar": "Sin asignar",
}
PRIMARY_LABELS = list(EVIDENCE)[:3]


def save(fig, name):
    path = FIGURES / f"{name}.pdf"
    fig.savefig(path, bbox_inches="tight", pad_inches=0.08, metadata={"Creator": "Matplotlib"})
    plt.close(fig)


def flow(screen):
    total = len(screen)
    accepted = int(screen["decisión"].eq("Incluido").sum())
    excluded = total - accepted
    duplicates = int(screen["motivo"].eq("Duplicado").sum())
    sources = screen["fuente"].value_counts()
    sources_line = f"IEEE Xplore {sources['IEEE Xplore']} · ACM {sources['ACM Digital Library']} · arXiv {sources['arXiv']} · OpenAlex {sources['OpenAlex']}"
    fig, ax = plt.subplots(figsize=(5.65, 2.6))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")

    def box(x, y, w, h, title, subtitle, color):
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.018",
                               edgecolor=color, facecolor="white", linewidth=1.05)
        ax.add_patch(patch)
        ax.text(x+w/2, y+h*0.64, title, ha="center", va="center", fontsize=13,
                weight="bold", color=color)
        ax.text(x+w/2, y+h*0.30, subtitle, ha="center", va="center", fontsize=9.7)

    box(0.14, 0.68, 0.72, 0.25, f"{total} registros en la matriz",
        sources_line, NAVY)
    ax.plot([.5, .5], [.58, .68], color=GRAY, lw=.9)
    ax.plot([.26, .74], [.58, .58], color=GRAY, lw=.9)
    for x in [.26, .74]:
        ax.annotate("", xy=(x, .48), xytext=(x, .58),
                    arrowprops={"arrowstyle": "->", "color": GRAY, "lw": .9})
    box(.035, .20, .45, .27, f"{excluded} excluidos",
        f"{duplicates} duplicados · {excluded-duplicates} otros motivos", AMBER)
    box(.515, .20, .45, .27, f"{accepted} incluidos",
        "Corpus definitivo", TEAL)
    ax.text(.5, .065, "La matriz conserva la decisión final por registro.",
            ha="center", va="center", fontsize=9.3, color=GRAY)
    save(fig, "flujo")


def bars(ax, names, values, xmax):
    positions = np.arange(len(names))
    ax.barh(positions, values, color=TEAL, height=.64)
    ax.set(yticks=positions, yticklabels=names, xlim=(0, xmax))
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", length=0)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=4))
    ax.grid(axis="x", color=LINE, alpha=.7)
    ax.set_axisbelow(True)
    for index, value in enumerate(values):
        ax.text(value+xmax*.026, index, str(value), va="center", fontsize=8.2)


def overview(studies):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 2.6), gridspec_kw={"width_ratios":[1.0, 1.1, 1.45]})
    years = studies["año"].value_counts().reindex(range(2022, 2027), fill_value=0)
    ax = axes[0]
    ax.bar(range(5), years, color=TEAL, width=.65)
    ax.set(xticks=list(range(5)), xticklabels=[str(x) for x in years.index], ylim=(0, 89))
    ax.tick_params(axis="x", length=0, labelsize=8)
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right", rotation_mode="anchor")
    ax.tick_params(axis="y", length=0, labelsize=8)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=4))
    ax.grid(axis="y", color=LINE)
    ax.set_axisbelow(True)
    for index, value in enumerate(years):
        ax.text(index, value+2, str(value), ha="center", fontsize=8.2)
    conference = int(studies["tipo_documento"].eq("conferencePaper").sum())
    bars(axes[1], ["Conferencia", "Revista"], [conference, len(studies)-conference], 90)
    values = studies["tipo_evidencia"].value_counts().reindex(EVIDENCE)
    bars(axes[2], ["Propuesta\nevaluada", "Estudio empírico", "Empírico +\npropuesta",
                   "Sin evaluación", "Revisión"], values, 61)
    for ax, name in zip(axes, ["(a) Año", "(b) Publicación", "(c) Tipo de evidencia"]):
        ax.set_title(name, loc="left", fontsize=11, fontweight="bold", pad=9)
    fig.subplots_adjust(wspace=.86)
    save(fig, "panorama")


def heat_table(ax, table, cols, title, normal, show_rows=False):
    vals = np.asarray(table)
    ax.imshow(vals, cmap=HEAT, norm=normal, aspect="auto")
    ax.set(xticks=range(len(cols)), xticklabels=cols, yticks=range(len(CONTEXTS)))
    if show_rows:
        ax.set_yticklabels(CONTEXTS.values(), fontsize=8.8)
    else:
        ax.set_yticklabels([])
    ax.tick_params(axis="x", labelsize=8.3, length=0)
    ax.tick_params(axis="y", length=0)
    ax.set_xticks(np.arange(-.5, vals.shape[1], 1), minor=True)
    ax.set_yticks(np.arange(-.5, vals.shape[0], 1), minor=True)
    ax.grid(which="minor", color=LINE, linewidth=.65)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold", pad=9)
    for row, col in np.ndindex(vals.shape):
        n = vals[row, col]
        ax.text(col, row, str(n) if n else "–", ha="center", va="center",
                fontsize=9, color="white" if n > normal.vmax*.59 else NAVY,
                weight="bold" if n else "normal")


def contexts(studies):
    years = pd.crosstab(studies["contexto"], studies["año"]).reindex(index=CONTEXTS, columns=[2023, 2024, 2025, 2026], fill_value=0)
    evidence = pd.crosstab(studies["contexto"], studies["tipo_evidencia"]).reindex(index=CONTEXTS, columns=EVIDENCE, fill_value=0)
    fig, axes = plt.subplots(1, 3, figsize=(11.0, 4.85), gridspec_kw={"width_ratios":[1.72, 1.75, 2.18]})
    bars(axes[0], list(CONTEXTS.values()), years.sum(axis=1), 43)
    axes[0].tick_params(axis="y", labelsize=8.8)
    axes[0].set_title("(a) Contexto principal", loc="left", fontsize=11, weight="bold", pad=9)
    normal = Normalize(vmin=0, vmax=max(int(years.max().max()),int(evidence.max().max())))
    heat_table(axes[1], years, list(years.columns), "(b) Contexto × año", normal)
    heat_table(axes[2], evidence, ["PE", "E", "E+P", "PSE", "RL"], "(c) Contexto × evidencia", normal)
    fig.subplots_adjust(wspace=.27)
    save(fig, "contextos")
    return years, evidence


def retrieval(studies):
    totals = studies.groupby("contexto")[list(TECHNIQUES)].sum().reindex(CONTEXTS)
    fig, ax = plt.subplots(figsize=(8.4, 4.55))
    heat_table(ax, totals, list(TECHNIQUES.values()), "Contexto × mecanismo documentado",
               Normalize(0, int(totals.max().max())), show_rows=True)
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", pad=5)
    ax.set_title("", loc="left")
    save(fig, "recuperacion")
    return totals


def main():
    FIGURES.mkdir(exist_ok=True)
    studies = pd.read_csv(ROOT / "datos/estudios.csv", keep_default_na=False)
    decisions = pd.read_csv(ROOT / "datos/decisiones.csv", keep_default_na=False)
    studies["sin_asignar"] = (studies[list(TECHNIQUES)[:-1]].sum(axis=1) == 0).astype(int)
    assert set(studies["contexto"]) == set(CONTEXTS)
    assert len(studies) == 126 and len(decisions) == 484
    flow(decisions)
    overview(studies)
    years, evidence = contexts(studies)
    tech = retrieval(studies)
    primary = studies[studies["tipo_evidencia"].isin(PRIMARY_LABELS)]
    assert len(primary) == 122
    stats = {
        "fuentes_decisiones": pd.crosstab(decisions["fuente"], decisions["decisión"]).to_dict(orient="index"),
        "motivos": decisions[decisions["decisión"].eq("Excluido")]["motivo"].value_counts().to_dict(),
        "año": studies["año"].value_counts().sort_index().to_dict(),
        "por_contexto": studies["contexto"].value_counts().to_dict(),
        "año_contexto": years.to_dict(orient="index"),
        "evidencia_contexto": evidence.to_dict(orient="index"),
        "tecnicas": {k:int(v) for k,v in studies[list(TECHNIQUES)].sum().items()},
        "tecnicas_contexto": tech.to_dict(orient="index"),
        "tecnicas_subgrupo": {k:int(v) for k,v in primary[list(TECHNIQUES)].sum().items()},
        "contexto_subgrupo": primary["contexto"].value_counts().to_dict(),
        "metodologia": studies["metodologia"].value_counts().to_dict(),
        "acceso": studies["estado_acceso_matriz"].value_counts().to_dict(),
        "campos": {c:studies[c].value_counts().to_dict() for c in studies.columns if c.startswith("campo_")},
    }
    (ROOT / "datos/recuentos.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k:stats[k] for k in ["motivos", "año", "tecnicas", "tecnicas_subgrupo", "campos", "acceso"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
