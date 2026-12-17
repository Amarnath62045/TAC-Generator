# Three-Address Code (TAC) Generator

Project Based Learning (PBL) · Compiler Design · B.Tech CSE

A zero-dependency Mini-C compiler front-end and intermediate code generator in which high-level source code passes through lexical, syntax, and semantic analysis to produce linearized Three-Address Code (TAC). The system converts TAC into Quadruples, Triples, and Indirect Triples, partitions Basic Blocks into a Control Flow Graph (CFG), runs multi-pass optimizations, and verifies execution in a built-in TAC Virtual Machine via both CLI and an interactive Web Studio.

---

## Team

| Name | Student Code |
| --- | --- |
| Team Member 1 | `ROLL/ID/01` |
| Team Member 2 | `ROLL/ID/02` |
| Team Member 3 | `ROLL/ID/03` |
| Team Member 4 | `ROLL/ID/04` |
| Team Member 5 | `ROLL/ID/05` |

---

## The problem

In high-level programming languages, a single source line can combine nested operator precedence, short-circuit boolean logic (`&&`, `||`), loop control (`break`, `continue`), array indexing, and recursive function calls. Target CPUs and back-end code generators cannot directly optimize or allocate registers over deeply nested syntax trees without a flat, machine-independent intermediate representation.

**Goal:** translate structured Mini-C programs into canonical Three-Address Code (`at most one operator per instruction`), expose all standard textbook IR tables and Control Flow Graphs, eliminate redundant instructions through safe optimization passes, and prove behavioral equivalence by executing both raw and optimized TAC.

---

## Features

| Feature | Technology |
| --- | --- |
| Lexical scanning | Custom `Lexer` (`tac_compiler/lexer.py`) with `(line, col)` tracking, `//` & `/* */` comments |
| Syntax parsing & AST | Recursive-descent `Parser` (`tac_compiler/parser.py`) with C operator precedence & ASCII/JSON AST |
| Scope & type checking | Lexically scoped `SymbolTable` (`tac_compiler/semantic.py`) with byte size & offset calculation |
| Three-Address Code generation | Syntax-Directed Translation (`tac_compiler/tac.py`) with `t0..tN` temporaries & `L0..LN` labels |
| Classic tabular IRs | Quadruples, Triples `(idx)`, and Indirect Triples pointer pool (`tac_compiler/representations.py`) |
| Control Flow Graph | Dragon Book Leader algorithm for Basic Blocks + Mermaid & SVG CFG (`tac_compiler/cfg.py`) |
| Multi-pass optimization | Constant folding, algebraic identities, copy propagation, unreachable & dead temp elimination (`tac_compiler/optimizer.py`) |
| Live verification & UI | Stack-based `TACVirtualMachine` (`tac_compiler/vm.py`), CLI (`main.py`), and pure-stdlib Web Studio (`server.py`, `web/`) |

---

## Architecture

```mermaid
flowchart TD
    Src["Mini-C Source (.mc)"]
    Lex["Lexical Analyzer\n(Token Stream)"]
    Par["Recursive-Descent Parser\n(Abstract Syntax Tree)"]
    Sem["Semantic Analyzer\n(Scoped Symbol Table)"]
    TAC["TAC Generator (SDT)\n(t0..tN, L0..LN)"]
    Opt["Multi-Pass TAC Optimizer\n(Fold, Algebra, Copy Prop, DCE)"]
    IR["IR Tables\nQuadruples / Triples / Indirect"]
    CFG["Basic Blocks & CFG\n(Leaders & Edges)"]
    VM["TAC Virtual Machine\n(Output, State & Trace)"]

    Src --> Lex --> Par --> Sem --> TAC --> Opt
    Opt --> IR
    Opt --> CFG
    Opt --> VM
```

Full grammar, SDT rules, and academic write-up: [`docs/PBL_Report.md`](docs/PBL_Report.md)

---

## TAC instruction & IR plan

