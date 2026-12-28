"""Recursive descent parser for the integer language."""
from src.lexer.token import Token
from src.ast.ast_nodes import (
    Program, FunctionDecl, FunctionCall, ReturnStmt, VarDecl, ArrayDecl,
    Assign, IfStmt, WhileStmt, ForStmt, PrintStmt, Ternary, Add, Sub,
    Mul, RelOp, Var, ArrayAccess, Const,
)
from .semantic import check


def at(token):
    return token.line, token.column


class Parser:
    def __init__(self, tokens):
        self.tokens = list(tokens)
        self.pos = 0
        # The team lexer returns no EOF token. Use the last token's end.
        if not self.tokens:
            self.tokens.append(Token("EOF", "", 1, 1))
        elif self.tokens[-1].type != "EOF":
            last = self.tokens[-1]
            self.tokens.append(Token("EOF", "", last.line, last.column + len(last.value)))

    @property
    def current(self):
        return self.tokens[self.pos]

    def error(self, expected):
        t = self.current
        found = "end of input" if t.type == "EOF" else repr(t.value)
        raise SyntaxError(f"Expected {expected}, got {found} at line {t.line}, column {t.column}")

    def take(self):
        t = self.current
        self.pos += 1
        return t

    def match(self, value):
        if self.current.value == value:
            return self.take()
        return None

    def expect(self, value):
        return self.match(value) or self.error(repr(value))

    def require(self, kind):
        if self.current.type != kind:
            self.error(kind.lower())
        return self.take()

    def parse(self):
        start = self.current
        items = []
        while self.current.type != "EOF":
            if self.current.value == "int":
                items.append(self.declaration(top_level=True))
            else:
                items.append(self.statement())
        functions = [item for item in items if isinstance(item, FunctionDecl)]
        statements = [item for item in items if not isinstance(item, FunctionDecl)]
        return check(Program(functions, statements, *at(start)))

    def declaration(self, top_level=False):
        start = self.expect("int")
        name = self.require("IDENTIFIER").value
        if top_level and self.match("("):
            params = []
            if self.current.value != ")":
                while True:
                    self.expect("int")
                    params.append(self.require("IDENTIFIER"))
                    if not self.match(","):
                        break
            self.expect(")")
            return FunctionDecl(name, [p.value for p in params], self.block(), *at(start))
        size = init = None
        if self.match("["):
            size = int(self.require("NUMBER").value)
            self.expect("]")
        elif self.match("="):
            init = self.expression()
        self.expect(";")
        if size is not None:
            return ArrayDecl(name, size, *at(start))
        return VarDecl(name, init, *at(start))

    def block(self):
        self.expect("{")
        items = []
        while not self.match("}"):
            if self.current.type == "EOF":
                self.error("'}'")
            items.append(self.statement())
        return items

    def body(self):
        return self.block() if self.current.value == "{" else [self.statement()]

    def parenthesized(self):
        self.expect("(")
        expr = self.expression()
        self.expect(")")
        return expr

    def statement(self):
        t = self.current
        if t.value == "int":
            return self.declaration()
        if self.match("if"):
            cond = self.parenthesized()
            yes = self.body()
            no = self.body() if self.match("else") else None
            return IfStmt(cond, yes, no, *at(t))
        if self.match("while"):
            return WhileStmt(self.parenthesized(), self.body(), *at(t))
        if self.match("for"):
            self.expect("(")
            if self.current.value == "int":
                init = self.declaration()
            else:
                init = self.assignment()
                self.expect(";")
            cond = self.expression()
            self.expect(";")
            update = self.assignment()
            self.expect(")")
            return ForStmt(init, cond, update, self.body(), *at(t))
        if self.match("print"):
            result = PrintStmt(self.parenthesized(), *at(t))
        elif self.match("return"):
            result = ReturnStmt(self.expression(), *at(t))
        elif t.type == "IDENTIFIER":
            result = self.assignment()
        else:
            self.error("a statement")
        self.expect(";")
        return result

    def reference(self, name):
        if self.match("["):
            index = self.expression()
            self.expect("]")
            return ArrayAccess(name.value, index, *at(name))
        return Var(name.value, *at(name))

    def assignment(self):
        name = self.require("IDENTIFIER")
        target = self.reference(name)
        self.expect("=")
        return Assign(target, self.expression(), *at(name))

    # Lowest precedence first. Ternary groups right, arithmetic groups left.
    def expression(self):
        cond = self.binary(0)
        question = self.match("?")
        if not question:
            return cond
        yes = self.expression()
        self.expect(":")
        return Ternary(cond, yes, self.expression(), *at(question))

    levels = (("==", "!="), ("<", ">", "<=", ">="), ("+", "-"), ("*",))

    def binary(self, level):
        if level == len(self.levels):
            return self.primary()
        left = self.binary(level + 1)
        while self.current.value in self.levels[level]:
            op = self.take()
            right = self.binary(level + 1)
            operation = {"+": Add, "-": Sub, "*": Mul}.get(op.value)
            if operation:
                left = operation(left, right, *at(op))
            else:
                left = RelOp(op.value, left, right, *at(op))
        return left

    def primary(self):
        t = self.current
        if self.match("-"):
            return Sub(Const(0, *at(t)), self.primary(), *at(t))
        if t.value == "(":
            return self.parenthesized()
        if t.type == "NUMBER":
            return Const(int(self.take().value), *at(t))
        if t.type != "IDENTIFIER":
            self.error("an expression")
        name = self.take()
        if not self.match("("):
            return self.reference(name)
        args = []
        if self.current.value != ")":
            while True:
                args.append(self.expression())
                if not self.match(","):
                    break
        self.expect(")")
        return FunctionCall(name.value, args, *at(name))


