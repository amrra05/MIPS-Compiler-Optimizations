from .constant_folding import constant_folding
from .constant_propagation import constant_propagation
from .algebraic_simplification import algebraic_simplification
from .boolean_simplification import boolean_simplification
from .dead_code_elimination import dead_code_elimination
from .unreachable_code_elimination import unreachable_code_elimination
from .strength_reduction import strength_reduction

__all__ = [
    "constant_folding",
    "constant_propagation",
    "algebraic_simplification",
    "boolean_simplification",
    "dead_code_elimination",
    "unreachable_code_elimination",
    "strength_reduction",
]
