import copy
import ctypes
import difflib
import tkinter as tk
import sys
from tkinter import filedialog, scrolledtext, ttk


from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.ast.ast_nodes import ASTNode
from src.lexer.lexer import Lexer
from src.parser.parser import Parser
from src.codegen.mips_generator import MIPSCodeGenerator
from src.optimization.algebraic_simplification import algebraic_simplify

# =====================================================================
# 1. PHASE 1 HOOKS
# =====================================================================
def run_lexer(code):
    return Lexer(code).tokenize()

def run_parser(tokens):
    return Parser(tokens).parse()

def run_codegen(ast, active_opts=None):
    return MIPSCodeGenerator().generate(ast)


# =====================================================================
# 2. PHASE 2 HOOKS - HOW TO ADD AND TEST YOUR OPTIMIZATION
# =====================================================================
# Follow these 3 steps (do NOT edit the UI code below):
#
# STEP 1: Import your optimization function at the top of this file.
#           - Example: `from src.passes.my_pass import my_pass`
#
# STEP 2: Add your pass to ONE of the three dicts below using:
#           "short_flag": ("Display Name (short_flag)", your_function),
#           if it is not already added.
#
#           - AST_OPTS:     takes a Program AST, RETURNS the optimized AST.
#           - CODEGEN_OPTS: takes a Program AST, RETURNS a MIPS string
#               (or set function to None to pass the flag into
#               run_codegen / MIPSCodeGenerator automatically).
#           - MIPS_OPTS:    takes a MIPS string, RETURNS the optimized MIPS.
#           - Important: Your function MUST return the AST or MIPS string
#               (do not return None).
#
# STEP 3: Save, run `python gui.py`, check your box on the right, and
#         press F5. Checkboxes, Diff, and Stats update automatically.
# =====================================================================
AST_OPTS = {
    "cf":   ("Constant Folding (cf)",   None),
    "cp":   ("Local Constant Propagation (cp)",   None),
    "copy": ("Copy Propagation (copy)", None),
    "alg":  ("Algebraic Simplification (alg)",    algebraic_simplify),
    "sr":  ("Strength Reduction (sr)",  None),
    "dce": ("Dead Code Elimination (dce)",  None),
    "uce": ("Unreachable Code Elimination (uce)",  None),
}
CODEGEN_OPTS = {
    "isel": ("Instruction Select (isel)", None),
}


MIPS_OPTS = {
    "jump": ("Jump Threading (jump)", None),
    "peep": ("Peephole Optimization (peep)", None),
    "ldst": ("Redundant Ld/St Elimination (ldst)", None),
}


# =====================================================================
# 3. DISPLAY FORMATTERS & PIPELINE RUNNER
# =====================================================================
def format_tokens(tokens):
    return "\n".join(f"L{t.line}:{t.column:<2}  {t.type:<14} {t.value!r}" for t in tokens)

def format_ast(node, indent=0):
    pad = "  " * indent
    if isinstance(node, list):
        return "\n".join(format_ast(item, indent) for item in node)
    if not isinstance(node, ASTNode):
        return f"{pad}{node!r}"
    fields = {k: v for k, v in vars(node).items() if k not in ("line", "column") and v is not None}
    simples = [f"{k}={v!r}" for k, v in fields.items() if not isinstance(v, (ASTNode, list))]
    children = [(k, v) for k, v in fields.items() if isinstance(v, (ASTNode, list)) and v]
    lines = [f"{pad}{node.__class__.__name__}" + (f"({', '.join(simples)})" if simples else "")]
    for k, v in children:
        if isinstance(v, list) and not isinstance(v[0], ASTNode):
            lines.append(f"{pad}  {k}: {v!r}")
        else:
            lines.append(f"{pad}  {k}:")
            lines.append(format_ast(v, indent + 2))
    return "\n".join(lines)

