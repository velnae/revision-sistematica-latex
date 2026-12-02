"""Regenera figuras, tablas de resultados y macros LaTeX desde los datos auditados."""
import json
from pathlib import Path
import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

from bibliografia import escape, generate as generate_bibliography, study_url
from preparar_datos import HISTORICAL_REVIEW, MAIN, RUBRIC, TASKS

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "datos"
FIGURES = ROOT / "figuras"
TEAL = "#126f66"
NAVY = "#192f46"
GRAY = "#546579"
GOLD = "#a57539"
PALE = "#ecf4f3"
LINE = "#e1e9ed"
COLORS = [TEAL, "#298f86", "#8fa6b4", "#d3dce2", GOLD, "#8a4b57"]
SIGNALS = {"lexica":"Léxica", "semantica":"Semántica", "estructural":"Estructural"}
METHODS = {**SIGNALS, "hibrida": "Combinada", "sin_asignar": "Sin señal"}
QUALITY = ["Modelo", "Benchmark", "Recuperador", "Comparador", "Validación", "Artefactos"]
ENV = {"entorno_publico":"Entorno público documentado", "entorno_industrial":"Entorno industrial",
       "evaluacion_humana":"Evaluación humana", "mencion_costo_tiempo_tokens":"Costo, tiempo o tokens"}
CMAP = LinearSegmentedColormap.from_list("rev", ["#ffffff", "#cae7e0", "#469589", "#084941"])
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9.5, "text.color":NAVY,
    "xtick.color":GRAY, "ytick.color":NAVY, "axes.labelcolor":GRAY,
    "axes.spines.top":False,"axes.spines.bottom":False,"axes.spines.left":False,"axes.spines.right":False,
    "pdf.fonttype":42})


def pdf(fig, name):
    fig.savefig(FIGURES / (name + ".pdf"), bbox_inches="tight", pad_inches=.10, metadata={"CreationDate":None, "ModDate":None})
    plt.close(fig)


def counts(values):
    return {str(k):int(n) for k,n in values.value_counts().items()}


def horizontal(ax, labels, vals, xmax=None):
    vals = list(vals)
    ys = np.arange(len(vals))
    ax.barh(ys, vals, color=TEAL, height=.58)
    ax.set(yticks=ys, yticklabels=labels, xlim=(0,xmax or max(vals)*1.20+1))
    ax.invert_yaxis()
    ax.tick_params(length=0)
    ax.grid(axis="x", color=LINE)
    ax.set_axisbelow(True)
    for y,value in zip(ys,vals):
        ax.text(value+ax.get_xlim()[1]*.018,y,str(value),va="center",fontsize=9)


def heat(ax, values, title="", row_labels=None):
    grid = np.asarray(values)
    peak = max(int(grid.max()),1)
    ax.imshow(grid, cmap=CMAP, vmin=0, vmax=peak, aspect="auto")
    ax.set(xticks=range(grid.shape[1]), xticklabels=values.columns, yticks=range(grid.shape[0]),
           yticklabels=row_labels or list(values.index))
    ax.set_xticks(np.arange(-.5,grid.shape[1],1),minor=True)
    ax.set_yticks(np.arange(-.5,grid.shape[0],1),minor=True)
    ax.grid(which="minor", color=LINE)
    ax.tick_params(which="both", length=0)
    ax.tick_params(axis="x", labelsize=9)
    ax.xaxis.tick_top()
    if title:
        ax.set_title(title,loc="left", pad=18,fontsize=11,fontweight="bold")
    for i,j in np.ndindex(grid.shape):
        n=grid[i,j]
        ax.text(j,i,str(n) if n else "–",ha="center",va="center",color="white" if n>peak*.64 else NAVY)


