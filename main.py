"""Command-Line Interface (CLI) and launcher for the Three-Address Code Generator."""

import argparse
import json
import sys
from pathlib import Path

from tac_compiler import compile_source

PROJECT_ROOT = Path(__file__).resolve().parent
SAMPLES_DIR = PROJECT_ROOT / "samples"


def _print_section(title: str) -> None:
    print(f"\n{'=' * 72}")
    print(f"  {title}")
    print("=" * 72)


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    sep = "-+-".join("-" * w for w in widths)
    print(fmt.format(*headers))
    print(sep)
    for row in rows:
        print(fmt.format(*[str(c) for c in row]))


def _render_cli_output(result, show_sections: set[str], optimize: bool) -> None:
    if not result.success:
        print(f"COMPILATION FAILED:\n  {result.error}", file=sys.stderr)
        sys.exit(1)

    if result.warnings:
        _print_section("WARNINGS")
        for w in result.warnings:
            print(f"  - {w}")

    if "all" in show_sections or "tokens" in show_sections:
        _print_section("LEXICAL ANALYSIS (TOKENS)")
        rows = [
            [i, t.type.name, repr(t.lexeme), repr(t.value), f"{t.line}:{t.column}"]
            for i, t in enumerate(result.tokens)
            if t.type.name != "EOF"
        ]
        _print_table(["#", "TokenType", "Lexeme", "Value", "Loc"], rows)

    if "all" in show_sections or "ast" in show_sections:
        _print_section("ABSTRACT SYNTAX TREE (AST)")
        print(result.ast_ascii)

    if "all" in show_sections or "symtab" in show_sections:
        _print_section("SYMBOL TABLE")
        rows = [
            [
                e.name,
                e.data_type,
                e.kind,
                e.scope,
                e.scope_level,
                e.size,
                e.offset,
                e.line,
            ]
            for e in result.symbol_table.all_entries
        ]
        _print_table(
            ["Name", "Type", "Kind", "Scope", "Lvl", "Size(B)", "Offset", "Line"],
            rows,
        )

    if "all" in show_sections or "tac" in show_sections:
        _print_section("THREE-ADDRESS CODE (UNOPTIMIZED)")
        for idx, ins in enumerate(result.raw_tac):
            print(f"  [{idx:02d}] {ins.format_text()}")

        if optimize and result.optimization_report:
            _print_section("THREE-ADDRESS CODE (OPTIMIZED)")
            for idx, ins in enumerate(result.optimized_tac):
                print(f"  [{idx:02d}] {ins.format_text()}")
            rep = result.optimization_report
            print(
                f"\n  Optimization Summary: {rep.original_count} -> {rep.optimized_count} "
                f"instructions ({rep.reduction_percent}% reduction across {rep.passes_run} pass(es))"
            )
            for act in rep.actions:
                print(f"    * {act}")

    if "all" in show_sections or "ir" in show_sections:
        _print_section("QUADRUPLES")
        q_rows = [
            [q["index"], q["op"], q["arg1"], q["arg2"], q["result"]]
            for q in result.quadruples
        ]
        _print_table(["#", "Op", "Arg1", "Arg2", "Result"], q_rows)

        _print_section("TRIPLES")
        t_rows = [
            [t["index"], t["op"], t["arg1"], t["arg2"]] for t in result.triples
        ]
        _print_table(["#", "Op", "Arg1", "Arg2"], t_rows)

        _print_section("INDIRECT TRIPLES")
        s_rows = [
            [s["statement"], s["pointer"], s["tac"]]
            for s in result.indirect_triples["statements"]
        ]
        _print_table(["Stmt#", "Ptr", "Instruction"], s_rows)
        print()
        p_rows = [
            [t["index"], t["op"], t["arg1"], t["arg2"]]
            for t in result.indirect_triples["triples"]
        ]
        _print_table(["Pool#", "Op", "Arg1", "Arg2"], p_rows)

    if "all" in show_sections or "cfg" in show_sections:
        _print_section("BASIC BLOCKS & CONTROL FLOW GRAPH")
        for b in result.cfg["blocks"]:
            succs = ", ".join(f"{s['target']}({s['label']})" for s in b["successors"]) or "EXIT"
            print(f"  [{b['block_id']}] (lines {b['start_index']}..{b['end_index']}) -> {succs}")
            for ins in b["instructions"]:
                print(f"      [{ins['index']:02d}] {ins['text'].strip()}")

    if ("all" in show_sections or "vm" in show_sections) and result.vm_result is not None:
        _print_section("TAC VIRTUAL MACHINE EXECUTION")
        print("  Output:")
        if result.vm_result.output:
            for line in result.vm_result.output:
                print(f"    > {line}")
        else:
            print("    (no print output)")
        print(f"  Steps Executed: {result.vm_result.steps_executed}")
        if result.vm_result.globals_state:
            print(f"  Global Variables: {result.vm_result.globals_state}")
        if result.vm_result.arrays_state:
            print(f"  Global Arrays: {result.vm_result.arrays_state}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Three-Address Code (TAC) Generator for Compiler Design PBL"
    )
    parser.add_argument("-f", "--file", type=str, help="Path to Mini-C source file")
    parser.add_argument("-c", "--code", type=str, help="Inline Mini-C source code string")
    parser.add_argument(
        "-s",
        "--sample",
        type=str,
        help="Sample filename or prefix from samples/ (e.g. 01_expressions.mc)",
    )
    parser.add_argument("--list-samples", action="store_true", help="List available sample programs")
    parser.add_argument("--no-opt", action="store_true", help="Disable TAC optimization passes")
    parser.add_argument("--no-run", action="store_true", help="Skip TAC Virtual Machine execution")
    parser.add_argument(
        "--show",
        type=str,
        default="tac,ir,vm",
        help="Comma-separated sections to print: all,tokens,ast,symtab,tac,ir,cfg,vm",
    )
    parser.add_argument("--json", action="store_true", help="Emit full compilation output as JSON")
    parser.add_argument("--web", action="store_true", help="Launch the interactive Web Studio UI")
    parser.add_argument("--port", type=int, default=8080, help="Web Studio port (default: 8080)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser with --web")

    args = parser.parse_args()

    if args.web:
        from server import start_server

        start_server(port=args.port, open_browser=not args.no_browser)
        return

    if args.list_samples:
        print("Available Mini-C Samples:")
        for p in sorted(SAMPLES_DIR.glob("*.mc")):
            print(f"  - {p.name}")
        return

    source = ""
    if args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"Error: File not found: {path}", file=sys.stderr)
            sys.exit(1)
        source = path.read_text(encoding="utf-8")
    elif args.code:
        source = args.code
    elif args.sample:
        matches = sorted(SAMPLES_DIR.glob(f"{args.sample}*"))
        if not matches:
            print(f"Error: No sample matching '{args.sample}'", file=sys.stderr)
            sys.exit(1)
        source = matches[0].read_text(encoding="utf-8")
    else:
        default_sample = SAMPLES_DIR / "01_expressions.mc"
        if default_sample.exists():
            source = default_sample.read_text(encoding="utf-8")
        else:
            source = "int a = 10; int b = 5; int c = a + b * 2; print(c);"

    optimize = not args.no_opt
    run_vm = not args.no_run
    result = compile_source(source, optimize=optimize, run_vm=run_vm)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
        if not result.success:
            sys.exit(1)
        return

    sections = {s.strip().lower() for s in args.show.split(",") if s.strip()}
    _render_cli_output(result, sections, optimize=optimize)


if __name__ == "__main__":
    main()
