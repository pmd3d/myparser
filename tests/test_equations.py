import unittest
from unittest.mock import patch

import sympy

from interpreter import solve
from lexer import tokenize
from parser import Add, Equal, EquationSystem, Multiply, Negate, Number, Power, Variable, parse


class EquationTests(unittest.TestCase):
    def test_precedence_and_associativity(self):
        self.assertEqual(
            parse(tokenize("x + 2 * 3 + 4 = 1 * 2 * 5")),
            Equal(
                Add(Add(Variable("x"), Multiply(Number(2), Number(3))), Number(4)),
                Multiply(Multiply(Number(1), Number(2)), Number(5)),
            ),
        )

    def test_identifier_spelling(self):
        tokens = tokenize("Rate_2 = 3")
        self.assertEqual(str(tokens[0]), "IDENT(Rate_2)")
        self.assertEqual(solve(parse(tokens)), "Rate_2 = 3")

    def test_power_precedence_and_associativity(self):
        self.assertEqual(
            parse(tokenize("2*x^2^3 = 512")),
            Equal(Multiply(Number(2), Power(Variable("x"), Power(Number(2), Number(3)))), Number(512)),
        )

    def test_invalid_character(self):
        with self.assertRaisesRegex(SyntaxError, "Unexpected character"):
            tokenize("x % 2 = 1")

    def test_invalid_syntax(self):
        for source in ("", "x", "= 1", "x =", "x + = 2", "x = 1 = 2", "2x = 3", "(x = 1", "x) = 1", "() = 1", "(x = 1) = 2"):
            with self.subTest(source=source), self.assertRaisesRegex(SyntaxError, "Expected"):
                parse(tokenize(source))

    def test_grouping_precedence(self):
        self.assertEqual(
            parse(tokenize("(-(x + 1))^2 = 4")),
            Equal(Power(Negate(Add(Variable("x"), Number(1))), Number(2)), Number(4)),
        )
        self.assertEqual(solve(parse(tokenize("(-(x + 1))^2 = 4"))), "x in {-3, 1}")

    def test_multiple_real_solutions(self):
        self.assertEqual(solve(parse(tokenize("x*x = 4"))), "x in {-2, 2}")

    def test_no_real_solutions(self):
        self.assertEqual(solve(parse(tokenize("x*x + 1 = 0"))), "No real solutions")
        self.assertEqual(solve(parse(tokenize("x = x + 1"))), "No real solutions")

    def test_all_real_solutions(self):
        self.assertEqual(solve(parse(tokenize("x = x"))), "x = any real number")

    def test_exact_fraction(self):
        self.assertEqual(solve(parse(tokenize("3*x = 1"))), "x = 1/3")

    def test_intersecting_lines(self):
        source = "y = x\ny = -x"
        self.assertEqual(solve(parse(tokenize(source))), "0, 0")

    def test_system_ast_and_newlines(self):
        source = "y\t= x\r\ny = -x\n"
        tokens = tokenize(source)
        self.assertEqual([token.value for token in tokens if token.kind == "NEWLINE"], ["\r\n", "\n"])
        self.assertEqual(
            parse(tokens),
            EquationSystem((
                Equal(Variable("y"), Variable("x")),
                Equal(Variable("y"), Negate(Variable("x"))),
            )),
        )
        self.assertIsInstance(parse(tokenize("x = 1\n")), Equal)

    def test_system_variable_order(self):
        self.assertEqual(solve(parse(tokenize("z = 3\ny = 2\nx = 1"))), "1, 2, 3")

    def test_system_requires_equation_separator(self):
        for source in ("x = 1 y = 2", "x = 1\ny =", "x =\n1", "x = 1\n\ny = 2"):
            with self.subTest(source=source), self.assertRaisesRegex(SyntaxError, "Expected"):
                parse(tokenize(source))

    def test_system_real_solutions_only(self):
        self.assertEqual(solve(parse(tokenize("y = x^2\ny = -4"))), "No real solutions")
        self.assertEqual(solve(parse(tokenize("x^2 + y^2 = 0\nx^2 + y^2 = 0"))), "0, 0")

    def test_system_excludes_zero_denominators(self):
        self.assertEqual(solve(parse(tokenize("x/y = 1\nx = 0"))), "No real solutions")
        self.assertEqual(solve(parse(tokenize("x/x = 1\ny = 2"))), "Infinitely many solutions")

    def test_unresolved_solution_set(self):
        variable = sympy.Symbol("x", real=True)
        unresolved = sympy.ConditionSet(variable, sympy.Eq(sympy.sin(variable), variable), sympy.S.Reals)
        with patch("interpreter.sympy.solveset", return_value=unresolved):
            self.assertEqual(
                solve(parse(tokenize("x = 1"))),
                f"Unresolved solution set for x: {unresolved}",
            )

    def test_requires_one_variable(self):
        for source in ("1 = 1", "x + X = 2"):
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "exactly one variable"):
                solve(parse(tokenize(source)))
