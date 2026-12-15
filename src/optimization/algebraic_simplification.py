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


def _has_function_call(expr) -> bool:
    if expr is None:
        return False
    if isinstance(expr, FunctionCall):
        return True
    if isinstance(expr, (Const, Var, ArrayDecl)):
        return False
    if isinstance(expr, ArrayAccess):
        return _has_function_call(expr.index)
    if isinstance(expr, Ternary):
        return (
            _has_function_call(expr.condition)
            or _has_function_call(expr.true_expr)
            or _has_function_call(expr.false_expr)
        )
    if isinstance(expr, (Add, Sub, Mul, RelOp)):
        return _has_function_call(expr.left) or _has_function_call(expr.right)
    return False


def _simp_expr(expr):
    if expr is None:
        return None

    if isinstance(expr, Const):
        return Const(expr.value, expr.line, expr.column)

    if isinstance(expr, Var):
        return Var(expr.name, expr.line, expr.column)

    if isinstance(expr, ArrayAccess):
        return ArrayAccess(expr.name, _simp_expr(expr.index), expr.line, expr.column)

    if isinstance(expr, FunctionCall):
        return FunctionCall(
            expr.name, [_simp_expr(a) for a in expr.args], expr.line, expr.column
        )

    if isinstance(expr, Ternary):
        return Ternary(
            _simp_expr(expr.condition),
            _simp_expr(expr.true_expr),
            _simp_expr(expr.false_expr),
            expr.line,
            expr.column,
        )

    if isinstance(expr, Add):
        left = _simp_expr(expr.left)
        right = _simp_expr(expr.right)
        # x + 0 -> x
        if isinstance(right, Const) and right.value == 0:
            return left
        # 0 + x -> x
        if isinstance(left, Const) and left.value == 0:
            return right
        return Add(left, right, expr.line, expr.column)

    if isinstance(expr, Sub):
        left = _simp_expr(expr.left)
        right = _simp_expr(expr.right)
        # x - 0 -> x
        if isinstance(right, Const) and right.value == 0:
            return left
        # x - x -> 0 (when both are the same variable)
        if isinstance(left, Var) and isinstance(right, Var) and left.name == right.name:
            return Const(0, expr.line, expr.column)
        return Sub(left, right, expr.line, expr.column)

    if isinstance(expr, Mul):
        left = _simp_expr(expr.left)
        right = _simp_expr(expr.right)
        # x * 1 -> x
        if isinstance(right, Const) and right.value == 1:
            return left
        # 1 * x -> x
        if isinstance(left, Const) and left.value == 1:
            return right
        # x * 0 -> 0 (only if left has no side-effecting function call)
        if isinstance(right, Const) and right.value == 0 and not _has_function_call(left):
            return Const(0, expr.line, expr.column)
        # 0 * x -> 0 (only if right has no side-effecting function call)
        if isinstance(left, Const) and left.value == 0 and not _has_function_call(right):
            return Const(0, expr.line, expr.column)
        return Mul(left, right, expr.line, expr.column)

    if isinstance(expr, RelOp):
        return RelOp(
            expr.op, _simp_expr(expr.left), _simp_expr(expr.right), expr.line, expr.column
        )

    return expr


def _simp_stmt(stmt):
    if isinstance(stmt, VarDecl):
        init = _simp_expr(stmt.init_expr) if stmt.init_expr is not None else None
        return VarDecl(stmt.name, init, stmt.line, stmt.column)

    if isinstance(stmt, ArrayDecl):
        return ArrayDecl(stmt.name, stmt.size, stmt.line, stmt.column)

    if isinstance(stmt, Assign):
        return Assign(
            _simp_expr(stmt.target), _simp_expr(stmt.expr), stmt.line, stmt.column
        )

    if isinstance(stmt, IfStmt):
        cond = _simp_expr(stmt.condition)
        then_body = [_simp_stmt(s) for s in stmt.then_body]
        else_body = (
            [_simp_stmt(s) for s in stmt.else_body]
            if stmt.else_body is not None
            else None
        )
        return IfStmt(cond, then_body, else_body, stmt.line, stmt.column)

    if isinstance(stmt, WhileStmt):
        return WhileStmt(
            _simp_expr(stmt.condition),
            [_simp_stmt(s) for s in stmt.body],
            stmt.line,
            stmt.column,
        )

    if isinstance(stmt, ForStmt):
        init = _simp_stmt(stmt.init) if stmt.init is not None else None
        cond = _simp_expr(stmt.condition) if stmt.condition is not None else None
        update = _simp_stmt(stmt.update) if stmt.update is not None else None
        body = [_simp_stmt(s) for s in stmt.body]
        return ForStmt(init, cond, update, body, stmt.line, stmt.column)

    if isinstance(stmt, PrintStmt):
        return PrintStmt(_simp_expr(stmt.expr), stmt.line, stmt.column)

    if isinstance(stmt, ReturnStmt):
        return ReturnStmt(_simp_expr(stmt.expr), stmt.line, stmt.column)

    return stmt


def algebraic_simplification(node):
    """Apply safe arithmetic identities (+0, -0, -x, *1, *0) on the AST."""
    if isinstance(node, Program):
        funcs = [algebraic_simplification(fn) for fn in node.functions]
        stmts = [_simp_stmt(s) for s in node.statements]
        return Program(funcs, stmts, node.line, node.column)

    if isinstance(node, FunctionDecl):
        body = [_simp_stmt(s) for s in node.body]
        return FunctionDecl(node.name, list(node.params), body, node.line, node.column)

    return _simp_stmt(node)
