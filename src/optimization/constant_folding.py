from src.ast.ast_nodes import (
    Program,
    FunctionDecl,
    FunctionCall,
    ReturnStmt,
    VarDecl,
    ArrayDecl,
    Assign,
    IfStmt,
    WhileStmt,
    ForStmt,
    PrintStmt,
    Ternary,
    Add,
    Sub,
    Mul,
    RelOp,
    Var,
    ArrayAccess,
    Const,
)


def _eval_relop(op: str, left_val: int, right_val: int) -> int:
    if op == "<":
        result = left_val < right_val
    elif op == ">":
        result = left_val > right_val
    elif op == "<=":
        result = left_val <= right_val
    elif op == ">=":
        result = left_val >= right_val
    elif op == "==":
        result = left_val == right_val
    elif op == "!=":
        result = left_val != right_val
    else:
        raise ValueError(f"Unsupported relational operator: {op}")
    return 1 if result else 0


def _fold_expr(expr):
    if expr is None:
        return None

    if isinstance(expr, Const):
        return Const(expr.value, expr.line, expr.column)

    if isinstance(expr, Var):
        return Var(expr.name, expr.line, expr.column)

    if isinstance(expr, ArrayAccess):
        new_idx = _fold_expr(expr.index)
        return ArrayAccess(expr.name, new_idx, expr.line, expr.column)

    if isinstance(expr, FunctionCall):
        new_args = [_fold_expr(arg) for arg in expr.args]
        return FunctionCall(expr.name, new_args, expr.line, expr.column)

    if isinstance(expr, Ternary):
        cond = _fold_expr(expr.condition)
        t_expr = _fold_expr(expr.true_expr)
        f_expr = _fold_expr(expr.false_expr)
        if isinstance(cond, Const):
            return t_expr if cond.value != 0 else f_expr
        return Ternary(cond, t_expr, f_expr, expr.line, expr.column)

    if isinstance(expr, Add):
        left = _fold_expr(expr.left)
        right = _fold_expr(expr.right)
        if isinstance(left, Const) and isinstance(right, Const):
            return Const(left.value + right.value, expr.line, expr.column)
        return Add(left, right, expr.line, expr.column)

    if isinstance(expr, Sub):
        left = _fold_expr(expr.left)
        right = _fold_expr(expr.right)
        if isinstance(left, Const) and isinstance(right, Const):
            return Const(left.value - right.value, expr.line, expr.column)
        return Sub(left, right, expr.line, expr.column)

    if isinstance(expr, Mul):
        left = _fold_expr(expr.left)
        right = _fold_expr(expr.right)
        if isinstance(left, Const) and isinstance(right, Const):
            return Const(left.value * right.value, expr.line, expr.column)
        return Mul(left, right, expr.line, expr.column)

    if isinstance(expr, RelOp):
        left = _fold_expr(expr.left)
        right = _fold_expr(expr.right)
        if isinstance(left, Const) and isinstance(right, Const):
            val = _eval_relop(expr.op, left.value, right.value)
            return Const(val, expr.line, expr.column)
        return RelOp(expr.op, left, right, expr.line, expr.column)

    return expr


def _fold_stmt(stmt):
    if isinstance(stmt, VarDecl):
        init = _fold_expr(stmt.init_expr) if stmt.init_expr is not None else None
        return VarDecl(stmt.name, init, stmt.line, stmt.column)

    if isinstance(stmt, ArrayDecl):
        return ArrayDecl(stmt.name, stmt.size, stmt.line, stmt.column)

    if isinstance(stmt, Assign):
        target = _fold_expr(stmt.target)
        expr = _fold_expr(stmt.expr)
        return Assign(target, expr, stmt.line, stmt.column)

    if isinstance(stmt, IfStmt):
        cond = _fold_expr(stmt.condition)
        then_body = [_fold_stmt(s) for s in stmt.then_body]
        else_body = (
            [_fold_stmt(s) for s in stmt.else_body]
            if stmt.else_body is not None
            else None
        )
        return IfStmt(cond, then_body, else_body, stmt.line, stmt.column)

    if isinstance(stmt, WhileStmt):
        cond = _fold_expr(stmt.condition)
        body = [_fold_stmt(s) for s in stmt.body]
        return WhileStmt(cond, body, stmt.line, stmt.column)

    if isinstance(stmt, ForStmt):
        init = _fold_stmt(stmt.init) if stmt.init is not None else None
        cond = _fold_expr(stmt.condition) if stmt.condition is not None else None
        update = _fold_stmt(stmt.update) if stmt.update is not None else None
        body = [_fold_stmt(s) for s in stmt.body]
        return ForStmt(init, cond, update, body, stmt.line, stmt.column)

    if isinstance(stmt, PrintStmt):
        return PrintStmt(_fold_expr(stmt.expr), stmt.line, stmt.column)

    if isinstance(stmt, ReturnStmt):
        return ReturnStmt(_fold_expr(stmt.expr), stmt.line, stmt.column)

    return stmt


def constant_folding(node):
    """Fold constant arithmetic/relational expressions and constant-condition ternaries."""
    if isinstance(node, Program):
        funcs = [constant_folding(fn) for fn in node.functions]
        stmts = [_fold_stmt(s) for s in node.statements]
        return Program(funcs, stmts, node.line, node.column)

    if isinstance(node, FunctionDecl):
        body = [_fold_stmt(s) for s in node.body]
        return FunctionDecl(node.name, list(node.params), body, node.line, node.column)

    return _fold_stmt(node)
