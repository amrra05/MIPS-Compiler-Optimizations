import copy
import ctypes
import difflib
import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk

# =====================================================================
# 1. PHASE 1 HOOKS
# =====================================================================


def run_lexer(code):
    return [f"Line {i}: {line}" for i, line in enumerate(code.splitlines(), 1) if line.strip()]

def run_parser(tokens):
    return "Program\n  Assign(y = (x + 2) * 4)\n  Print(y)"

def run_codegen(ast, active_opts=None):
    return (
        ".data\nx: .word 3\ny: .word 0\n\n"
        ".text\nmain:\n"
        "    lw  $t0, x\n"
        "    li  $t1, 2\n"
        "    add $t2, $t0, $t1\n"
        "    li  $t3, 4\n"
        "    mul $t4, $t2, $t3\n"
        "    sw  $t4, y\n"
    )


# =====================================================================
# 2. PHASE 2 HOOKS
# =====================================================================
AST_OPTS = {
    "cf":   ("Constant Folding (cf)",   lambda ast: ast + "\n  # [cf applied]"),
    "dce":  ("Dead Code Elim (dce)",    lambda ast: ast + "\n  # [dce applied]"),
    "alg":  ("Algebraic Simp (alg)",    lambda ast: ast + "\n  # [alg applied]"),
    "sr":   ("Strength Reduction (sr)", lambda ast: ast + "\n  # [sr applied]"),
}

MIPS_OPTS = {
    "peep": ("Peephole (peep)",         lambda mips: mips.replace("    li  $t1, 2\n", "")),
    "ldst": ("Redundant Ld/St (ldst)",  lambda mips: mips.replace("    lw  $t0, x\n", "")),
}


# =====================================================================
# 3. PIPELINE RUNNER
# =====================================================================
def count_instructions(mips):
    lines = [l.split("#", 1)[0].strip() for l in mips.splitlines()]
    return sum(1 for l in lines if l and not l.startswith(".") and not l.endswith(":"))

def run_pipeline(code, selected_opts):
    try:
        tokens = run_lexer(code)
        ast = run_parser(tokens)
        baseline = run_codegen(ast, [])

        opt_ast = copy.deepcopy(ast)
        for f in selected_opts:
            if f in AST_OPTS:
                opt_ast = AST_OPTS[f][1](opt_ast)

        opt_mips = run_codegen(opt_ast, selected_opts) if selected_opts else baseline
        for f in selected_opts:
            if f in MIPS_OPTS:
                opt_mips = MIPS_OPTS[f][1](opt_mips)

        base_n, opt_n = count_instructions(baseline), count_instructions(opt_mips)
        saved = ((base_n - opt_n) / base_n * 100) if base_n else 0.0
        return {
            "ok": True,
            "tokens": "\n".join(map(str, tokens)) if isinstance(tokens, list) else str(tokens),
            "ast": str(opt_ast),
            "baseline": baseline,
            "mips": opt_mips,
            "log": f"Compiled OK.\nActive passes: {', '.join(selected_opts) or 'none'}",
            "stats": f"Baseline:  {base_n}\nOptimized: {opt_n}\nSaved:     {saved:.1f}%",
        }
    except Exception as e:
        return {"ok": False, "log": f"Error: {e}", "stats": "Baseline:  -\nOptimized: -\nSaved:     -"}


# =====================================================================
# 4. TKINTER UI
# =====================================================================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

FONT = ("Consolas", 10)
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
        open(path, "w", encoding="utf-8").write(editor.get("1.0", "end-1c"))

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
editor.insert("1.0", "int x = 3;\nint y;\ny = (x + 2) * 4;\nprint(y);\n")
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
for f, (label, _) in {**AST_OPTS, **MIPS_OPTS}.items():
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