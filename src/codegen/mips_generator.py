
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
    Const
)


class CodeGenerationError(Exception):
    pass


class MIPSCodeGenerator:

    def __init__(self):
        self.data = []
        self.instructions = []

        self.registers = [
            "$t0", "$t1", "$t2", "$t3", "$t4",
            "$t5", "$t6", "$t7", "$t8", "$t9"
        ]

        self.active_registers = []

        self.scopes = []
        self.global_scope = {}

        self.function_frame_sizes = {}
        self.current_frame_size = None

        self.label_counter = 0
        self.variable_counter = 0

        self.current_function_end = None

    def generate(self, program):
        if not isinstance(program, Program):
            raise CodeGenerationError(
                "The code generator expects a Program node"
            )

        self.data = []
        self.instructions = []
        self.active_registers = []
        self.scopes = []
        self.global_scope = {}

        self.declaration_labels = {}
        self.parameter_labels = {}

        self.label_counter = 0
        self.variable_counter = 0
        self.current_function_end = None

        self._collect_global_storage(program)

        for function in program.functions:
            self._collect_function_storage(function)

        self.instructions.append(".text")
        self.instructions.append(".globl main")
        self.instructions.append("main:")

        self.scopes = [self.global_scope.copy()]

        self._generate_statements(program.statements)

        self._emit("li $v0, 10")
        self._emit("syscall")

        for function in program.functions:
            self._generate_function(function)

        return "\n".join(
            [".data"] + self.data + self.instructions
        ) + "\n"

    def _emit(self, instruction):
        self.instructions.append(instruction)

    def _new_label(self, prefix):
        label = f"{prefix}_{self.label_counter}"
        self.label_counter += 1
        return label

    def _new_variable_label(self, name):
        label = f"variable_{self.variable_counter}_{name}"
        self.variable_counter += 1
        return label

    def _allocate_register(self):
        for register in self.registers:
            if register not in self.active_registers:
                self.active_registers.append(register)
                return register

        raise CodeGenerationError(
            "Not enough temporary registers"
        )

    def _free_register(self, register):
        if register in self.active_registers:
            self.active_registers.remove(register)

    def _push_scope(self):
        self.scopes.append({})

    def _pop_scope(self):
        self.scopes.pop()

    def _lookup_variable(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

        raise CodeGenerationError(
            f"Variable '{name}' has no memory location"
        )

    def _collect_global_storage(self, program):
        self.scopes = [self.global_scope]

        for statement in program.statements:
            self._collect_statement(statement)

        self.scopes = []

    def _collect_function_storage(self, function):
        self.scopes = [self.global_scope.copy(), {}]
        self.current_frame_size = 0

        for index, name in enumerate(function.params):
            label = f"{8 + index * 4}($fp)"
            self.parameter_labels[(id(function), index)] = label
            self.scopes[-1][name] = label

        for statement in function.body:
            self._collect_statement(statement)

        self.function_frame_sizes[id(function)] = self.current_frame_size
        self.current_frame_size = None
        self.scopes = []


    def _collect_statement(self, statement):

        if isinstance(statement, VarDecl):
            if self.current_frame_size is None:
                label = self._new_variable_label(statement.name)
                self.data.append(f"{label}: .word 0")
            else:
                self.current_frame_size += 4
                label = f"-{self.current_frame_size}($fp)"
            self.declaration_labels[id(statement)] = label
            self.scopes[-1][statement.name] = label

        elif isinstance(statement, ArrayDecl):
            if self.current_frame_size is None:
                label = self._new_variable_label(statement.name)
                self.data.append(f"{label}: .space {statement.size * 4}")
            else:
                self.current_frame_size += statement.size * 4
                label = f"-{self.current_frame_size}($fp)"
            self.declaration_labels[id(statement)] = label
            self.scopes[-1][statement.name] = label

        elif isinstance(statement, IfStmt):
            self._collect_block(statement.then_body)

            if statement.else_body is not None:
                self._collect_block(statement.else_body)

        elif isinstance(statement, WhileStmt):
            self._collect_block(statement.body)

        elif isinstance(statement, ForStmt):
            self.scopes.append({})

            self._collect_statement(statement.init)

            for child in statement.body:
                self._collect_statement(child)

            self.scopes.pop()

    def _collect_block(self, statements):
        self.scopes.append({})

        for statement in statements:
            self._collect_statement(statement)

        self.scopes.pop()

    def _generate_statements(self, statements):
        for statement in statements:
            self._generate_statement(statement)

    def _generate_statement(self, statement):

        if isinstance(statement, VarDecl):
            label = self.declaration_labels[id(statement)]

            if statement.init_expr is not None:
                result = self._generate_expression(
                    statement.init_expr
                )

                self._emit(f"sw {result}, {label}")
                self._free_register(result)
            elif label.endswith("($fp)"):
                self._emit(f"sw $zero, {label}")

            self.scopes[-1][statement.name] = label




        elif isinstance(statement, ArrayDecl):
            label = self.declaration_labels[id(statement)]
            self.scopes[-1][statement.name] = label
            if label.endswith("($fp)") and statement.size > 0:
                base = self._allocate_register()
                end = self._allocate_register()
                loop = self._new_label("zero_arr")
                self._emit(f"addi {base}, $fp, {label[:-5]}")
                self._emit(f"addi {end}, {base}, {statement.size * 4}")
                self._emit(f"{loop}:")
                self._emit(f"sw $zero, 0({base})")
                self._emit(f"addi {base}, {base}, 4")
                self._emit(f"bne {base}, {end}, {loop}")
                self._free_register(end)
                self._free_register(base)

        elif isinstance(statement, Assign):
            result = self._generate_expression(statement.expr)

            if isinstance(statement.target, Var):
                label = self._lookup_variable(
                    statement.target.name
                )

                self._emit(f"sw {result}, {label}")

            elif isinstance(statement.target, ArrayAccess):
                self._store_array_element(
                    statement.target,
                    result
                )

            else:
                raise CodeGenerationError(
                    "Invalid assignment target"
                )

            self._free_register(result)

        elif isinstance(statement, PrintStmt):
            result = self._generate_expression(statement.expr)

            self._emit("li $v0, 1")
            self._emit(f"move $a0, {result}")
            self._emit("syscall")

            self._emit("li $v0, 11")
            self._emit("li $a0, 10")
            self._emit("syscall")

            self._free_register(result)

        elif isinstance(statement, IfStmt):
            self._generate_if(statement)

        elif isinstance(statement, WhileStmt):
            self._generate_while(statement)

        elif isinstance(statement, ForStmt):
            self._generate_for(statement)

        elif isinstance(statement, ReturnStmt):
            if self.current_function_end is None:
                raise CodeGenerationError(
                    "Return statement outside a function"
                )

            result = self._generate_expression(statement.expr)

            self._emit(f"move $v0, {result}")
            self._free_register(result)

            self._emit(f"j {self.current_function_end}")

        else:
            raise CodeGenerationError(
                f"Unsupported statement: {type(statement).__name__}"
            )

    def _generate_if(self, statement):
        then_label = self._new_label("if_then")
        else_label = self._new_label("if_else")
        end_label = self._new_label("if_end")

        false_label = (
            else_label
            if statement.else_body is not None
            else end_label
        )

        self._generate_condition(
            statement.condition,
            then_label,
            false_label
        )

        self._emit(f"{then_label}:")

        self._push_scope()
        self._generate_statements(statement.then_body)
        self._pop_scope()

        if statement.else_body is not None:
            self._emit(f"j {end_label}")
            self._emit(f"{else_label}:")

            self._push_scope()
            self._generate_statements(statement.else_body)
            self._pop_scope()

        self._emit(f"{end_label}:")

    def _generate_while(self, statement):
        start_label = self._new_label("while_start")
        body_label = self._new_label("while_body")
        end_label = self._new_label("while_end")

        self._emit(f"{start_label}:")

        self._generate_condition(
            statement.condition,
            body_label,
            end_label
        )

        self._emit(f"{body_label}:")

        self._push_scope()
        self._generate_statements(statement.body)
        self._pop_scope()

        self._emit(f"j {start_label}")
        self._emit(f"{end_label}:")

    def _generate_for(self, statement):
        self._push_scope()

        self._generate_statement(statement.init)

        start_label = self._new_label("for_start")
        body_label = self._new_label("for_body")
        end_label = self._new_label("for_end")

        self._emit(f"{start_label}:")

        self._generate_condition(
            statement.condition,
            body_label,
            end_label
        )

        self._emit(f"{body_label}:")

        self._generate_statements(statement.body)
        self._generate_statement(statement.update)

        self._emit(f"j {start_label}")
        self._emit(f"{end_label}:")

        self._pop_scope()

    def _generate_condition(
        self,
        condition,
        true_label,
        false_label
    ):
        if isinstance(condition, RelOp):
            left = self._generate_expression(condition.left)
            right = self._generate_expression(condition.right)

            branches = {
                "<": "blt",
                ">": "bgt",
                "<=": "ble",
                ">=": "bge",
                "==": "beq",
                "!=": "bne"
            }

            if condition.op not in branches:
                raise CodeGenerationError(
                    f"Unknown comparison operator: {condition.op}"
                )

            branch = branches[condition.op]

            self._emit(
                f"{branch} {left}, {right}, {true_label}"
            )

            self._free_register(right)
            self._free_register(left)

            self._emit(f"j {false_label}")

        else:
            result = self._generate_expression(condition)

            self._emit(
                f"bne {result}, $zero, {true_label}"
            )

            self._free_register(result)

            self._emit(f"j {false_label}")

    def _generate_expression(self, expression):

        if isinstance(expression, Const):
            register = self._allocate_register()

            self._emit(
                f"li {register}, {expression.value}"
            )

            return register

        elif isinstance(expression, Var):
            register = self._allocate_register()
            label = self._lookup_variable(expression.name)

            self._emit(f"lw {register}, {label}")

            return register

        elif isinstance(expression, ArrayAccess):
            return self._load_array_element(expression)

        elif isinstance(expression, Add):
            return self._generate_binary(expression, "add")

        elif isinstance(expression, Sub):
            return self._generate_binary(expression, "sub")

        elif isinstance(expression, Mul):
            return self._generate_binary(expression, "mul")

        elif isinstance(expression, RelOp):
            return self._generate_relational_expression(
                expression
            )

        elif isinstance(expression, Ternary):
            return self._generate_ternary(expression)

        elif isinstance(expression, FunctionCall):
            return self._generate_function_call(expression)

        else:
            raise CodeGenerationError(
                f"Unsupported expression: {type(expression).__name__}"
            )

    def _generate_binary(self, expression, operation):
        left = self._generate_expression(expression.left)
        right = self._generate_expression(expression.right)

        result = self._allocate_register()

        self._emit(
            f"{operation} {result}, {left}, {right}"
        )

        self._free_register(right)
        self._free_register(left)

        return result

    def _generate_relational_expression(self, expression):
        result = self._allocate_register()

        true_label = self._new_label("compare_true")
        false_label = self._new_label("compare_false")
        end_label = self._new_label("compare_end")

        self._generate_condition(
            expression,
            true_label,
            false_label
        )

        self._emit(f"{true_label}:")
        self._emit(f"li {result}, 1")
        self._emit(f"j {end_label}")

        self._emit(f"{false_label}:")
        self._emit(f"li {result}, 0")

        self._emit(f"{end_label}:")

        return result

    def _generate_ternary(self, expression):
        result = self._allocate_register()

        true_label = self._new_label("ternary_true")
        false_label = self._new_label("ternary_false")
        end_label = self._new_label("ternary_end")

        self._generate_condition(
            expression.condition,
            true_label,
            false_label
        )

        self._emit(f"{true_label}:")

        true_result = self._generate_expression(
            expression.true_expr
        )

        self._emit(f"move {result}, {true_result}")
        self._free_register(true_result)

        self._emit(f"j {end_label}")
        self._emit(f"{false_label}:")

        false_result = self._generate_expression(
            expression.false_expr
        )

        self._emit(f"move {result}, {false_result}")
        self._free_register(false_result)

        self._emit(f"{end_label}:")

        return result

    def _emit_address(self, register, location):
        if location.endswith("($fp)"):
            self._emit(f"addi {register}, $fp, {location[:-5]}")
        else:
            self._emit(f"la {register}, {location}")



    def _load_array_element(self, expression):
        base_label = self._lookup_variable(expression.name)

        index = self._generate_expression(expression.index)

        self._emit(f"sll {index}, {index}, 2")

        address = self._allocate_register()

        self._emit_address(address, base_label)
        self._emit(f"addu {address}, {address}, {index}")
        self._emit(f"lw {address}, 0({address})")

        self._free_register(index)

        return address

    def _store_array_element(self, target, value):
        base_label = self._lookup_variable(target.name)

        index = self._generate_expression(target.index)

        self._emit(f"sll {index}, {index}, 2")

        address = self._allocate_register()

        self._emit_address(address, base_label)
        self._emit(f"addu {address}, {address}, {index}")
        self._emit(f"sw {value}, 0({address})")

        self._free_register(address)
        self._free_register(index)

    def _generate_function_call(self, call):
        saved_registers = list(self.active_registers)

        for register in saved_registers:
            self._emit("addi $sp, $sp, -4")
            self._emit(f"sw {register}, 0($sp)")

        for argument in reversed(call.args):
            result = self._generate_expression(argument)

            self._emit("addi $sp, $sp, -4")
            self._emit(f"sw {result}, 0($sp)")

            self._free_register(result)

        self._emit(f"jal {call.name}")

        if call.args:
            self._emit(
                f"addi $sp, $sp, {len(call.args) * 4}"
            )

        for register in reversed(saved_registers):
            self._emit(f"lw {register}, 0($sp)")
            self._emit("addi $sp, $sp, 4")

        result = self._allocate_register()

        self._emit(f"move {result}, $v0")

        return result

    def _generate_function(self, function):
        self._emit(f"{function.name}:")

        end_label = self._new_label(
            f"{function.name}_end"
        )

        previous_end = self.current_function_end
        self.current_function_end = end_label

        frame_size = self.function_frame_sizes[id(function)]
        self._emit("addi $sp, $sp, -8")
        self._emit("sw $ra, 0($sp)")
        self._emit("sw $fp, 4($sp)")
        self._emit("move $fp, $sp")
        if frame_size:
            self._emit(f"addi $sp, $sp, -{frame_size}")

        parameter_scope = {
            name: self.parameter_labels[(id(function), index)]
            for index, name in enumerate(function.params)
        }

        self.scopes = [
            self.global_scope.copy(),
            parameter_scope
        ]

        self._generate_statements(function.body)

        self._emit("li $v0, 0")

        self._emit(f"{end_label}:")
        self._emit("move $sp, $fp")
        self._emit("lw $ra, 0($fp)")
        self._emit("lw $fp, 4($fp)")
        self._emit("addi $sp, $sp, 8")
        self._emit("jr $ra")

        self.current_function_end = previous_end
        self.scopes = []