def flow(s):
    states = s["estados"]
    reviewed = s["revision_complementaria"]["Matriz previa"]
    searched = s["busqueda_adicional"]
    legacy_included = s["cribado"]["Incluido"]
    new_included = searched.get("Incluido", 0)
    prior_complement = states[MAIN[1]] - reviewed.get(MAIN[1], 0) - new_included
    prior_matrix = s["n_matriz"] - new_included
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.55))
    for ax in axes:
        ax.axis("off")
        ax.set(xlim=(0, 1), ylim=(0, 1))

    def box(ax, y, title, detail, color):
        patch = FancyBboxPatch((.03, y), .94, .21, boxstyle="round,pad=.01",
                               edgecolor=color, facecolor="white")
        ax.add_patch(patch)
        ax.text(.5, y + .145, title, ha="center", va="center", fontsize=11, weight="bold", color=color)
        ax.text(.5, y + .063, detail, ha="center", va="center", fontsize=9, linespacing=1.1)

    def arrow(ax, y):
        ax.annotate("", xy=(.5, y - .076), xytext=(.5, y),
                    arrowprops={"arrowstyle": "-|>", "color": GRAY})

    a, b, c = axes
    a.set_title("Cribado original", weight="bold")
    box(a, .72, f"{s['n_cribado']} registros", f"{s['cribado']['Excluido']} exclusiones\n{s['duplicados_registrados']} duplicados entre ellas", NAVY)
    arrow(a, .72)
    box(a, .42, f"{legacy_included} inclusiones originales", f"{states.get(HISTORICAL_REVIEW, 0)} descartadas tras revisión", GOLD)
    arrow(a, .42)
    box(a, .12, f"{states[MAIN[0]]} retenidos", "Base histórica en la síntesis", TEAL)

    b.set_title("Ampliación de la matriz previa", weight="bold")
    box(b, .72, f"{prior_matrix - legacy_included} fichas complementarias",
        f"{prior_complement} incluidos antes de este corte\n{states['Excluido'] - reviewed.get('Excluido', 0)} exclusiones previas", NAVY)
    arrow(b, .72)
    box(b, .42, f"{sum(reviewed.values())} fichas revisadas",
        f"{reviewed.get('Excluido', 0)} excluidas · {reviewed.get('Pendiente de texto completo', 0)} por resolver", GOLD)
    arrow(b, .42)
    box(b, .12, f"{reviewed.get(MAIN[1], 0)} incorporaciones", "Verificadas en texto completo", TEAL)

    c.set_title("Búsqueda adicional", weight="bold")
    identified = sum(searched.values())
    box(c, .72, f"{identified} candidatos priorizados", "OpenAlex y rastreo de citas", NAVY)
    arrow(c, .72)
    box(c, .42, f"{identified - new_included} fuera del corpus al corte",
        "Reservas y candidatos sin dictamen", GOLD)
    arrow(c, .42)
    box(c, .12, f"{new_included} incorporaciones", "Verificadas en texto completo", TEAL)
    fig.text(.5, .035, f"Síntesis final: {s['n_principal']} estudios incluidos", ha="center",
             fontsize=12, fontweight="bold", color=TEAL)
    pdf(fig, "flujo")


def overview(main):
    years=range(int(main["anio"].min()), int(main["anio"].max())+1)
    frequency=main["anio"].value_counts().reindex(years,fill_value=0)
    validation=["validacion_ejecucion","validacion_referencia","validacion_humana"]
    no_signal=main[validation].sum(axis=1).eq(0).astype(int)
    evidence=main.assign(sin_senal=no_signal)
    grid=evidence.groupby("tarea")[validation+["sin_senal"]].sum().reindex(TASKS,fill_value=0)
    grid=grid.loc[main["tarea"].value_counts().reindex(TASKS,fill_value=0).gt(0)]
    grid.columns=["Ejecución","Referencia","Humana","Sin señal"]
    fig,axes=plt.subplots(1,2,figsize=(10.9,4.3),gridspec_kw={"width_ratios":[.88,1.22]})
    horizontal(axes[0],list(years),frequency)
    axes[0].set_xlabel("Estudios")
    axes[0].set_title("(a) Año de publicación",loc="left",weight="bold")
    heat(axes[1],grid,"(b) Tarea y validación documentada")
    fig.subplots_adjust(wspace=1.15)
    pdf(fig,"panorama")
    return grid


