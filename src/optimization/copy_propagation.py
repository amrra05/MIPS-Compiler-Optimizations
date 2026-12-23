
import copy
from src.ast.ast_nodes import (
    ASTNode, Program, FunctionDecl, FunctionCall,
    VarDecl, Assign, Var, Const,
    IfStmt, WhileStmt, ForStmt,
    ReturnStmt, PrintStmt, ArrayDecl, ArrayAccess
)


def copy_propagation(program, stats=None):
    counts = stats if stats is not None else {}

    def hit(kind, node):
        counts[kind] = counts.get(kind, 0) + 1
        return node

    def replace_vars(node, copies):
        if isinstance(node, Var):
            if node.name in copies:
                return hit(
                    "variable replacement",
                    copy.deepcopy(copies[node.name])
                )
            return node

        if isinstance(node, FunctionCall):
            node.args = [replace_vars(arg, copies) for arg in node.args]
            return node

        if isinstance(node, ArrayAccess):
            node.index = replace_vars(node.index, copies)
            return node

        if isinstance(node, ASTNode):
            for key, value in vars(node).items():
                if isinstance(value, ASTNode):
                    setattr(node, key, replace_vars(value, copies))
                elif isinstance(value, list):
                    setattr(
                        node,
                        key,
                        [
                            replace_vars(item, copies)
                            if isinstance(item, ASTNode) else item
                            for item in value
                        ]
                    )

        return node

    def process_statements(statements, copies):
        result = []

        for stmt in statements:

            if isinstance(stmt, VarDecl):
                if stmt.init_expr is not None:
                    stmt.init_expr = replace_vars(stmt.init_expr, copies)

                    if isinstance(stmt.init_expr, (Var, Const)):
                        copies[stmt.name] = copy.deepcopy(stmt.init_expr)

                result.append(stmt)

            elif isinstance(stmt, Assign):
                stmt.expr = replace_vars(stmt.expr, copies)

                copies.pop(stmt.target, None)

                if isinstance(stmt.expr, (Var, Const)):
                    copies[stmt.target] = copy.deepcopy(stmt.expr)

                result.append(stmt)

            elif isinstance(stmt, IfStmt):
                stmt.condition = replace_vars(stmt.condition, copies)

                then_copies = copies.copy()
                else_copies = copies.copy()

                stmt.then_body = process_statements(
                    stmt.then_body, then_copies
                )

                if stmt.else_body is not None:
                    stmt.else_body = process_statements(
                        stmt.else_body, else_copies
                    )

                copies.clear()

                for name in then_copies.keys() & else_copies.keys():
                    if repr(then_copies[name]) == repr(else_copies[name]):
                        copies[name] = then_copies[name]

                result.append(stmt)

            elif isinstance(stmt, WhileStmt):
                stmt.condition = replace_vars(stmt.condition, copies)

                loop_copies = copies.copy()
                stmt.body = process_statements(stmt.body, loop_copies)

                copies.clear()

                result.append(stmt)

            elif isinstance(stmt, ForStmt):
                if stmt.init is not None:
                    init_result = process_statements(
                        [stmt.init], copies
                    )
                    stmt.init = init_result[0]

                stmt.condition = replace_vars(stmt.condition, copies)

                if stmt.update is not None:
                    stmt.update = replace_vars(stmt.update, copies)

                loop_copies = copies.copy()
                stmt.body = process_statements(stmt.body, loop_copies)

                copies.clear()

                result.append(stmt)

            else:
                result.append(replace_vars(stmt, copies))

                if isinstance(stmt, FunctionCall):
                    copies.clear()

        return result

    program = copy.deepcopy(program)

    if isinstance(program, Program):
        program.statements = process_statements(
            program.statements, {}
        )

        for function in program.functions:
            if isinstance(function, FunctionDecl):
                function.body = process_statements(
                    function.body, {}
                )

    return program
