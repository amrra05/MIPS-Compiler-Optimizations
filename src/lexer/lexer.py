from src.lexer.token import Token


class Lexer:
    KEYWORDS = {
        "int",
        "if",
        "else",
        "while",
        "for",
        "return",
        "print"
    }

    TWO_CHAR_OPERATORS = {
        "==": "EQUAL",
        "!=": "NOT_EQUAL",
        "<=": "LESS_EQUAL",
        ">=": "GREATER_EQUAL"
    }

    ONE_CHAR_TOKENS = {
        "=": "ASSIGN",
        "+": "PLUS",
        "-": "MINUS",
        "*": "MULTIPLY",
        "<": "LESS_THAN",
        ">": "GREATER_THAN",
        "?": "QUESTION",
        ":": "COLON",
        "(": "LEFT_PAREN",
        ")": "RIGHT_PAREN",
        "{": "LEFT_BRACE",
        "}": "RIGHT_BRACE",
        "[": "LEFT_BRACKET",
        "]": "RIGHT_BRACKET",
        ";": "SEMICOLON",
        ",": "COMMA"
    }

    def __init__(self, source_code):
        self.source_code = source_code
        self.position = 0
        self.line = 1
        self.column = 1

    def tokenize(self):
        tokens = []

        while self.position < len(self.source_code):
            current_char = self.source_code[self.position]

            if current_char.isspace():
                self._advance()
                continue

            if current_char.isalpha() or current_char == "_":
                tokens.append(self._read_identifier())
                continue

            if current_char.isdigit():
                tokens.append(self._read_number())
                continue

            tokens.append(self._read_operator())

        return tokens

    def _advance(self):
        current_char = self.source_code[self.position]
        self.position += 1

        if current_char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

    def _read_identifier(self):
        start_line = self.line
        start_column = self.column
        value = ""

        while self.position < len(self.source_code):
            current_char = self.source_code[self.position]

            if current_char.isalnum() or current_char == "_":
                value += current_char
                self._advance()
            else:
                break

        token_type = (
            "KEYWORD" if value in self.KEYWORDS else "IDENTIFIER"
        )

        return Token(
            type=token_type,
            value=value,
            line=start_line,
            column=start_column
        )

    def _read_number(self):
        start_line = self.line
        start_column = self.column
        value = ""

        while self.position < len(self.source_code):
            current_char = self.source_code[self.position]

            if current_char.isdigit():
                value += current_char
                self._advance()
            else:
                break

        return Token(
            type="NUMBER",
            value=value,
            line=start_line,
            column=start_column
        )

    def _read_operator(self):
        start_line = self.line
        start_column = self.column
        current_char = self.source_code[self.position]

        if self.position + 1 < len(self.source_code):
            two_chars = self.source_code[
                self.position:self.position + 2
            ]

            if two_chars in self.TWO_CHAR_OPERATORS:
                token_type = self.TWO_CHAR_OPERATORS[two_chars]

                self._advance()
                self._advance()

                return Token(
                    type=token_type,
                    value=two_chars,
                    line=start_line,
                    column=start_column
                )

        if current_char in self.ONE_CHAR_TOKENS:
            token_type = self.ONE_CHAR_TOKENS[current_char]
            self._advance()

            return Token(
                type=token_type,
                value=current_char,
                line=start_line,
                column=start_column
            )

        raise SyntaxError(
            f"Unexpected character '{current_char}' "
            f"at line {self.line}, column {self.column}"
        )
