"""The figures of `make compare`: SVG and PNG, with the data of each one as CSV next to it so it can be redrawn.

Light mode for print. Colour by the job it does, in a fixed order validated with the dataviz skill's validator
(blue, orange, aqua: worst all-pairs CVD ΔE 12.6, normal-vision 23.0; orange and aqua are below 3:1 on white, so
every series is also labelled directly and the data ships as CSV). One axis per chart, thin marks, recessive grid,
titles that say what is shown. Axis labels carry units.
"""
import csv
from pathlib import Path
from typing import Any

SERIES = ("#257de0", "#f47230", "#00b894")  # GPU, CPU, a third text
BASELINE = "#8a8a8a"
INK, SECONDARY, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
TEXTS = {"metadata": "metadados", "profile_metadata": "perfil dos metadados", "profile": "perfil do PDF",
         "abstract-nmf": "NMF K=10 (linha de base)"}


def setup() -> Any:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": SECONDARY,
                         "xtick.color": SECONDARY, "ytick.color": SECONDARY, "axes.titlecolor": INK,
                         "axes.titlesize": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
                         "svg.fonttype": "none", "figure.dpi": 100, "legend.frameon": False})
    return plt


def decimal(value: float, places: int | None = None) -> str:
    """A number with the decimal comma of Portuguese text."""
    text = f"{value:g}" if places is None else f"{value:.{places}f}"
    return text.replace(".", ",")


def commas(fig: Any) -> None:
    """Decimal commas on every numeric axis of the figure, log axes as plain numbers; axes labelled with categories
    (a fixed formatter) are left as they are."""
    from matplotlib.ticker import FuncFormatter, LogFormatter, NullFormatter, ScalarFormatter

    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            if isinstance(axis.get_major_formatter(), ScalarFormatter | LogFormatter):
                axis.set_major_formatter(FuncFormatter(lambda value, _: decimal(round(value, 6))))
                if axis.get_scale() == "log":
                    axis.set_minor_formatter(NullFormatter())


def save(fig: Any, folder: Path, name: str, header: list[str], rows: list[list[Any]],
         rect: tuple[float, float, float, float] = (0, 0, 1, 1)) -> None:
    fig.tight_layout(rect=rect)
    fig.savefig(folder / f"{name}.svg")
    fig.savefig(folder / f"{name}.png", dpi=200)
    with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)


def funnel(spec: dict[str, Any], folder: Path, plt: Any) -> None:
    rows = [(label, int(value)) for label, value in spec["rows"] if value is not None]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    labels = [r[0] for r in rows][::-1]
    values = [r[1] for r in rows][::-1]
    ax.barh(labels, values, color=SERIES[0], height=0.55)
    for y, v in enumerate(values):
        ax.text(v, y, f" {v}", va="center", color=INK)  # counts: integers, no decimal
    ax.set_xlabel("trabalhos (n)")
    ax.grid(axis="y", visible=False)
    ax.set_title(spec["title"], loc="left")
    save(fig, folder, spec["id"], ["etapa", "trabalhos"], [list(r) for r in rows])
    plt.close(fig)


def years(spec: dict[str, Any], folder: Path, plt: Any) -> None:
    rows = spec["rows"]
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    x = [int(r[0]) for r in rows]
    master, doctorate = [r[1] for r in rows], [r[2] for r in rows]
    ax.bar(x, master, color=SERIES[0], width=0.7, label="mestrado", edgecolor="white", linewidth=1)
    ax.bar(x, doctorate, bottom=master, color=SERIES[1], width=0.7, label="doutorado", edgecolor="white",
           linewidth=1)
    ax.set_xlabel("ano da defesa")
    ax.set_ylabel("trabalhos (n)")
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    ax.set_title(spec["title"], loc="left")
    save(fig, folder, spec["id"], ["ano", "mestrado", "doutorado"], [list(r) for r in rows])
    plt.close(fig)