| Construct | TAC Form | Quadruple `(op, arg1, arg2, res)` | Triple `(op, arg1, arg2)` |
| --- | --- | --- | --- |
| Binary arithmetic | `t0 = b * c` | `(*, b, c, t0)` | `(*, b, c)` |
| Unary & negation | `t1 = -x` / `t2 = !f` | `(uminus, x, -, t1)` | `(uminus, x, -)` |
| Copy assignment | `x = t0` | `(=, t0, -, x)` | `(=, x, (0))` |
| Conditional jump | `ifFalse t0 goto L0` | `(if_false, t0, -, L0)` | `(if_false, (0), L0)` |
| Unconditional jump | `goto L1` | `(goto, -, -, L1)` | `(goto, L1, -)` |
| 1D array load / store | `t0 = a[i]` / `a[i] = t1` | `(=[], a, i, t0)` / `([]=, i, t1, a)` | `(=[], a, i)` / `([]=, a[i], (1))` |
| Function call & return | `param x` / `t0 = call f, 1` | `(call, f, 1, t0)` | `(call, f, 1)` |

**Language & runtime specs:** Types `int (4B)`, `float (8B)`, `bool (1B)`, `void (0B)` · Temporaries `t0, t1, ...` · Labels `L0, L1, ...` · Short-circuit evaluation for `&&` and `||` · Statements `if/else`, `while`, `do-while`, `for`, `break`, `continue`, `return`, `print(...)` · VM step guard `50,000` steps.

---

## Optimization & verification policy

| Pass | Input Pattern | Allowed / Transformation | Guard / Constraint |
| --- | --- | --- | --- |
| Constant folding | `t0 = 4 + 6`, `ifFalse 1 goto L0` | Evaluates to `t0 = 10`; folds or drops constant branches | Skips division/modulo by `0` |
| Algebraic identities | `x + 0`, `x - 0`, `x * 1`, `x * 0`, `x / 1` | Simplifies to `x` or `0` in one instruction | Pure operands only |
| Local copy propagation | `t0 = x`, `y = t0 + 1` | Substitutes `y = x + 1` within the same Basic Block | Cleared at labels, jumps, and `call` boundaries |
| Dead & unreachable pruning | Code after `goto`/`return`; unused `tN`; `goto L1` before `L1:` | Deletes unreachable instructions, dead temporaries, and unused labels | Preserves user variables and `call` side effects |

> **Design note —** Optimization passes run in a fixed-point loop (`max_passes = 6`) because folding one expression enables copy propagation, which in turn exposes dead temporaries (`tN`) for elimination. Copy mappings are strictly local to a Basic Block and reset at `label`, `goto`, `ifFalse`, `if`, and `call` instructions so side effects across branches or functions cannot corrupt values. Both unoptimized and optimized TAC are verified against the same `TACVirtualMachine` to guarantee identical output.

---

## How to run it

1. Ensure **Python 3.10+** is installed (tested on Python 3.13.7; zero external `pip` packages required).
2. Launch the interactive Web Studio by double-clicking [`run_studio.bat`](run_studio.bat) or running `python main.py --web --port 8080`, then open `http://127.0.0.1:8080`.
3. Select any sample from [`samples/`](samples/) (or write Mini-C code in the editor) and press `Ctrl + Enter` (or **Compile & Run**) to inspect TAC, Quadruples/Triples/Indirect Triples, Basic Blocks & SVG CFG, AST, Symbol Table, Tokens, and VM output.
4. For terminal usage, run [`run_cli.bat`](run_cli.bat) or `python main.py --sample 05_functions_recursion.mc --show tac,ir,cfg,vm`.
5. Run the automated test suite in [`tests/test_compiler.py`](tests/test_compiler.py) and review [`docs/Viva_QA.md`](docs/Viva_QA.md) for viva preparation.

---

## Repository structure

