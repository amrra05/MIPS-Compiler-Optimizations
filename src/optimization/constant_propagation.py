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


def _collect_assigned_vars_in_stmts(stmts) -> set:
    assigned = set()
    for stmt in stmts or []:
        assigned.update(_collect_assigned_vars_in_stmt(stmt))
    return assigned


def _collect_assigned_vars_in_stmt(stmt) -> set:
    if isinstance(stmt, VarDecl):
        return {stmt.name} if stmt.init_expr is not None else set()
    if isinstance(stmt, Assign):
        if isinstance(stmt.target, Var):
            return {stmt.target.name}
        return set()
    if isinstance(stmt, IfStmt):
        return _collect_assigned_vars_in_stmts(stmt.then_body) | _collect_assigned_vars_in_stmts(
            stmt.else_body
        )
    if isinstance(stmt, WhileStmt):
        return _collect_assigned_vars_in_stmts(stmt.body)
    if isinstance(stmt, ForStmt):
        vars_set = set()
        if stmt.init is not None:
            vars_set.update(_collect_assigned_vars_in_stmt(stmt.init))
        if stmt.update is not None:
            vars_set.update(_collect_assigned_vars_in_stmt(stmt.update))
        vars_set.update(_collect_assigned_vars_in_stmts(stmt.body))
        return vars_set
    return set()


def _prop_expr(expr, env: dict):
    if expr is None:
        return None

    if isinstance(expr, Const):
        return Const(expr.value, expr.line, expr.column)

    if isinstance(expr, Var):
        if expr.name in env and env[expr.name] is not None:
            return Const(env[expr.name], expr.line, expr.column)
        return Var(expr.name, expr.line, expr.column)

    if isinstance(expr, ArrayAccess):
        return ArrayAccess(expr.name, _prop_expr(expr.index, env), expr.line, expr.column)

    if isinstance(expr, FunctionCall):
        return FunctionCall(
            expr.name, [_prop_expr(a, env) for a in expr.args], expr.line, expr.column
        )

    if isinstance(expr, Ternary):
        return Ternary(
            _prop_expr(expr.condition, env),
            _prop_expr(expr.true_expr, env),
            _prop_expr(expr.false_expr, env),
            expr.line,
            expr.column,
        )

    if isinstance(expr, Add):
        return Add(
            _prop_expr(expr.left, env), _prop_expr(expr.right, env), expr.line, expr.column
        )

    if isinstance(expr, Sub):
        return Sub(
            _prop_expr(expr.left, env), _prop_expr(expr.right, env), expr.line, expr.column
        )

    if isinstance(expr, Mul):
        return Mul(
            _prop_expr(expr.left, env), _prop_expr(expr.right, env), expr.line, expr.column
        )

    if isinstance(expr, RelOp):
        return RelOp(
            expr.op,
            _prop_expr(expr.left, env),
            _prop_expr(expr.right, env),
            expr.line,
            expr.column,
        )

    return expr


def _prop_stmt_list(stmts, env: dict) -> list:
    result = []
    for stmt in stmts:
        new_stmt, env = _prop_stmt(stmt, env)
        result.append(new_stmt)
    return result


def _prop_stmt(stmt, env: dict):
    env = dict(env)

    if isinstance(stmt, VarDecl):
        new_init = _prop_expr(stmt.init_expr, env) if stmt.init_expr is not None else None
        if isinstance(new_init, Const):
            env[stmt.name] = new_init.value
        else:
            env.pop(stmt.name, None)
        return VarDecl(stmt.name, new_init, stmt.line, stmt.column), env

    if isinstance(stmt, ArrayDecl):
        return ArrayDecl(stmt.name, stmt.size, stmt.line, stmt.column), env

    if isinstance(stmt, Assign):
        new_expr = _prop_expr(stmt.expr, env)
        if isinstance(stmt.target, Var):
            new_target = Var(stmt.target.name, stmt.target.line, stmt.target.column)
            if isinstance(new_expr, Const):
                env[stmt.target.name] = new_expr.value
            else:
                env.pop(stmt.target.name, None)
            return Assign(new_target, new_expr, stmt.line, stmt.column), env

        if isinstance(stmt.target, ArrayAccess):
            new_target = ArrayAccess(
                stmt.target.name,
                _prop_expr(stmt.target.index, env),
                stmt.target.line,
                stmt.target.column,
            )
            return Assign(new_target, new_expr, stmt.line, stmt.column), env

    if isinstance(stmt, IfStmt):
        new_cond = _prop_expr(stmt.condition, env)
        then_body = _prop_stmt_list(stmt.then_body, dict(env))
        else_body = (
            _prop_stmt_list(stmt.else_body, dict(env))
            if stmt.else_body is not None
            else None
        )
        # Invalidate any variable modified in either branch since control flow is dynamic
        modified = _collect_assigned_vars_in_stmts(stmt.then_body) | _collect_assigned_vars_in_stmts(
            stmt.else_body
        )
        for v in modified:
            env.pop(v, None)
        return IfStmt(new_cond, then_body, else_body, stmt.line, stmt.column), env

    if isinstance(stmt, WhileStmt):
        # Variables mutated in loop body cannot safely be assumed constant across iterations
        loop_modified = _collect_assigned_vars_in_stmts(stmt.body)
        loop_env = {k: v for k, v in env.items() if k not in loop_modified}
        new_cond = _prop_expr(stmt.condition, loop_env)
        new_body = _prop_stmt_list(stmt.body, dict(loop_env))
        for v in loop_modified:
            env.pop(v, None)
        return WhileStmt(new_cond, new_body, stmt.line, stmt.column), env

    if isinstance(stmt, ForStmt):
        new_init = None
        if stmt.init is not None:
            new_init, env = _prop_stmt(stmt.init, env)
        loop_modified = set()
        if stmt.update is not None:
            loop_modified.update(_collect_assigned_vars_in_stmt(stmt.update))
        loop_modified.update(_collect_assigned_vars_in_stmts(stmt.body))
        loop_env = {k: v for k, v in env.items() if k not in loop_modified}
        new_cond = _prop_expr(stmt.condition, loop_env) if stmt.condition is not None else None
        new_update = None
        if stmt.update is not None:
            new_update, _ = _prop_stmt(stmt.update, dict(loop_env))
        new_body = _prop_stmt_list(stmt.body, dict(loop_env))
        for v in loop_modified:
            env.pop(v, None)
        return ForStmt(new_init, new_cond, new_update, new_body, stmt.line, stmt.column), env

    if isinstance(stmt, PrintStmt):
        return PrintStmt(_prop_expr(stmt.expr, env), stmt.line, stmt.column), env

    if isinstance(stmt, ReturnStmt):
        return ReturnStmt(_prop_expr(stmt.expr, env), stmt.line, stmt.column), env

    return stmt, env


def constant_propagation(node):
    """Replace variable reads with known constant values when safe across scopes/reassignments."""
    if isinstance(node, Program):
        funcs = [constant_propagation(fn) for fn in node.functions]
        stmts = _prop_stmt_list(node.statements, {})
        return Program(funcs, stmts, node.line, node.column)

    if isinstance(node, FunctionDecl):
        # Function parameters are unknown at entry; isolate scope per function
        body = _prop_stmt_list(node.body, {})
        return FunctionDecl(node.name, list(node.params), body, node.line, node.column)

    new_stmt, _ = _prop_stmt(node, {})
    return new_stmt
