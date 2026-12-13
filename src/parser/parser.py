from src.ast.ast_nodes import Program, FunctionDecl, FunctionCall, ReturnStmt, VarDecl, ArrayDecl, Assign, IfStmt, WhileStmt, ForStmt, PrintStmt, Ternary, Add, Sub, Mul, RelOp, Var, ArrayAccess, Const

class ParseError(Exception):

    def __init__(self, message, line, column=0):
        loc = f'line {line}, column {column}' if column else f'line {line}'
        super().__init__(f'Error at {loc}: {message}')
        self.line = line
        self.column = column

class Parser:

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.scopes = [{}]
        self.in_function = False

    def _is_at_end(self):
        return self.pos >= len(self.tokens)

    def _current(self):
        if self._is_at_end():
            return None
        return self.tokens[self.pos]

    def _peek(self, offset=1):
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return None
        return self.tokens[idx]

    def _last_location(self):
        if self.tokens:
            last = self.tokens[-1]
            return (last.line, getattr(last, 'column', 0))
        return (1, 1)

    def _check(self, token_type, value=None):
        tok = self._current()
        if tok is None:
            return False
        if tok.type != token_type:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def _consume(self, expected_type=None, expected_value=None):
        tok = self._current()
        if tok is None:
            (line, col) = self._last_location()
            expected = expected_value if expected_value else expected_type
            raise ParseError(f"Unexpected end of input, expected '{expected}'", line, col)
        if expected_type and tok.type != expected_type:
            expected = expected_value if expected_value else expected_type
            raise ParseError(f"Expected '{expected}', got '{tok.type}' ('{tok.value}')", tok.line, getattr(tok, 'column', 0))
        if expected_value is not None and tok.value != expected_value:
            raise ParseError(f"Expected '{expected_value}', got '{tok.value}'", tok.line, getattr(tok, 'column', 0))
        self.pos += 1
        return tok

    def _enter_scope(self):
        self.scopes.append({})

    def _exit_scope(self):
        self.scopes.pop()

    def _declare_symbol(self, name, kind, line, column=0):
        if name in self.scopes[-1]:
            raise ParseError(f"Redeclaration of '{name}'", line, column)
        self.scopes[-1][name] = kind

    def _lookup_symbol(self, name, line, column=0):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise ParseError(f"Undeclared identifier '{name}'", line, column)

    def parse(self):
        functions = []
        statements = []
        while not self._is_at_end():
            if self._check('KEYWORD', 'int') and self._peek(1) is not None and (self._peek(1).type == 'IDENTIFIER') and (self._peek(2) is not None) and (self._peek(2).type == 'LEFT_PAREN'):
                functions.append(self.parse_function())
            else:
                statements.append(self.parse_statement())
        return Program(functions, statements, line=1, column=1)

    def parse_function(self):
        start_tok = self._consume('KEYWORD', 'int')
        name_tok = self._consume('IDENTIFIER')
        col = getattr(name_tok, 'column', 0)
        self._declare_symbol(name_tok.value, 'func', name_tok.line, col)
        self._consume('LEFT_PAREN')
        params = []
        self._enter_scope()
        prev_in_function = self.in_function
        self.in_function = True
        try:
            if not self._check('RIGHT_PAREN'):
                while True:
                    self._consume('KEYWORD', 'int')
                    p_tok = self._consume('IDENTIFIER')
                    self._declare_symbol(p_tok.value, 'var', p_tok.line, getattr(p_tok, 'column', 0))
                    params.append(p_tok.value)
                    if self._check('COMMA'):
                        self._consume('COMMA')
                    else:
                        break
            self._consume('RIGHT_PAREN')
            body = self.parse_block(new_scope=False)
        finally:
            self.in_function = prev_in_function
            self._exit_scope()
        return FunctionDecl(name_tok.value, params, body, start_tok.line, getattr(start_tok, 'column', 0))

    def parse_block(self, new_scope=True):
        open_tok = self._consume('LEFT_BRACE')
        if new_scope:
            self._enter_scope()
        stmts = []
        try:
            while not self._check('RIGHT_BRACE'):
                if self._is_at_end():
                    raise ParseError("Unclosed block '{'", open_tok.line, getattr(open_tok, 'column', 0))
                stmts.append(self.parse_statement())
            self._consume('RIGHT_BRACE')
        finally:
            if new_scope:
                self._exit_scope()
        return stmts

    def parse_statement(self):
        tok = self._current()
        if self._check('KEYWORD', 'int'):
            stmt = self.parse_declaration()
            self._consume('SEMICOLON')
            return stmt
        if self._check('KEYWORD', 'if'):
            return self.parse_if()
        if self._check('KEYWORD', 'while'):
            return self.parse_while()
        if self._check('KEYWORD', 'for'):
            return self.parse_for()
        if self._check('KEYWORD', 'print'):
            kw_tok = self._consume('KEYWORD', 'print')
            self._consume('LEFT_PAREN')
            expr = self.parse_expression()
            self._consume('RIGHT_PAREN')
            self._consume('SEMICOLON')
            return PrintStmt(expr, kw_tok.line, getattr(kw_tok, 'column', 0))
        if self._check('KEYWORD', 'return'):
            kw_tok = self._consume('KEYWORD', 'return')
            if not self.in_function:
                raise ParseError("'return' statement outside of function", kw_tok.line, getattr(kw_tok, 'column', 0))
            expr = self.parse_expression()
            self._consume('SEMICOLON')
            return ReturnStmt(expr, kw_tok.line, getattr(kw_tok, 'column', 0))
        if self._check('IDENTIFIER'):
            stmt = self.parse_assignment()
            self._consume('SEMICOLON')
            return stmt
        raise ParseError(f"Unexpected token '{tok.value}' ({tok.type})", tok.line, getattr(tok, 'column', 0))

    def parse_declaration(self):
        start_tok = self._consume('KEYWORD', 'int')
        name_tok = self._consume('IDENTIFIER')
        col = getattr(name_tok, 'column', 0)
        if self._check('LEFT_BRACKET'):
            self._consume('LEFT_BRACKET')
            size_tok = self._consume('NUMBER')
            size_val = int(size_tok.value)
            if size_val <= 0:
                raise ParseError(f'Array size must be positive, got {size_val}', size_tok.line, getattr(size_tok, 'column', 0))
            self._consume('RIGHT_BRACKET')
            self._declare_symbol(name_tok.value, 'array', name_tok.line, col)
            return ArrayDecl(name_tok.value, size_val, start_tok.line, getattr(start_tok, 'column', 0))
        self._declare_symbol(name_tok.value, 'var', name_tok.line, col)
        init_expr = None
        if self._check('ASSIGN'):
            self._consume('ASSIGN')
            init_expr = self.parse_expression()
        return VarDecl(name_tok.value, init_expr, start_tok.line, getattr(start_tok, 'column', 0))

    def parse_assignment(self):
        name_tok = self._consume('IDENTIFIER')
        col = getattr(name_tok, 'column', 0)
        kind = self._lookup_symbol(name_tok.value, name_tok.line, col)
        if self._check('LEFT_BRACKET'):
            if kind != 'array':
                raise ParseError(f"'{name_tok.value}' is not an array", name_tok.line, col)
            self._consume('LEFT_BRACKET')
            index_expr = self.parse_expression()
            self._consume('RIGHT_BRACKET')
            target = ArrayAccess(name_tok.value, index_expr, name_tok.line, col)
        else:
            if kind == 'array':
                raise ParseError(f"Array '{name_tok.value}' used without an index", name_tok.line, col)
            if kind == 'func':
                raise ParseError(f"Cannot assign to function '{name_tok.value}'", name_tok.line, col)
            target = Var(name_tok.value, name_tok.line, col)
        self._consume('ASSIGN')
        expr = self.parse_expression()
        return Assign(target, expr, name_tok.line, col)

    def parse_if(self):
        kw_tok = self._consume('KEYWORD', 'if')
        self._consume('LEFT_PAREN')
        cond = self.parse_expression()
        self._consume('RIGHT_PAREN')
        then_body = self.parse_block()
        else_body = None
        if self._check('KEYWORD', 'else'):
            self._consume('KEYWORD', 'else')
            else_body = self.parse_block()
        return IfStmt(cond, then_body, else_body, kw_tok.line, getattr(kw_tok, 'column', 0))

    def parse_while(self):
        kw_tok = self._consume('KEYWORD', 'while')
        self._consume('LEFT_PAREN')
        cond = self.parse_expression()
        self._consume('RIGHT_PAREN')
        body = self.parse_block()
        return WhileStmt(cond, body, kw_tok.line, getattr(kw_tok, 'column', 0))

    def parse_for(self):
        kw_tok = self._consume('KEYWORD', 'for')
        self._consume('LEFT_PAREN')
        self._enter_scope()
        try:
            if self._check('KEYWORD', 'int'):
                init = self.parse_declaration()
            else:
                init = self.parse_assignment()
            self._consume('SEMICOLON')
            cond = self.parse_expression()
            self._consume('SEMICOLON')
            update = self.parse_assignment()
            self._consume('RIGHT_PAREN')
            body = self.parse_block(new_scope=False)
        finally:
            self._exit_scope()
        return ForStmt(init, cond, update, body, kw_tok.line, getattr(kw_tok, 'column', 0))

    def parse_expression(self):
        return self.parse_ternary()

    def parse_ternary(self):
        expr = self.parse_comparison()
        if self._check('QUESTION'):
            q_tok = self._consume('QUESTION')
            true_expr = self.parse_expression()
            self._consume('COLON')
            false_expr = self.parse_expression()
            return Ternary(expr, true_expr, false_expr, q_tok.line, getattr(q_tok, 'column', 0))
        return expr

    def parse_comparison(self):
        left = self.parse_additive()
        comp_ops = {'LESS_THAN': '<', 'GREATER_THAN': '>', 'LESS_EQUAL': '<=', 'GREATER_EQUAL': '>=', 'EQUAL': '==', 'NOT_EQUAL': '!='}
        while self._current() is not None and self._current().type in comp_ops:
            op_tok = self._consume()
            right = self.parse_additive()
            left = RelOp(comp_ops[op_tok.type], left, right, op_tok.line, getattr(op_tok, 'column', 0))
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self._current() is not None and self._current().type in ('PLUS', 'MINUS'):
            op_tok = self._consume()
            right = self.parse_multiplicative()
            if op_tok.type == 'PLUS':
                left = Add(left, right, op_tok.line, getattr(op_tok, 'column', 0))
            else:
                left = Sub(left, right, op_tok.line, getattr(op_tok, 'column', 0))
        return left

    def parse_multiplicative(self):
        left = self.parse_primary()
        while self._check('MULTIPLY'):
            op_tok = self._consume('MULTIPLY')
            right = self.parse_primary()
            left = Mul(left, right, op_tok.line, getattr(op_tok, 'column', 0))
        return left

    def parse_primary(self):
        tok = self._current()
        if tok is None:
            (line, col) = self._last_location()
            raise ParseError('Unexpected end of input in expression', line, col)
        if self._check('NUMBER'):
            num_tok = self._consume('NUMBER')
            return Const(num_tok.value, num_tok.line, getattr(num_tok, 'column', 0))
        if self._check('LEFT_PAREN'):
            self._consume('LEFT_PAREN')
            expr = self.parse_expression()
            self._consume('RIGHT_PAREN')
            return expr
        if self._check('IDENTIFIER'):
            name_tok = self._consume('IDENTIFIER')
            col = getattr(name_tok, 'column', 0)
            kind = self._lookup_symbol(name_tok.value, name_tok.line, col)
            if self._check('LEFT_PAREN'):
                if kind != 'func':
                    raise ParseError(f"'{name_tok.value}' is not a function", name_tok.line, col)
                self._consume('LEFT_PAREN')
                args = []
                if not self._check('RIGHT_PAREN'):
                    while True:
                        args.append(self.parse_expression())
                        if self._check('COMMA'):
                            self._consume('COMMA')
                        else:
                            break
                self._consume('RIGHT_PAREN')
                return FunctionCall(name_tok.value, args, name_tok.line, col)
            if self._check('LEFT_BRACKET'):
                if kind != 'array':
                    raise ParseError(f"'{name_tok.value}' is not an array", name_tok.line, col)
                self._consume('LEFT_BRACKET')
                index_expr = self.parse_expression()
                self._consume('RIGHT_BRACKET')
                return ArrayAccess(name_tok.value, index_expr, name_tok.line, col)
            if kind == 'array':
                raise ParseError(f"Array '{name_tok.value}' used without an index", name_tok.line, col)
            if kind == 'func':
                raise ParseError(f"Function '{name_tok.value}' used without parentheses", name_tok.line, col)
            return Var(name_tok.value, name_tok.line, col)
        raise ParseError(f"Expected expression, got '{tok.value}' ({tok.type})", tok.line, getattr(tok, 'column', 0))
