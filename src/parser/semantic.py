"""Optional checks for the one-level integer language."""
from src.ast import ast_nodes as ast


class SemanticError(ValueError):
    pass


def fail(node, message):
    raise SemanticError(f"{message} at line {node.line}, column {node.column}")


def check(program):
    functions = {}
    scopes = [{}]

    def define(node, array=False):
        if node.name in scopes[-1]:
            fail(node, f"Duplicate declaration '{node.name}'")
        scopes[-1][node.name] = array

    def visit(node, owner=None):
        if isinstance(node, ast.FunctionDecl):
            scopes.append({})
            for param in node.params:
                define(ast.Var(param, node.line, node.column))
            for stmt in node.body:
                visit(stmt, node.name)
            scopes.pop()
            return
        if isinstance(node, (ast.VarDecl, ast.ArrayDecl)):
            if isinstance(node, ast.ArrayDecl) and node.size <= 0:
                fail(node, "Array size must be positive")
            if isinstance(node, ast.VarDecl):
                visit(node.init_expr, owner)
            define(node, isinstance(node, ast.ArrayDecl))
            return
        if isinstance(node, (ast.Var, ast.ArrayAccess)):
            for scope in reversed(scopes):
                if node.name in scope:
                    if scope[node.name] and isinstance(node, ast.Var):
                        fail(node, f"Array '{node.name}' requires an index")
                    if not scope[node.name] and isinstance(node, ast.ArrayAccess):
                        fail(node, f"Variable '{node.name}' is not an array")
                    break
            else:
                fail(node, f"Undeclared variable '{node.name}'")
        if isinstance(node, ast.FunctionCall):
            if owner not in (None, "main") or node.name == "main":
                fail(node, "Only one call level is supported")
            if node.name not in functions:
                fail(node, f"Unknown function '{node.name}'")
            if len(node.args) != len(functions[node.name].params):
                fail(node, f"Wrong argument count for '{node.name}'")
        if isinstance(node, ast.ReturnStmt) and owner is None:
            fail(node, "Return outside a function")
        if isinstance(node, ast.IfStmt):
            visit(node.condition, owner)
            for branch in (node.then_body, node.else_body):
                scopes.append({})
                for stmt in branch or []:
                    visit(stmt, owner)
                scopes.pop()
            return
        if isinstance(node, ast.ASTNode):
            local = isinstance(node, (ast.ForStmt, ast.WhileStmt))
            if local:
                scopes.append({})
            for value in vars(node).values():
                if isinstance(value, list):
                    for child in value:
                        visit(child, owner)
                elif isinstance(value, ast.ASTNode):
                    visit(value, owner)
            if local:
                scopes.pop()

    for stmt in program.functions:
        if isinstance(stmt, ast.FunctionDecl):
            if stmt.name == "main":
                fail(stmt, "Function name 'main' is reserved")
            if stmt.name in functions:
                fail(stmt, f"Duplicate function '{stmt.name}'")
            functions[stmt.name] = stmt
    for stmt in program.statements:
        visit(stmt)
    for function in program.functions:
        visit(function)
    return program