def count_instructions(mips):
    in_text, count = False, 0
    for raw in mips.splitlines():
        line = raw.split("#", 1)[0].strip()
        if line == ".text":
            in_text = True
        elif line == ".data":
            in_text = False
        elif in_text and line and not line.startswith(".") and not line.endswith(":"):
            count += 1
    return count

def run_pipeline(code, selected_opts):
    if not code.strip():
        return {"ok": False, "log": "Error: Source code is empty.", "stats": "Baseline:  -\nOptimized: -\nSaved:     -"}
    try:
        tokens = run_lexer(code)
        ast = run_parser(tokens)
        baseline = run_codegen(ast, [])

        # 1. AST passes
        opt_ast = copy.deepcopy(ast)
        ran_ast = False
        for f in selected_opts:
            if f in AST_OPTS:
                opt_ast = AST_OPTS[f][1](opt_ast)
                ran_ast = True

        # 2. Codegen passes (custom generator function or flag passed to run_codegen)
        cg_flags = [f for f in selected_opts if f in CODEGEN_OPTS]
        cg_fns = [CODEGEN_OPTS[f][1] for f in cg_flags if CODEGEN_OPTS[f][1]]
        if cg_fns:
            opt_mips = cg_fns[-1](opt_ast)
        elif cg_flags or ran_ast:
            opt_mips = run_codegen(opt_ast, cg_flags)
        else:
            opt_mips = baseline

        # 3. MIPS passes
        for f in selected_opts:
            if f in MIPS_OPTS:
                opt_mips = MIPS_OPTS[f][1](opt_mips)

        base_n, opt_n = count_instructions(baseline), count_instructions(opt_mips)
        saved = ((base_n - opt_n) / base_n * 100) if base_n else 0.0
        return {
            "ok": True,
            "tokens": format_tokens(tokens),
            "ast": format_ast(opt_ast),
            "baseline": baseline,
            "mips": opt_mips,
            "log": f"Compiled OK ({len(tokens)} tokens).\nActive passes: {', '.join(selected_opts) or 'none'}",
            "stats": f"Baseline:  {base_n}\nOptimized: {opt_n}\nSaved:     {saved:.1f}%",
        }
    except Exception as e:
        return {"ok": False, "log": f"{type(e).__name__}: {e}", "stats": "Baseline:  -\nOptimized: -\nSaved:     -"}

# =====================================================================
# 4. TKINTER UI
# =====================================================================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

FONT = ("Consolas", 10)
DEFAULT_CODE = (
    "int compute(int n) {\n"
    "    int res = n * 4;\n"
    "    if (n > 0) {\n"
    "        if (n > 1) {\n"
    "            res = res + 2;\n"
    "        } else {\n"
    "            res = res + 1;\n"
    "        }\n"
    "    } else {\n"
    "        res = 0;\n"
    "    }\n"
    "    return res;\n"
    "    res = 999;\n"
    "}\n"
    "\n"
    "int k = 2 + 3 * 4;\n"
    "int c = 5;\n"
    "int p = c + 10;\n"
    "int x = compute(3);\n"
    "int y = x;\n"
    "int a = (y - 0) * 1 + (0 + x * 0) + (c - c);\n"
    "int s = x * 8;\n"
    "int dead = 77;\n"
    "dead = 88;\n"
    "if (0) {\n"
    "    x = 999;\n"
    "}\n"
    "int arr[4];\n"
    "int i;\n"
    "for (i = 0; i < 4; i = i + 1) {\n"
    "    arr[i] = i * 2 + 1;\n"
    "}\n"
    "print(k);\n"
    "print(p);\n"
    "print(a);\n"
    "print(s);\n"
    "print(arr[3]);\n"
)

root = tk.Tk()
root.title("MIPS Compiler Playground")
root.geometry("1200x700")

mode, status = tk.StringVar(value="single"), tk.StringVar(value="Ready")
stats_var, opt_vars = tk.StringVar(value="Baseline:  -\nOptimized: -\nSaved:     -"), {}

