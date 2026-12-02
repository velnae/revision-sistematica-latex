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

from preparar_datos import MAIN, RUBRIC, TASKS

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
CATEGORIES = list(MAIN) + ["Preseleccionado", "Pendiente", "Indicio de no elegibilidad", "Excluido"]
METHODS = {"lexica":"Léxica", "semantica":"Semántica", "estructural":"Estructural", "hibrida":"Híbrida", "sin_asignar":"Sin asignar"}
QUALITY = ["Modelo", "Benchmark", "Recuperador", "Comparador", "Validación", "Artefactos"]
ENV = {"entorno_publico":"Benchmark o proyecto público", "entorno_industrial":"Entorno industrial",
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
    states=s["estados"]
    historical=s["cribado"]["Incluido"]
    new=s["n_matriz"]-historical
    fig,axes=plt.subplots(1,2,figsize=(10,3.3))
    for ax in axes:
        ax.axis("off")
        ax.set(xlim=(0,1),ylim=(0,1))

    def box(ax,x,y,w,h,text,sub,col):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.012",edgecolor=col,facecolor="white"))
        ax.text(x+w/2,y+h*.63,text,ha="center",va="center",fontsize=10.5,weight="bold",color=col)
        ax.text(x+w/2,y+h*.27,sub,ha="center",va="center",fontsize=8.2)
    def split(ax):
        ax.plot([.5,.5],[.62,.70],color=GRAY,lw=1)
        ax.plot([.26,.74],[.62,.62],color=GRAY,lw=1)
        for x in [.26,.74]:
            ax.annotate("",xy=(x,.53),xytext=(x,.62),arrowprops={"arrowstyle":"->","color":GRAY})
    a,b=axes
    a.set_title("Matriz de cribado original",weight="bold")
    b.set_title("Ampliación en la Hoja 4",weight="bold")
    box(a,.07,.70,.86,.22,f"{s['n_cribado']} registros identificados","Fuentes y motivos en el cribado original",NAVY)
    split(a)
    box(a,.025,.29,.47,.23,f"{s['cribado']['Excluido']} exclusiones",f"{s['duplicados_registrados']} duplicados registrados",GOLD)
    box(a,.505,.29,.47,.23,f"{historical} incluidos","Decisión histórica",TEAL)
    a.text(.5,.11,"Fases intermedias sin desglose verificable",ha="center",fontsize=8.4,color=GRAY)
    box(b,.07,.70,.86,.22,f"{new} fichas adicionales","Total de resultados de búsqueda no documentado",NAVY)
    split(b)
    box(b,.025,.29,.47,.23,f"{states[MAIN[1]]} verificados","Comprobación en fuentes primarias",TEAL)
    remaining=new-states[MAIN[1]]
    box(b,.505,.29,.47,.23,f"{remaining} en otros estados","Preselección, pendientes y exclusiones",GOLD)
    b.text(.5,.11,f"{states['Preseleccionado']} preselecciones · {states['Pendiente']} pendientes · {states['Excluido']} excluidos · {states['Indicio de no elegibilidad']} indicios EC2",ha="center",fontsize=8.4,color=GRAY)
    pdf(fig,"flujo")


def overview(main, other):
    all_years=range(min(other["anio_matriz"]), max(other["anio_matriz"])+1)
    a=main["anio"].value_counts().reindex(all_years,fill_value=0)
    b=other.loc[~other["estado_analisis"].isin(MAIN),"anio_matriz"].value_counts().reindex(all_years,fill_value=0)
    states=other["estado_analisis"].value_counts().reindex(CATEGORIES,fill_value=0)
    fig,axes=plt.subplots(1,2,figsize=(9.1,2.60),gridspec_kw={"width_ratios":[1.0,1.05]})
    x=np.arange(len(a))
    axes[0].bar(x-.18,a,.35,color=TEAL,label="Síntesis principal")
    axes[0].bar(x+.18,b,.35,color="#9eafbc",label="Resto de fichas")
    axes[0].set(xticks=x,xticklabels=list(all_years))
    axes[0].tick_params(length=0)
    axes[0].grid(axis="y",color=LINE)
    axes[0].set_axisbelow(True)
    axes[0].legend(frameon=False,loc="upper left",fontsize=8)
    axes[0].set_title("(a) Año registrado",loc="left",weight="bold")
    horizontal(axes[1],["Incluido histórico","Verificado","Preseleccionado","Pendiente","Indicio EC2","Excluido"],states)
    axes[1].set_title("(b) Estado en el análisis",loc="left",weight="bold")
    fig.subplots_adjust(wspace=.72)
    pdf(fig,"panorama")


def task_figures(main):
    ct=main.groupby("tarea")[list(METHODS)].sum().reindex(TASKS,fill_value=0)
    ct.columns=list(METHODS.values())
    fig,ax=plt.subplots(figsize=(8.6,4.05))
    heat(ax,ct)
    pdf(fig,"recuperacion")
    top=main.assign(benchmark=main["benchmarks"].str.split("|")).explode("benchmark")
    top=top[top["benchmark"].ne("")]
    order=list(top["benchmark"].value_counts().head(6).index)
    if not order:
        raise ValueError("La figura requiere benchmarks identificados")
    bench=pd.crosstab(top["tarea"],top["benchmark"]).reindex(index=TASKS,columns=order,fill_value=0)
    bench.columns=[v.replace("SWE-bench ","SWE-\n") for v in bench.columns]
    env=main.groupby("tarea")[list(ENV)].sum().reindex(TASKS,fill_value=0)
    env.columns=["Público","Industrial","Humana","Recursos"]
    fig,axes=plt.subplots(1,2,figsize=(11.4,4.30),gridspec_kw={"width_ratios":[1.42,1]})
    heat(axes[0],bench,"(a) Benchmarks más registrados")
    heat(axes[1],env,"(b) Condiciones de evaluación",row_labels=[""]*len(TASKS))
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


def contrast_figure(contrasts):
    pct=contrasts[contrasts["unidad"].eq("porcentaje")].copy()
    fig,ax=plt.subplots(figsize=(9.2,2.86))
    ys=np.arange(len(pct))
    ax.hlines(ys,pct["valor_base"],pct["valor_intervencion"],color=LINE,lw=5)
    ax.scatter(pct["valor_base"],ys,color=GOLD,label="Comparador",zorder=3)
    ax.scatter(pct["valor_intervencion"],ys,color=TEAL,label="Intervención",zorder=3)
    ax.set(yticks=ys,yticklabels=pct["caso"].tolist(),xlim=(0,100),xlabel="Resultado informado (%)")
    ax.invert_yaxis()
    ax.tick_params(length=0)
    ax.grid(axis="x",color=LINE)
    ax.legend(frameon=False,ncol=2,loc="lower left",bbox_to_anchor=(0,1.00))
    pdf(fig,"contrastes")


def sensitivity(main):
    filtered=main[main["suma_calidad"].ge(6) & main["comparador"].ge(1)]
    if filtered.empty:
        raise ValueError("Subconjunto vacío con la regla de sensibilidad")
    hist=main[main["estado_analisis"].eq(MAIN[0])]
    sub={"Histórico":hist,"Principal":main,"Reporte más explícito":filtered}
    keys={"lexica":"Léxica","semantica":"Semántica","estructural":"Estructural","hibrida":"Híbrida"}
    figures={}
    fig,ax=plt.subplots(figsize=(9.0,2.8))
    for i,(label,df) in enumerate(sub.items()):
        figs={k:int(df[k].sum()) for k in keys}
        figures[label]={"n":len(df),"familias":figs,"tareas":counts(df["tarea"])}
        ax.bar(np.arange(len(keys))+(i-1)*.24,[n*100/len(df) for n in figs.values()],width=.22,color=[GRAY,TEAL,"#86b9ad"][i],label=f"{label} (n={len(df)})")
    ax.set(xticks=range(len(keys)),xticklabels=list(keys.values()),ylabel="% de estudios")
    ax.tick_params(length=0)
    ax.legend(frameon=False,ncol=3,loc="lower left",bbox_to_anchor=(0,1.00),fontsize=7.8)
    ax.grid(axis="y",color=LINE)
    ax.set_axisbelow(True)
    pdf(fig,"sensibilidad")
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
    pool["sin_asignar"]=pool[list(METHODS)[:-1]].sum(axis=1).eq(0).astype(int)
    flow(s)
    overview(pool,all_studies)
    ct,bench,env=task_figures(pool)
    qual=quality_figure(pool)
    contrast_figure(contrasts)
    sens=sensitivity(pool)
    n=len(pool)
    stats={
        **s,"anios":counts(pool["anio"]),"formatos":counts(pool["tipo_documento"]),"tareas":counts(pool["tarea"]),
        "familias":{k:int(pool[k].sum()) for k in METHODS},"escenarios":{k:int(pool[k].sum()) for k in ENV},
        "rubrica":{k:{str(j):int(v) for j,v in r.items()} for k,r in qual.iterrows()},
        "sensibilidad":sens,"benchmarks_figura":list(bench.columns),"contrastes":len(contrasts),
    }
    (DATA/"recuentos.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    state=s["estados"]
    vars={
        "nMatriz":s["n_matriz"],"nRegistros":s["n_cribado"],"nPrincipal":n,
        "nHistorico":state[MAIN[0]],"nVerificado":state[MAIN[1]],"nAmpliacion":s["n_matriz"]-state[MAIN[0]],
        "nPreseleccion":state["Preseleccionado"],"nPendiente":state["Pendiente"],"nIndicio":state["Indicio de no elegibilidad"],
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
    table_file("fuentes_ampliacion.tex","filasFuentes","".join(texrow(latex(k),str(v)) for k,v in sorted(s["fuentes_ampliacion"].items(),key=lambda t:(-t[1],t[0]))))
    table_file("tabla_contrastes.tex","filasContrastes","".join(texrow(
        latex(f"{r.caso} ({r.id})")+" \\cite{"+r.clave+"}",latex(f"{r.benchmark}. {r.metrica}."),
        latex(f"{r.comparador} {fmt(r.valor_base)} → {r.intervencion} {fmt(r.valor_intervencion)}") if r.unidad=="conteo" else
        latex(f"{r.comparador} {fmt(r.valor_base)} → {r.intervencion} {fmt(r.valor_intervencion)}")+r"\,\%",
        latex(f"{r.condicion}. {r.localizador}.")
    ) for r in contrasts.itertuples()).replace("→",r"$\rightarrow$"))
    catalog_lines=[]
    for row in pool.sort_values("id").itertuples():
        url=row.url_texto or row.url_matriz
        escaped_url=url.replace("%", r"\%").replace("#", r"\#")
        code=rf"\texttt{{{row.id}}}"
        link=rf"\href{{{escaped_url}}}{{{code}}}" if url.startswith(("https://","http://")) else code
        title=latex(row.titulo)
        catalog_lines.append(rf"\item {link}. {title} ({row.anio})."+"\n")
    (DATA/"catalogo.tex").write_text("".join(catalog_lines),encoding="utf-8")
    table_file("tabla_sensibilidad.tex","filasSensibilidad","".join(texrow(latex(k),str(v["n"]),*(str(v["familias"][f]) for f in ("lexica","semantica","estructural","hibrida"))) for k,v in sens.items()))
    print(json.dumps(stats,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