```text
TAC-Generator/
├── README.md                       <- you are here
├── main.py                         <- CLI entry point & Web Studio launcher
├── server.py                       <- pure-stdlib HTTP server & /api/compile endpoint
├── run_studio.bat                  <- one-click Windows Web Studio launcher
├── run_cli.bat                     <- Windows CLI wrapper
├── tac_compiler/
│   ├── __init__.py                 <- public compile_source() API
│   ├── tokens.py                   <- TokenType enum & Mini-C keyword table
│   ├── errors.py                   <- Lexical, Syntax, Semantic, and VM errors
│   ├── lexer.py                    <- Mini-C scanner with line/column coordinates
│   ├── ast_nodes.py                <- AST dataclasses & ASCII tree formatter
│   ├── parser.py                   <- recursive-descent parser (C precedence)
│   ├── semantic.py                 <- scoped SymbolTable & semantic validation
│   ├── tac.py                      <- TACInstruction model & SDT code generator
│   ├── representations.py          <- Quadruples, Triples & Indirect Triples
│   ├── cfg.py                      <- Basic Block Leader algorithm & CFG builder
│   ├── optimizer.py                <- multi-pass constant folding, propagation & DCE
│   ├── vm.py                       <- stack-based TAC Virtual Machine & tracer
│   └── pipeline.py                 <- end-to-end compilation orchestrator
├── web/
│   ├── index.html                  <- 7-tab interactive TAC Compiler Studio
│   ├── styles.css                  <- dark IDE theme
│   └── app.js                      <- live compile API client, SVG CFG & AST tree
├── samples/
│   ├── 01_expressions.mc           <- arithmetic precedence & unary operators
│   ├── 02_if_else_logic.mc         <- branching & short-circuit && / || / !
│   ├── 03_loops_factorial.mc       <- while, for, break & continue
│   ├── 04_arrays_bubblesort.mc     <- 1D array indexing & bubble sort
│   ├── 05_functions_recursion.mc   <- recursive fib() & iterative power()
│   └── 06_optimization_demo.mc     <- constant folding, identities & dead branch demo
├── tests/
│   └── test_compiler.py            <- 14 unit, integration & HTTP server tests
└── docs/
    ├── PBL_Report.md               <- full academic PBL project report
    └── Viva_QA.md                  <- viva voce questions & answers
```

---

## Verification commands

```powershell
# Run all 14 unit, integration, sample, and Web Studio API tests
python -m unittest discover -s tests -v

# Compile & run a sample showing all compiler phases
python main.py --sample 05_functions_recursion.mc --show all

# Inspect TAC optimization reduction and IR tables
python main.py --sample 06_optimization_demo.mc --show tac,ir,vm

# Compile inline Mini-C code with raw (unoptimized) TAC
python main.py --code "int a = 3 + 4; print(a * 2);" --no-opt --show tac,vm

# Start the interactive Web Studio UI
python main.py --web --port 8080
```

---

## Limitations and future scope

- Propagation and dead-code elimination operate primarily locally within Basic Blocks and over compiler temporaries (`tN`) -> upgrading to Static Single Assignment (SSA) form with $\phi$-nodes enables global value numbering and loop-invariant code motion.
- The front-end supports 1D arrays and scalar types (`int`, `float`, `bool`, `void`) -> adding structs, pointers, multi-dimensional arrays, and string operations expands Mini-C coverage.
- Execution currently targets the built-in `TACVirtualMachine` interpreter -> adding a target back-end emitter (x86-64 or RISC-V assembly with graph-coloring register allocation) completes the full compiler pipeline.

---

## References

A. V. Aho, M. S. Lam, R. Sethi, and J. D. Ullman, *Compilers: Principles, Techniques, and Tools* (2nd Edition, Pearson) · K. D. Cooper and L. Torczon, *Engineering a Compiler* (Morgan Kaufmann) · A. W. Appel, *Modern Compiler Implementation* (Cambridge University Press) · Python 3 Standard Library Documentation (`http.server`, `dataclasses`, `unittest`).