def make_box(parent, title=None, readonly=True, wrap="none", width=40):
    frame = ttk.LabelFrame(parent, text=f" {title} ", padding=4) if title else ttk.Frame(parent, padding=4)
    box = scrolledtext.ScrolledText(frame, font=FONT, wrap=wrap, width=width, undo=not readonly,
                                    state="disabled" if readonly else "normal")
    box.pack(fill="both", expand=True)
    return frame, box

def set_box(box, text):
    box.config(state="normal")
    box.delete("1.0", "end")
    box.insert("1.0", text)
    box.config(state="disabled")

def sync_opts(clicked=None):
    if mode.get() != "single":
        return
    if clicked and opt_vars[clicked].get():
        for f, v in opt_vars.items():
            if f != clicked: v.set(False)
    elif not clicked:
        for f in [f for f, v in opt_vars.items() if v.get()][1:]:
            opt_vars[f].set(False)

def run_compiler(_=None):
    selected = [f for f, v in opt_vars.items() if v.get()]
    res = run_pipeline(editor.get("1.0", "end-1c"), selected)
    set_box(console, res["log"])
    stats_var.set(res["stats"])
    if not res["ok"]:
        for b in tabs.values(): set_box(b, "")
        return status.set("Error")

    diff = "\n".join(difflib.unified_diff(
        res["baseline"].splitlines(), res["mips"].splitlines(),
        fromfile="baseline", tofile="optimized", lineterm=""
    )) or "No differences."
    for key, val in [("MIPS", res["mips"]), ("Diff", diff), ("AST", res["ast"]), ("Lexer", res["tokens"])]:
        set_box(tabs[key], val)
    status.set(f"OK ({', '.join(selected) or 'baseline'})")

def save_txt():
    path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")])
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(editor.get("1.0", "end-1c"))

# Toolbar
bar = ttk.Frame(root, padding=6)
bar.pack(fill="x")
ttk.Button(bar, text="Run (F5)", command=run_compiler).pack(side="left", padx=(0, 6))
ttk.Button(bar, text="Save .txt", command=save_txt).pack(side="left", padx=(0, 12))
ttk.Radiobutton(bar, text="Single Pass", value="single", variable=mode, command=sync_opts).pack(side="left")
ttk.Radiobutton(bar, text="Multi-Pass", value="multi", variable=mode, command=sync_opts).pack(side="left", padx=6)
ttk.Label(bar, textvariable=status).pack(side="right")

# 3-Column Layout
paned = ttk.PanedWindow(root, orient="horizontal")
paned.pack(fill="both", expand=True, padx=6, pady=6)

left = ttk.PanedWindow(paned, orient="vertical")
ed_frame, editor = make_box(left, "Source Code (.txt)", readonly=False, width=38)
editor.insert("1.0", DEFAULT_CODE)
con_frame, console = make_box(left, "Errors & Output", wrap="word", width=38)
left.add(ed_frame, weight=3)
left.add(con_frame, weight=1)

notebook, tabs = ttk.Notebook(paned), {}
for name in ("MIPS", "Diff", "AST", "Lexer"):
    frame, tabs[name] = make_box(notebook, width=52)
    notebook.add(frame, text=f" {name} ")

right = ttk.Frame(paned)
opt_box = ttk.LabelFrame(right, text=" Optimizations ", padding=8)
opt_box.pack(fill="x", pady=(0, 8))
for f, (label, _) in {**AST_OPTS, **CODEGEN_OPTS, **MIPS_OPTS}.items():
    opt_vars[f] = tk.BooleanVar(value=False)
    ttk.Checkbutton(opt_box, text=label, variable=opt_vars[f], command=lambda k=f: sync_opts(k)).pack(anchor="w", pady=2)

stats_box = ttk.LabelFrame(right, text=" Stats ", padding=8)
stats_box.pack(fill="both", expand=True)
ttk.Label(stats_box, textvariable=stats_var, font=FONT, justify="left").pack(anchor="w")

paned.add(left, weight=35)
paned.add(notebook, weight=45)
paned.add(right, weight=20)
root.bind("<F5>", run_compiler)
root.mainloop()