def per_k(spec: dict[str, Any], folder: Path, plt: Any) -> None:
    measures = [("npmi", "NPMI"), ("diversity", "diversidade"), ("silhouette_all", "silhueta"),
                ("supervisor_ami_all", "AMI com orientadores"), ("AMI entre sementes", "estabilidade")]
    columns = spec["columns"]
    rows = [r for r in spec["rows"] if r[1] in ("metadata", "profile_metadata", "profile")]
    executions = sorted({r[0] for r in rows}, key=lambda e: (e == "cpu", e))  # the GPU executions first
    if not rows:
        return
    fig, axes = plt.subplots(len(executions), len(measures), figsize=(9.6, 2.0 * len(executions)), squeeze=False)
    texts = [t for t in ("metadata", "profile_metadata", "profile") if any(r[1] == t for r in rows)]
    for i, execution in enumerate(executions):
        for j, (column, label) in enumerate(measures):
            ax = axes[i][j]
            for k, text in enumerate(texts):
                points = sorted((r[2], r[columns.index(column)]) for r in rows if r[0] == execution and r[1] == text)
                if points:
                    ax.plot([p[0] for p in points], [p[1] for p in points], color=SERIES[k], linewidth=2,
                            marker="os^"[k], markersize=4, label=TEXTS[text])
            ax.set_title(f"{label} · {name(execution)}", loc="left", fontsize=8)
            if i == len(executions) - 1:
                ax.set_xlabel("K (tópicos)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=len(labels), fontsize=8)
    fig.suptitle(spec["title"], x=0.01, ha="left", color=INK)
    save(fig, folder, spec["id"], columns, rows, rect=(0, 0, 1, 0.94))
    plt.close(fig)


# Job kinds as a reader names them, for the axes
JOBS = {"embed": "vetores de texto", "profiles": "perfis do LLM", "labels": "rótulos dos tópicos",
        "reassign": "reatribuição", "lines": "linhas às cegas", "openalex_classify": "classificador OpenAlex",
        "sdg": "ODS", "topics": "tópicos (grid)", "facets": "facetas"}


def name(code: str) -> str:
    """An execution, text or job as the documents name it: 'cpu · summary' becomes 'CPU · resumo da IA'."""
    from core.results.compare import NAMES, readable

    return " · ".join(JOBS.get(part, NAMES.get(part, readable(part))) for part in str(code).split(" · "))


def intervals(spec: dict[str, Any], folder: Path, plt: Any) -> None:
    rows = spec["rows"]
    fig, ax = plt.subplots(figsize=(6.4, 0.45 * len(rows) + 1.0))
    for y, (label, value, low, high) in enumerate(rows):
        color = SERIES[1] if label.startswith("cpu") else SERIES[0]
        ax.plot([low, high], [y, y], color=color, linewidth=2)
        ax.plot([value], [y], "o", color=color, markersize=6)
        ax.text(high, y, f"  {decimal(value, 3)}", va="center", color=INK, fontsize=8)
    lowest = min([spec["threshold"], *[r[2] for r in rows]])
    highest = max([spec["threshold"], *[r[3] for r in rows]])
    ax.set_xlim(lowest - 0.05, highest + 0.12 * (highest - lowest + 0.1))
    ax.set_ylim(-0.9, len(rows) - 0.5)
    ax.axvline(spec["threshold"], color=BASELINE, linewidth=1, linestyle="--")
    ax.text(spec["threshold"], -0.75, f" limiar {decimal(spec['threshold'], 2)}", color=SECONDARY, fontsize=8)
    ax.set_yticks(range(len(rows)), [name(r[0]) for r in rows])
    ax.set_xlabel(f"{spec['axis']} (IC 95%)")
    ax.grid(axis="y", visible=False)
    ax.set_title(spec["title"], loc="left")
    save(fig, folder, spec["id"], ["série", "valor", "IC inferior", "IC superior"], [list(r) for r in rows])
    plt.close(fig)


def levels(spec: dict[str, Any], folder: Path, plt: Any) -> None:
    names = ("topic", "subfield", "field", "domain")
    shown = {"topic": "tópico", "subfield": "subárea", "field": "área", "domain": "domínio"}
    rows = spec["rows"]
    if not rows:
        return
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    width = 0.8 / len(rows)
    table = []
    for i, (execution, agree) in enumerate(rows):
        xs = [n + i * width for n in range(len(names))]
        ax.bar(xs, [agree[lv] for lv in names], width=width * 0.9, color=SERIES[0], alpha=1 - 0.25 * i,
               label=f"{name(execution)} × API")
        table.append([execution, *[agree[lv] for lv in names]])
    ax.set_xticks([n + width * (len(rows) - 1) / 2 for n in range(len(names))], [shown[lv] for lv in names])
    ax.set_ylim(0, 1)
    ax.set_ylabel("trabalhos com o mesmo principal (fração)")
    ax.legend(loc="lower right", fontsize=7)
    ax.grid(axis="x", visible=False)
    ax.set_title(spec["title"], loc="left")
    save(fig, folder, spec["id"], ["execução", *names], table)
    plt.close(fig)


def times(spec: dict[str, Any], folder: Path, plt: Any) -> None:
    rows = [r for r in spec["rows"] if isinstance(r[1], float) and isinstance(r[2], float)
            and r[1] > 0 and r[2] > 0]
    if not rows:
        return
    rows.sort(key=lambda r: r[2])
    fig, ax = plt.subplots(figsize=(6.4, 0.4 * len(rows) + 1.2))
    ys = range(len(rows))
    ax.barh([y + 0.2 for y in ys], [r[1] for r in rows], height=0.38, color=SERIES[0],
            label="GPU (média das execuções)")
    ax.barh([y - 0.2 for y in ys], [r[2] for r in rows], height=0.38, color=SERIES[1], label="CPU")
    for y, row in zip(ys, rows, strict=True):
        ax.text(row[1], y + 0.2, f" {decimal(row[1], 1)}", va="center", fontsize=7, color=INK)
        ax.text(row[2], y - 0.2, f" {decimal(row[2], 1)}", va="center", fontsize=7, color=INK)
    ax.set_xscale("log")
    ax.set_xlim(right=max(max(r[1], r[2]) for r in rows) * 3)
    ax.set_yticks(list(ys), [name(r[0]) for r in rows])
    ax.set_xlabel("tempo (min, escala log)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=7)
    ax.grid(axis="y", visible=False)
    ax.set_title(spec["title"], loc="left", pad=22)
    save(fig, folder, spec["id"], ["job", "GPU (min)", "CPU (min)", "CPU ÷ GPU"], [list(r) for r in rows])
    plt.close(fig)


DRAW = {"funnel": funnel, "years": years, "per_k": per_k, "intervals": intervals, "levels": levels, "times": times}


def draw(spec: dict[str, Any], folder: Path) -> bool:
    """Draws one figure; False when it has no data (then it is not listed in sources.csv)."""
    if not spec.get("rows"):
        return False
    plt = setup()
    original = plt.Figure.savefig

    def with_commas(fig: Any, *args: Any, **kwargs: Any) -> Any:
        commas(fig)
        return original(fig, *args, **kwargs)

    plt.Figure.savefig = with_commas
    try:
        DRAW[spec["kind"]](spec, folder, plt)
    finally:
        plt.Figure.savefig = original
    return (folder / f"{spec['id']}.svg").exists()
