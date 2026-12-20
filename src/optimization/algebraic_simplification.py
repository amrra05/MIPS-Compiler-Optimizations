import copy
from src.ast.ast_nodes import ASTNode, Add, Sub, Mul, Const, FunctionCall

def _is_const(node, val):
    return isinstance(node, Const) and node.value == val

def _is_pure(node):
    if isinstance(node, FunctionCall):
        return False
    if isinstance(node, ASTNode):
        return all(_is_pure(v) for v in vars(node).values())
    if isinstance(node, list):
        return all(_is_pure(x) for x in node)
    return True

def _same(a, b):
    if repr(a) == repr(b):
        return True
    if type(a) is type(b) and isinstance(a, (Add, Mul)):
        return (_same(a.left, b.left) and _same(a.right, b.right)) or (
            _same(a.left, b.right) and _same(a.right, b.left)
        )
    return False

def algebraic_simplify(program, stats=None):
    counts = stats if stats is not None else {}
    def hit(kind, node):
        counts[kind] = counts.get(kind, 0) + 1
        return node

    def walk(node):
        for k, v in vars(node).items():
            if isinstance(v, ASTNode):
                setattr(node, k, walk(v))
            elif isinstance(v, list):
                setattr(node, k, [walk(x) if isinstance(x, ASTNode) else x for x in v])

        if isinstance(node, Add):
            if _is_const(node.right, 0): return hit("x + 0", node.left)
            if _is_const(node.left, 0):  return hit("0 + x", node.right)
        elif isinstance(node, Sub):
            if _is_const(node.right, 0): return hit("x - 0", node.left)
            if _is_pure(node.left) and _same(node.left, node.right):
                 return hit("x - x", Const(0, node.line, node.column))
        elif isinstance(node, Mul):
            if _is_const(node.right, 1): return hit("x * 1", node.left)
            if _is_const(node.left, 1):  return hit("1 * x", node.right)
            if _is_const(node.right, 0) and _is_pure(node.left):
                return hit("x * 0", Const(0, node.line, node.column))
            if _is_const(node.left, 0) and _is_pure(node.right):
                return hit("0 * x", Const(0, node.line, node.column))
        return node

    return walk(copy.deepcopy(program))