def task_figures(main):
    counts_by_task=main["tarea"].value_counts().reindex(TASKS,fill_value=0)
    used=counts_by_task[counts_by_task.gt(0)].index
    ct=main.groupby("tarea")[list(SIGNALS)].sum().reindex(used,fill_value=0)
    ct.columns=list(SIGNALS.values())
    combined=main.groupby("tarea")[["hibrida","sin_asignar"]].sum().reindex(used,fill_value=0)
    combined.columns=["Combinada","Sin señal"]
    fig,axes=plt.subplots(1,2,figsize=(9.6,4.2),gridspec_kw={"width_ratios":[1.4,1]})
    heat(axes[0],ct,"(a) Tipo de señal")
    heat(axes[1],combined,"(b) Combinación y cobertura",row_labels=[""]*len(ct))
    fig.subplots_adjust(wspace=.08)
    pdf(fig,"recuperacion")
    top=main.assign(benchmark=main["benchmarks"].str.split("|")).explode("benchmark")
    top=top[top["benchmark"].ne("")]
    order=list(top["benchmark"].value_counts().head(6).index)
    if not order:
        raise ValueError("La figura requiere benchmarks identificados")
    bench=pd.crosstab(top["tarea"],top["benchmark"]).reindex(index=used,columns=order,fill_value=0)
    short_labels={
        "SWE-bench Lite":"SWE-bench\nLite",
        "SWE-bench Verified":"SWE-bench\nVerified",
        "SWE-bench sin variante":"SWE-bench\nsin variante",
        "CrossCodeEval":"CrossCode\nEval",
        "CrossCodeLongEval":"CrossCode\nLongEval",
    }
    bench.columns=[short_labels.get(v,v) for v in bench.columns]
    env=main.groupby("tarea")[list(ENV)].sum().reindex(used,fill_value=0)
    env.columns=["Público","Industrial","Humana","Recursos"]
    fig,axes=plt.subplots(1,2,figsize=(11.4,4.30),gridspec_kw={"width_ratios":[1.42,1]})
    heat(axes[0],bench,"(a) Benchmarks más registrados")
    axes[0].tick_params(axis="x",labelsize=7.5)
    heat(axes[1],env,"(b) Condiciones de evaluación",row_labels=[""]*len(used))
    fig.subplots_adjust(wspace=.08)
    pdf(fig,"contextos")
    return ct,bench,env


def quality_figure(main):
    qual=pd.DataFrame({label:main[key].value_counts().reindex([0,1,2],fill_value=0) for key,label in zip(RUBRIC,QUALITY)}).T
    fig,ax=plt.subplots(figsize=(9.1,2.65))
    left=np.zeros(len(qual))
    for level,name,col in [(0,"Sin dato en ficha","#c8d4db"),(1,"Parcial","#97c9bf"),(2,"Explícito",TEAL)]:
        vals=qual[level].to_numpy()
        ax.barh(np.arange(len(qual)),vals,left=left,color=col,height=.64,label=name)
        for j,(v,l) in enumerate(zip(vals,left)):
            if v>=7:
                ax.text(l+v/2,j,str(v),ha="center",va="center",color="white" if level==2 else NAVY)
        left+=vals
    ax.set(yticks=np.arange(len(qual)),yticklabels=qual.index,xlim=(0,len(main)))
    ax.invert_yaxis()
    ax.tick_params(length=0)
    ax.legend(frameon=False, ncol=3,loc="lower left",bbox_to_anchor=(0,1.0))
    pdf(fig,"calidad")
    return qual



def sensitivity(main):
    filtered=main[main["suma_calidad"].ge(6) & main["comparador"].ge(1)]
    if filtered.empty:
        raise ValueError("Subconjunto vacío con la regla de sensibilidad")
    hist=main[main["estado_analisis"].eq(MAIN[0])]
    sub={"Histórico":hist,"Principal":main,"Reporte más explícito":filtered}
    figures={}
    for label,df in sub.items():
        families={k:int(df[k].sum()) for k in (*SIGNALS,"hibrida")}
        figures[label]={"n":len(df),"familias":families,"tareas":counts(df["tarea"])}
    return figures


def latex(value):
    return re.sub(r"([\\&%$#_{}])",lambda m:"\\textbackslash{}" if m[0]=="\\" else "\\"+m[0],str(value))


def macro(name,value):
    return "\\newcommand{\\"+name+"}{"+latex(value)+"}\n"


