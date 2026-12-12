
# MIPS Compiler with Optimizations

A Python compiler that translates a small integer programming language into MIPS32 assembly and applies compiler optimization techniques.

## Project Structure

- `src/lexer/` - Lexical analysis.
- `src/parser/` - Syntax analysis and AST construction.
- `src/ast/` - Abstract Syntax Tree representation.
- `src/optimizations/` - Compiler optimization passes.
- `src/codegen/` - MIPS assembly generation.
- `src/compiler.py` - Main compiler entry point.
- `tests/` - Compiler test cases and expected outputs.
- `docs/` - Project documentation.

## Requirements

- Python
- MARS MIPS Simulator

## Compiler Pipeline

Source Code → Lexer → Parser → AST → AST Optimizations → MIPS Code Generation → MIPS Optimizations → MIPS Assembly

## Team

Team members and their responsibilities will be documented here.
