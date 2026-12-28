class ASTNode:

    def __init__(self, line=0, column=0):
        self.line = line
        self.column = column

class Program(ASTNode):

    def __init__(self, functions, statements, line=1, column=1):
        super().__init__(line, column)
        self.functions = functions
        self.statements = statements

    def __repr__(self):
        return f'Program(functions={self.functions}, statements={self.statements})'

class FunctionDecl(ASTNode):

    def __init__(self, name, params, body, line=0, column=0):
        super().__init__(line, column)
        self.name = name
        self.params = params
        self.body = body

    def __repr__(self):
        return f'FunctionDecl(name={self.name!r}, params={self.params}, body={self.body})'

class FunctionCall(ASTNode):

    def __init__(self, name, args, line=0, column=0):
        super().__init__(line, column)
        self.name = name
        self.args = args

    def __repr__(self):
        return f'FunctionCall(name={self.name!r}, args={self.args})'

class ReturnStmt(ASTNode):

    def __init__(self, expr, line=0, column=0):
        super().__init__(line, column)
        self.expr = expr

    def __repr__(self):
        return f'ReturnStmt({self.expr})'

class VarDecl(ASTNode):

    def __init__(self, name, init_expr=None, line=0, column=0):
        super().__init__(line, column)
        self.name = name
        self.init_expr = init_expr

    def __repr__(self):
        return f'VarDecl(name={self.name!r}, init_expr={self.init_expr})'

class ArrayDecl(ASTNode):

    def __init__(self, name, size, line=0, column=0):
        super().__init__(line, column)
        self.name = name
        self.size = size

    def __repr__(self):
        return f'ArrayDecl(name={self.name!r}, size={self.size})'

class Assign(ASTNode):

    def __init__(self, target, expr, line=0, column=0):
        super().__init__(line, column)
        self.target = target
        self.expr = expr

    def __repr__(self):
        return f'Assign(target={self.target}, expr={self.expr})'

class IfStmt(ASTNode):

    def __init__(self, condition, then_body, else_body=None, line=0, column=0):
        super().__init__(line, column)
        self.condition = condition
        self.then_body = then_body
        self.else_body = else_body

    def __repr__(self):
        return f'IfStmt(condition={self.condition}, then={self.then_body}, else={self.else_body})'

class WhileStmt(ASTNode):

    def __init__(self, condition, body, line=0, column=0):
        super().__init__(line, column)
        self.condition = condition
        self.body = body

    def __repr__(self):
        return f'WhileStmt(condition={self.condition}, body={self.body})'

class ForStmt(ASTNode):

    def __init__(self, init, condition, update, body, line=0, column=0):
        super().__init__(line, column)
        self.init = init
        self.condition = condition
        self.update = update
        self.body = body

    def __repr__(self):
        return f'ForStmt(init={self.init}, condition={self.condition}, update={self.update}, body={self.body})'

class PrintStmt(ASTNode):

    def __init__(self, expr, line=0, column=0):
        super().__init__(line, column)
        self.expr = expr

    def __repr__(self):
        return f'PrintStmt({self.expr})'

class Ternary(ASTNode):

    def __init__(self, condition, true_expr, false_expr, line=0, column=0):
        super().__init__(line, column)
        self.condition = condition
        self.true_expr = true_expr
        self.false_expr = false_expr

    def __repr__(self):
        return f'Ternary(cond={self.condition}, true={self.true_expr}, false={self.false_expr})'

class BinOp(ASTNode):

    def __init__(self, op, left, right, line=0, column=0):
        super().__init__(line, column)
        self.op = op
        self.left = left
        self.right = right

    def __repr__(self):
        return f'{self.__class__.__name__}({self.left}, {self.right})'

class Add(BinOp):

    def __init__(self, left, right, line=0, column=0):
        super().__init__('+', left, right, line, column)

class Sub(BinOp):

    def __init__(self, left, right, line=0, column=0):
        super().__init__('-', left, right, line, column)

class Mul(BinOp):

    def __init__(self, left, right, line=0, column=0):
        super().__init__('*', left, right, line, column)

class RelOp(BinOp):

    def __init__(self, op, left, right, line=0, column=0):
        super().__init__(op, left, right, line, column)

    def __repr__(self):
        return f'RelOp({self.op!r}, {self.left}, {self.right})'

class Var(ASTNode):

    def __init__(self, name, line=0, column=0):
        super().__init__(line, column)
        self.name = name

    def __repr__(self):
        return f'Var({self.name!r})'

class ArrayAccess(ASTNode):

    def __init__(self, name, index, line=0, column=0):
        super().__init__(line, column)
        self.name = name
        self.index = index

    def __repr__(self):
        return f'ArrayAccess({self.name!r}, {self.index})'

class Const(ASTNode):

    def __init__(self, value, line=0, column=0):
        super().__init__(line, column)
        self.value = int(value)

    def __repr__(self):
        return f'Const({self.value})'

