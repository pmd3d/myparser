# Equation parser

A small Python project for exploring how mathematical equations are tokenized,
parsed into an abstract syntax tree (AST), and solved symbolically using SymPy.

It supports single-variable algebraic equations over the real numbers,
systems of linear and nonlinear equations, and ordinary differential equations
(ODEs) involving one unknown function of one independent variable.

## Setup

Requires Python 3.10 or newer and SymPy. From the project root, create and
activate a virtual environment and install the project.

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```

## Play with it

Edit `equation.txt` to contain an equation or a system of equations (one
equation per line). Run the following from the project root with the virtual
environment activated to inspect each stage of the pipeline.

```sh
python3 - <<'PY'
from pathlib import Path

from lexer import tokenize
from parser import parse
from interpreter import solve

source = Path("equation.txt").read_text()
tokens = tokenize(source)
ast = parse(tokens)

print("Input:", source.strip())
print("Tokens:", [str(t) for t in tokens])
print("AST:", ast)
print("Solution:", solve(ast))
PY
```

For example, if `equation.txt` contains `x * 3 + 42 = 21` followed by a
newline, the output is:

```text
Input: x * 3 + 42 = 21
Tokens: ['IDENT(x)', 'STAR', 'NUMBER(3)', 'PLUS', 'NUMBER(42)', 'EQUALS', 'NUMBER(21)', 'NEWLINE']
AST: Equal(Add(Multiply(Variable(x),3), 42), Number(21))
Solution: x = -7
```

You can also call the pipeline directly from Python.

```python
from lexer import tokenize
from parser import parse
from interpreter import solve

print(solve(parse(tokenize("x^2 = 100"))))  # x in {-10, 10}
```

### Equations to try

| Input | Solution |
| --- | --- |
| `2*x + 3 = 11` | `x = 4` |
| `x - 2 = 20` | `x = 22` |
| `40/x = 20` | `x = 2` |
| `3*x = 1` | `x = 1/3` |
| `x^2 = 100` | `x in {-10, 10}` |
| `(x + 1) * (x - 2) = 0` | `x in {-1, 2}` |
| `x^2 + 1 = 0` | `No real solutions` |
| `x = x` | `x = any real number` |
| `diff(y(t), t) = 2*y(t) + 1` | `y(t) = C1*exp(2*t) - 1/2` |

For a system, put each equation on its own line in `equation.txt`.

```text
x + y = 5
x - y = 1
```

The solution is `3, 2`, corresponding to `x = 3` and `y = 2`. System
solutions list variable values in alphabetical order. Systems can also yield
multiple solutions, no real solutions, or infinitely many solutions.

## Architecture

The project has three independent stages.

1. **Lexer (`lexer.py`)** converts source text into tokens, retaining their
   original spelling and position. Spaces and tabs are ignored, while
   newlines separate equations.
2. **Parser (`parser.py`)** uses recursive descent to build an immutable AST.
   It represents single equations with an `Equal` node and systems with an
   `EquationSystem` node. The AST is independent of SymPy.
3. **Interpreter (`interpreter.py`)** translates the AST into SymPy
   expressions and solves them using `solveset`, `linsolve`,
   `nonlinsolve`, or `dsolve`, depending on the type of equation.

The lexer recognizes integer literals, case-sensitive identifiers, arithmetic
operators (`+`, `-`, `*`, `/`, `^`), equality, parentheses,
commas, and newlines.

The grammar is:

```text
system         = equation (NEWLINE equation)* NEWLINE?
equation       = addition "=" addition
addition       = multiplication (("+" | "-") multiplication)*
multiplication = unary (("*" | "/") unary)*
unary          = "-" unary | power
power          = atom ("^" unary)?
atom           = NUMBER | IDENT | "(" addition ")" | function | derivative
function       = IDENT "(" addition ")"
derivative     = "diff" "(" addition "," IDENT ")"
```

Exponentiation associates right to left and binds more tightly than unary
negation. Multiplication and division bind more tightly than addition and
subtraction, and both arithmetic levels associate left to right.

Use explicit multiplication (such as `2*x`) and `^` for exponentiation.
Parentheses group arithmetic expressions and are also used for function calls and derivatives.
Decimal literals, implicit multiplication, and blank lines between equations are unsupported.

Invalid characters or syntax raise `SyntaxError` with a location when
available. Single algebraic equations require exactly one distinct variable,
and unsupported or unresolved solution sets may be reported explicitly.

## Tests

Run the test suite from the project root.

```sh
python3 -m unittest discover -s tests -v
```

Alternatively, run `python3 main.py`.

Edit `tests/cases.json` to add fixture cases. Each case includes a name,
input, expected token strings, expected AST string, and expected solution
string. Token and AST capitalization and spacing are significant.
`tests/test_pipeline.py` verifies all three stages against these fixtures,
and `tests/test_equations.py` covers syntax, precedence, and solver edge cases.
