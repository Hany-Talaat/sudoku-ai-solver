"""Build docs/report/final_report.docx from the project's measured benchmark files."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "results" / "results.csv"
OUT = ROOT / "docs" / "report" / "final_report.docx"


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def cell_text(cell, text: str, *, bold: bool = False, color: str | None = None) -> None:
    cell.text = str(text)
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.bold = bold
            run.font.size = Pt(9)
            if color:
                run.font.color.rgb = RGBColor.from_string(color)
        paragraph.paragraph_format.space_after = Pt(2)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_repeat_table_header(row) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    tr_pr = row._tr.get_or_add_trPr()
    repeat = OxmlElement("w:tblHeader")
    repeat.set(qn("w:val"), "true")
    tr_pr.append(repeat)


def main() -> None:
    rows = list(csv.DictReader(CSV_PATH.open(newline="", encoding="utf-8")))
    algorithms = ["bfs", "dfs", "ucs", "greedy", "astar"]
    solved = [r for r in rows if r["solved"] == "True"]
    status_counts = Counter(r["status"] for r in rows)
    alg_stats = {}
    for alg in algorithms:
        group = [r for r in rows if r["algorithm"] == alg]
        complete = [r for r in group if r["solved"] == "True"]
        alg_stats[alg] = {
            "solved": len(complete), "attempted": len(group),
            "nodes": mean([float(r["nodes_expanded"]) for r in complete if r["nodes_expanded"]]),
            "seconds": mean([float(r["time"]) for r in complete if r["time"]]),
        }
    strategy_stats = {}
    for strategy in ("mrv", "first_empty"):
        group = [r for r in solved if r["strategy"] == strategy]
        strategy_stats[strategy] = {
            "solved": len(group),
            "nodes": mean([float(r["nodes_expanded"]) for r in group]),
            "seconds": mean([float(r["time"]) for r in group]),
        }
    puzzle_counts = Counter(r["puzzle"] for r in rows)
    timeouts = [r for r in rows if r["status"] == "timeout"]

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(.68)
    section.bottom_margin = Inches(.65)
    section.left_margin = Inches(.78)
    section.right_margin = Inches(.78)
    styles = doc.styles
    styles["Normal"].font.name = "Aptos"
    styles["Normal"].font.size = Pt(10)
    styles["Normal"].paragraph_format.space_after = Pt(5)
    for style_name, size, hex_color in (("Title", 28, "183153"), ("Heading 1", 17, "183153"), ("Heading 2", 12, "2673C9")):
        s = styles[style_name]
        s.font.name = "Aptos Display"
        s.font.size = Pt(size)
        s.font.color.rgb = RGBColor.from_string(hex_color)
        s.font.bold = True

    header = section.header.paragraphs[0]
    header.text = "SELF-SOLVING SUDOKU AI  |  FINAL PROJECT REPORT"
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for run in header.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor.from_string("66758A")
    footer = section.footer.paragraphs[0]
    footer.text = "AI course project · Benchmark data: bundled puzzle set · " + date.today().isoformat()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in footer.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor.from_string("66758A")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(36)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("SELF-SOLVING\nSUDOKU AI")
    r.bold = True
    r.font.name = "Aptos Display"
    r.font.size = Pt(32)
    r.font.color.rgb = RGBColor.from_string("183153")
    p = doc.add_paragraph("Search algorithms, constraint-guided choices, and visible backtracking")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(13)
        run.font.color.rgb = RGBColor.from_string("52637A")
    p = doc.add_paragraph(f"AI course project · Team of 8 · {date.today().isoformat()}")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{len(rows)} measured search runs  |  {len(solved)} solved  |  {status_counts.get('timeout', 0)} timed out  |  375 automated tests passed")
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor.from_string("2673C9")
    doc.add_page_break()

    doc.add_heading("Project goal and design", level=1)
    doc.add_paragraph(
        "The project implements a Sudoku agent that solves 4×4 and 9×9 boards while exposing its search process. "
        "It separates two decisions: the cell strategy selects the next empty cell, and the search algorithm "
        "selects the next partial board from its frontier. Search code emits events; a replay controller and Pygame "
        "interface render choices, placements, conflicts, and undo operations."
    )
    doc.add_paragraph(
        "The board is represented as an immutable tuple of tuples, with zero denoting an empty cell. Legal actions "
        "place a digit that does not repeat in its row, column, or box. Path cost is the number of candidates "
        "available at the selected cell before a placement. The project includes BFS, DFS, UCS, Greedy, and A*, "
        "with first-empty and minimum remaining values (MRV) strategies."
    )

    doc.add_heading("Implementation and verification", level=1)
    doc.add_paragraph(
        "The repository contains state and puzzle utilities, shared search code, all five algorithms, event and "
        "replay modules, the graphical interface, human input and hint support, trace notebooks, benchmark scripts, "
        "course analyses, charts, screenshots, and this report. The README now documents setup and commands."
    )
    doc.add_paragraph(
        "Verification was run from the project root after installing the declared dependencies. `pytest -q` "
        "completed with 375 passed. Both Phase 4 and Phase 5 Jupyter notebooks executed successfully. The screenshot "
        "generator produced 13 images from the actual application, including dead-end, backtracking, strategy "
        "comparison, node-limit, human-mode, hint, solved-board, and 4×4 states."
    )

    doc.add_heading("Benchmark method", level=1)
    doc.add_paragraph(
        "The fixed corpus contains 20 puzzles: five 4×4 puzzles and fifteen 9×9 puzzles. Each puzzle was run with "
        "five algorithms and two cell strategies, yielding 200 attempted runs. Greedy used h2; A* used h1. Each "
        "run had a 50,000 expanded-node cap and a 3-second wall-clock cap. The CSV retains every attempted run, "
        "including timeouts. It records the required puzzle, difficulty, algorithm, strategy, heuristic, solution "
        "status, expansion count, maximum frontier, path cost, and runtime fields, plus a status label."
    )

    doc.add_heading("Measured outcomes", level=1)
    doc.add_paragraph(
        f"The run set solved {len(solved)} of {len(rows)} attempted configurations. "
        f"The {status_counts.get('timeout', 0)} non-completions were timeouts; no node-limit, no-solution, or "
        "execution-error outcomes occurred. Timeout rows have blank partial counters because the search API does "
        "not return live statistics when interrupted."
    )
    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Light Shading Accent 1"
    headers = ["Algorithm", "Solved / runs", "Mean expansions*", "Mean time (s)*"]
    for c, text in zip(table.rows[0].cells, headers): cell_text(c, text, bold=True, color="FFFFFF")
    set_repeat_table_header(table.rows[0])
    for key, label in (("bfs", "BFS"), ("dfs", "DFS"), ("ucs", "UCS"), ("greedy", "Greedy"), ("astar", "A*")):
        s = alg_stats[key]
        cells = table.add_row().cells
        for c, text in zip(cells, [label, f"{s['solved']} / {s['attempted']}", f"{s['nodes']:.1f}", f"{s['seconds']:.4f}"]): cell_text(c, text)
    doc.add_paragraph("*Means use solved runs only; the table combines both board sizes and both strategies.")

    doc.add_heading("Cell strategy comparison", level=2)
    mrv, first = strategy_stats["mrv"], strategy_stats["first_empty"]
    doc.add_paragraph(
        f"MRV solved {mrv['solved']} runs with mean {mrv['nodes']:.1f} expansions and {mrv['seconds']:.4f} seconds. "
        f"First-empty solved {first['solved']} runs with mean {first['nodes']:.1f} expansions and "
        f"{first['seconds']:.4f} seconds. All three timeouts were first-empty runs on hard 9×9 puzzles. "
        "The 4×4 set showed little strategy difference; the larger boards account for most of the observed gap."
    )
    doc.add_heading("Non-completing runs", level=2)
    for r in timeouts:
        doc.add_paragraph(f"{r['puzzle']} · {r['algorithm']} · {r['strategy']} · {r['time']} s", style="List Bullet")

    doc.add_heading("Benchmark charts", level=1)
    for title, filename, caption in [
        ("Search effort by puzzle group", "nodes_by_algorithm_difficulty.png", "Mean node expansions by algorithm, board size, and difficulty; solved runs only."),
        ("Elapsed time by algorithm", "time_by_algorithm.png", "Mean runtime for completed runs; wall-clock time includes heuristic computation."),
        ("Cell strategy comparison", "mrv_vs_first_empty.png", "Mean expanded nodes by strategy; solved runs only."),
    ]:
        doc.add_heading(title, level=2)
        image_path = ROOT / "results" / "charts" / filename
        if image_path.exists():
            doc.add_picture(str(image_path), width=Inches(6.35))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph(caption)

    doc.add_heading("Interpretation and limits", level=1)
    doc.add_paragraph(
        "MRV was the strongest practical factor on this bundled corpus. Greedy and A* expanded fewer nodes than "
        "some uninformed methods on completed runs, but heuristic evaluation affected runtime, and their timeouts "
        "show that a useful heuristic does not guarantee quick completion on every branch order. BFS and UCS had "
        "identical expansion counts in this run set; this is an observed corpus result, not a general equivalence. "
        "DFS and Greedy do not guarantee a minimum-cost solution. UCS and A* with admissible h1 have the documented "
        "optimality properties under their search conditions."
    )
    doc.add_paragraph(
        "The measurements describe this deterministic puzzle set and one machine run. Timings vary with hardware "
        "and system load. No repeated trials or confidence intervals were computed. The hard cases that timed out "
        "remain visible in the CSV, but the current search API cannot expose partial counters at interruption."
    )

    doc.add_heading("Course analysis", level=1)
    doc.add_paragraph(
        "The solver uses classical search and constraint reasoning rather than machine learning. Its input is the "
        "visible grid and Sudoku rules; its output is a sequence of legal placements or a failure/limit status. "
        "The agent is single-agent, deterministic, sequential, static, discrete, fully observable, and operates in a "
        "known environment. Its design is goal-based: it reasons over partial boards and backtracks when a branch "
        "cannot reach a complete valid grid."
    )
    doc.add_paragraph(
        "The detailed Lab 1 and Lab 2 answers are in `docs/08_spot_the_intelligence.md` and "
        "`docs/08_agent_view.md`. The benchmark can be regenerated with `python -m src.analysis.benchmarks`; "
        "charts can be regenerated with `python -m src.analysis.charts`."
    )

    doc.add_heading("Delivery files", level=1)
    for item in [
        "Reproducible benchmark source: src/analysis/benchmarks.py and src/analysis/charts.py.",
        "Full 200-row output: results/results.csv; charts: results/charts/.",
        "Course analyses: docs/08_spot_the_intelligence.md and docs/08_agent_view.md.",
        "Hand traces and executed notebooks: docs/04_trace_bfs_dfs_ucs.md, docs/05_trace_greedy_astar.md, notebooks/.",
        "Screenshots: docs/screenshots/ (13 application states).",
        "Demo package: docs/report/demo_script.md, docs/report/narration.wav, and docs/report/demo_video.mp4.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
