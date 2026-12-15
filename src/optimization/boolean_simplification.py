from src.ast.ast_nodes import (
    Program,
    FunctionDecl,
    VarDecl,
    ArrayDecl,
    Assign,
    IfStmt,
    WhileStmt,
    ForStmt,
    PrintStmt,
    ReturnStmt,
    Ternary,
    Add,
    Sub,
    Mul,
    RelOp,
    Var,
    ArrayAccess,
    Const,
    FunctionCall,
)


def _clone_expr(expr):
    if expr is None:
        return None
    if isinstance(expr, Const):
        return Const(expr.value, expr.line, expr.column)
    if isinstance(expr, Var):
        return Var(expr.name, expr.line, expr.column)
    if isinstance(expr, ArrayAccess):
        return ArrayAccess(expr.name, _clone_expr(expr.index), expr.line, expr.column)
    if isinstance(expr, FunctionCall):
        return FunctionCall(
            expr.name, [_clone_expr(a) for a in expr.args], expr.line, expr.column
        )
    if isinstance(expr, Ternary):
        return Ternary(
            _clone_expr(expr.condition),
            _clone_expr(expr.true_expr),
            _clone_expr(expr.false_expr),
            expr.line,
            expr.column,
        )
    if isinstance(expr, Add):
        return Add(_clone_expr(expr.left), _clone_expr(expr.right), expr.line, expr.column)
    if isinstance(expr, Sub):
        return Sub(_clone_expr(expr.left), _clone_expr(expr.right), expr.line, expr.column)
    if isinstance(expr, Mul):
        return Mul(_clone_expr(expr.left), _clone_expr(expr.right), expr.line, expr.column)
    if isinstance(expr, RelOp):
        return RelOp(
            expr.op, _clone_expr(expr.left), _clone_expr(expr.right), expr.line, expr.column
        )
    return expr


def _clone_stmt(stmt):
    if isinstance(stmt, VarDecl):
        init = _clone_expr(stmt.init_expr) if stmt.init_expr is not None else None
        return VarDecl(stmt.name, init, stmt.line, stmt.column)
    if isinstance(stmt, ArrayDecl):
        return ArrayDecl(stmt.name, stmt.size, stmt.line, stmt.column)
    if isinstance(stmt, Assign):
        return Assign(
            _clone_expr(stmt.target), _clone_expr(stmt.expr), stmt.line, stmt.column
        )
    if isinstance(stmt, IfStmt):
        return IfStmt(
            _clone_expr(stmt.condition),
            [_clone_stmt(s) for s in stmt.then_body],
            [_clone_stmt(s) for s in stmt.else_body] if stmt.else_body is not None else None,
            stmt.line,
            stmt.column,
        )
    if isinstance(stmt, WhileStmt):
        return WhileStmt(
            _clone_expr(stmt.condition),
            [_clone_stmt(s) for s in stmt.body],
            stmt.line,
            stmt.column,
        )
    if isinstance(stmt, ForStmt):
        return ForStmt(
            _clone_stmt(stmt.init) if stmt.init is not None else None,
            _clone_expr(stmt.condition) if stmt.condition is not None else None,
            _clone_stmt(stmt.update) if stmt.update is not None else None,
            [_clone_stmt(s) for s in stmt.body],
            stmt.line,
            stmt.column,
        )
    if isinstance(stmt, PrintStmt):
        return PrintStmt(_clone_expr(stmt.expr), stmt.line, stmt.column)
    if isinstance(stmt, ReturnStmt):
        return ReturnStmt(_clone_expr(stmt.expr), stmt.line, stmt.column)
    return stmt


def boolean_simplification(node):
    """Not applicable to this language: AST/lexer/parser lack boolean literals and and/or/not."""
    if isinstance(node, Program):
        return Program(
            [boolean_simplification(fn) for fn in node.functions],
            [_clone_stmt(s) for s in node.statements],
            node.line,
            node.column,
        )
    if isinstance(node, FunctionDecl):
        return FunctionDecl(
            node.name,
            list(node.params),
            [_clone_stmt(s) for s in node.body],
            node.line,
            node.column,
        )
    return _clone_stmt(node)