def fmt(n):
    return f"{float(n):.2f}".rstrip("0").rstrip(".").replace(".",",")


def main():
    FIGURES.mkdir(exist_ok=True)
    all_studies=pd.read_csv(DATA/"estudios.csv",keep_default_na=False)
    report=pd.read_csv(DATA/"evaluacion_reporte.csv",keep_default_na=False)
    contrasts=pd.read_csv(DATA/"contrastes.csv",keep_default_na=False)
    s=json.loads((DATA/"seleccion.json").read_text())
    pool=all_studies[all_studies["estado_analisis"].isin(MAIN)].merge(report,on="id",validate="one_to_one")
    assert len(pool)==s["n_principal"] and len(all_studies)==s["n_matriz"]
    assert set(contrasts["id"])<=set(pool["id"])
    pool["sin_asignar"]=pool[list(SIGNALS)].sum(axis=1).eq(0).astype(int)
    flow(s)
    validation=overview(pool)
    ct,bench,env=task_figures(pool)
    qual=quality_figure(pool)
    sens=sensitivity(pool)
    n=len(pool)
    stats={
        **s,"anios":counts(pool["anio"]),"formatos":counts(pool["tipo_documento"]),"tareas":counts(pool["tarea"]),
        "familias":{k:int(pool[k].sum()) for k in METHODS},"escenarios":{k:int(pool[k].sum()) for k in ENV},
        "rubrica":{k:{str(j):int(v) for j,v in r.items()} for k,r in qual.iterrows()},
        "sensibilidad":sens,"benchmarks_figura":list(bench.columns),"contrastes":len(contrasts),
        "validacion_por_tarea":{t:{k:int(v) for k,v in row.items()} for t,row in validation.iterrows()},
    }
    (DATA/"recuentos.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    state=s["estados"]
    review=s["revision_complementaria"]["Matriz previa"]
    search=s["busqueda_adicional"]
    vars={
        "nMatriz":s["n_matriz"],"nRegistros":s["n_cribado"],"nPrincipal":n,
        "nMatrizFuente":s["n_matriz"]-search.get("Incluido",0),
        "nSegundaRevision":sum(review.values()),"nIncorporadoMatriz":review.get(MAIN[1],0),
        "nExcluidoMatriz":review.get("Excluido",0),"nNuevoBusqueda":search.get("Incluido",0),
        "nCandidatosBusqueda":sum(search.values()),
        "nReservaBusqueda":search.get("Candidato fuera del corte",0),
        "nSinDictamenBusqueda":search.get("Sin decisión de elegibilidad en este corte",0),
        "nPrevioVerificado":state[MAIN[1]]-review.get(MAIN[1],0)-search.get("Incluido",0),
        "nHistorico":state[MAIN[0]],"nVerificado":state[MAIN[1]],"nAmpliacion":s["n_matriz"]-s["cribado"]["Incluido"],
        "nBaseHistorica":s["cribado"]["Incluido"],"nRevisionH":state.get(HISTORICAL_REVIEW,0),
        "nPreseleccion":state.get("Preseleccionado",0),"nPendiente":state.get("Pendiente",0)+state.get("Pendiente de texto completo",0),"nIndicio":state.get("Indicio de no elegibilidad",0),
        "nExcluidoNuevo":state["Excluido"],"nExcluidoHistorico":s["cribado"]["Excluido"],"nDuplicados":s["duplicados_registrados"],
        "nReparacion":stats["tareas"].get("Reparación",0),"nAutocompletado":stats["tareas"].get("Autocompletado",0),
        "nSemantica":stats["familias"]["semantica"],"nEstructural":stats["familias"]["estructural"],"nLexica":stats["familias"]["lexica"],
        "nHibrida":stats["familias"]["hibrida"],"nSinFamilia":stats["familias"]["sin_asignar"],
        "nPublico":stats["escenarios"]["entorno_publico"],"nIndustria":stats["escenarios"]["entorno_industrial"],
        "nHumana":stats["escenarios"]["evaluacion_humana"],"nRecursos":stats["escenarios"]["mencion_costo_tiempo_tokens"],
        "nContrastes":len(contrasts),"nSensibilidad":sens["Reporte más explícito"]["n"],
        "pReparacion":fmt(100*stats["tareas"].get("Reparación",0)/n),
    }
    vars.update({
        "nCongresos":stats["formatos"].get("conferencePaper",0), "nRevistas":stats["formatos"].get("journalArticle",0),
        "nPreprint":stats["formatos"].get("preprint",0), "nAnioActual":stats["anios"].get(str(max(pool["anio"])),0),
        "anioActual":max(pool["anio"]), "nRefactor":stats["tareas"].get("Refactorización y migración",0),
        "nTareaND":stats["tareas"].get("Otros / indeterminado",0),
        "nSeguridad":stats["tareas"].get("Seguridad defensiva",0),
        "nComparadorExp":stats["rubrica"]["Comparador"]["2"], "nComparadorPar":stats["rubrica"]["Comparador"]["1"],
        "nComparadorND":stats["rubrica"]["Comparador"]["0"], "nBenchmarkExp":stats["rubrica"]["Benchmark"]["2"],
        "nArtefactosExp":stats["rubrica"]["Artefactos"]["2"], "nArtefactosPar":stats["rubrica"]["Artefactos"]["1"],
        "nTituloHist":s["prueba_lexica_titulo"]["historicos"]["tres_bloques"], "nTituloHistVar":s["prueba_lexica_titulo"]["historicos"]["ampliada"],
        "nTituloNuevo":s["prueba_lexica_titulo"]["verificados"]["tres_bloques"], "nTituloNuevoVar":s["prueba_lexica_titulo"]["verificados"]["ampliada"],
    })
    (DATA/"cifras.tex").write_text("".join(macro(k,v) for k,v in vars.items()),encoding="utf-8")
    def texrow(*cells):
        return " & ".join(cells)+r" \\"+"\n"
    def table_file(filename,name,content):
        (DATA/filename).write_text("\\newcommand{\\"+name+"}{%\n"+content+"}\n",encoding="utf-8")
    table_file("tabla_contrastes.tex","filasContrastes","".join(texrow(
        latex(f"{r.caso} ({r.id})")+" \\cite{"+r.clave+"}",latex(f"{r.benchmark}. {r.metrica}."),
        latex(f"{r.comparador} {fmt(r.valor_base)} → {r.intervencion} {fmt(r.valor_intervencion)}") if r.unidad=="conteo" else
        latex(f"{r.comparador} {fmt(r.valor_base)} → {r.intervencion} {fmt(r.valor_intervencion)}")+r"\,\%",
        latex(f"{r.condicion}. {r.localizador}.")
    ) for r in contrasts.itertuples()).replace("→",r"$\rightarrow$"))
    citation_keys = generate_bibliography(ROOT, pool)
    catalog_lines=[]
    for row in pool.sort_values("id").itertuples():
        url=study_url(row)
        escaped_url=url.replace("%", r"\%").replace("#", r"\#")
        code=rf"\texttt{{{row.id}}}"
        link=rf"\href{{{escaped_url}}}{{{code}}}" if url.startswith(("https://","http://")) else code
        title=escape(row.titulo)
        catalog_lines.append(rf"\item {link}. {title} ({row.anio}) \cite{{{citation_keys[row.id]}}}."+"\n")
    (DATA/"catalogo.tex").write_text("".join(catalog_lines),encoding="utf-8")
    resolutions=pd.read_csv(DATA/"resoluciones_elegibilidad.csv",keep_default_na=False)
    headings=[]
    for row in resolutions.itertuples():
        label=rf"\href{{{row.url}}}{{\texttt{{ART-{int(row.numero):03d}}}}}"
        headings.append(rf"\item {label} (\textbf{{{latex(row.criterio)}}}). {latex(row.decision)}" + "\n")
    (DATA/"exclusiones_detalladas.tex").write_text("".join(headings),encoding="utf-8")
    table_file("tabla_sensibilidad.tex","filasSensibilidad","".join(texrow(latex(k),str(v["n"]),*(str(v["familias"][f]) for f in ("lexica","semantica","estructural","hibrida"))) for k,v in sens.items()))
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
