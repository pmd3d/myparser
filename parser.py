"""Recursive-descent parser and independent equation AST."""

from dataclasses import dataclass
from typing import Iterable, Union

from lexer import Token


@dataclass(frozen=True)
class Number:
    value: int

    def __str__(self) -> str:
        return f"Number({self.value})"


@dataclass(frozen=True)
class Variable:
    name: str

    def __str__(self) -> str:
        return f"Variable({self.name})"


@dataclass(frozen=True)
class Multiply:
    left: 'Expression'
    right: 'Expression'

    def __str__(self) -> str:
        return f"Multiply({_operand(self.left)},{_operand(self.right)})"


@dataclass(frozen=True)
class Divide:
    left: 'Expression'
    right: 'Expression'

    def __str__(self) -> str:
        return f"Divide({_operand(self.left)},{_operand(self.right)})"


@dataclass(frozen=True)
class Power:
    left: 'Expression'
    right: 'Expression'

    def __str__(self) -> str:
        return f"Power({_operand(self.left)},{_operand(self.right)})"


@dataclass(frozen=True)
class Add:
    left: 'Expression'
    right: 'Expression'

    def __str__(self) -> str:
        return f"Add({_operand(self.left)}, {_operand(self.right)})"


@dataclass(frozen=True)
class Subtract:
    left: 'Expression'
    right: 'Expression'

    def __str__(self) -> str:
        return f"Subtract({_operand(self.left)}, {_operand(self.right)})"


@dataclass(frozen=True)
class Negate:
    operand: 'Expression'

    def __str__(self) -> str:
        return f"Negate({_operand(self.operand)})"


@dataclass(frozen=True)
class FunctionCall:
    name: str
    argument: 'Expression'

    def __str__(self) -> str:
        return f"FunctionCall({self.name}, {self.argument})"


@dataclass(frozen=True)
class Derivative:
    operand: 'Expression'
    variable: Variable

    def __str__(self) -> str:
        return f"Derivative({self.operand}, {self.variable})"


Expression = Union[Number, Variable, Multiply, Divide, Power, Add, Subtract, Negate, FunctionCall, Derivative]


def _operand(node: Expression) -> str:
    return str(node.value) if isinstance(node, Number) else str(node)


@dataclass(frozen=True)
class Equal:
    left: Expression
    right: Expression

    def __str__(self) -> str:
        return f"Equal({self.left}, {self.right})"


@dataclass(frozen=True)
class EquationSystem:
    equations: tuple[Equal, ...]

    def __str__(self) -> str:
        return f"EquationSystem({', '.join(map(str, self.equations))})"


class _Parser:
    def __init__(self, tokens: Iterable[Token]):
        self.tokens = iter(tokens)
        self.current = next(self.tokens, None)

    def accept(self, kind: str) -> Token | None:
        if self.current is None or self.current.kind != kind:
            return None
        token = self.current
        self.current = next(self.tokens, None)
        return token

    def error(self, expected: str) -> SyntaxError:
        if self.current is None:
            return SyntaxError(f"Expected {expected}, found end of input")
        return SyntaxError(
            f"Expected {expected}, found {self.current.value!r} "
            f"at position {self.current.position + 1}"
        )

    def system(self) -> Equal | EquationSystem:
        equations = [self.equation()]
        while self.accept("NEWLINE") is not None:
            if self.current is None:
                break
            equations.append(self.equation())
        if self.current is not None:
            raise self.error("end of input or newline")
        if len(equations) == 1:
            return equations[0]
        return EquationSystem(tuple(equations))

    def equation(self) -> Equal:
        left = self.addition()
        if self.accept("EQUALS") is None:
            raise self.error("'='")
        right = self.addition()
        return Equal(left, right)

    def addition(self) -> Expression:
        expression = self.multiplication()
        while True:
            if self.accept("PLUS") is not None:
                expression = Add(expression, self.multiplication())
            elif self.accept("MINUS") is not None:
                expression = Subtract(expression, self.multiplication())
            else:
                return expression

    def multiplication(self) -> Expression:
        expression = self.unary()
        while True:
            if self.accept("STAR") is not None:
                expression = Multiply(expression, self.unary())
            elif self.accept("SLASH") is not None:
                expression = Divide(expression, self.unary())
            else:
                return expression

    def unary(self) -> Expression:
        if self.accept("MINUS") is not None:
            return Negate(self.unary())
        return self.power()

    def power(self) -> Expression:
        expression = self.atom()
        if self.accept("CARET") is not None:
            return Power(expression, self.unary())
        return expression

    def atom(self) -> Expression:
        if self.accept("LPAREN") is not None:
            expression = self.addition()
            if self.accept("RPAREN") is None:
                raise self.error("')'")
            return expression
        token = self.accept("NUMBER")
        if token is not None:
            return Number(int(token.value))
        token = self.accept("IDENT")
        if token is not None:
            if self.accept("LPAREN") is None:
                return Variable(token.value)
            argument = self.addition()
            if token.value == "diff":
                if self.accept("COMMA") is None:
                    raise self.error("','")
                variable = self.accept("IDENT")
                if variable is None:
                    raise self.error("a differentiation variable")
                expression = Derivative(argument, Variable(variable.value))
            else:
                expression = FunctionCall(token.value, argument)
            if self.accept("RPAREN") is None:
                raise self.error("')'")
            return expression
        raise self.error("a number, identifier or '('")


def parse(tokens: Iterable[Token]) -> Equal | EquationSystem:
    return _Parser(tokens).system()
