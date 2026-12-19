"""Translate equation ASTs to SymPy and solve over the reals."""

import sympy
from sympy.core.function import AppliedUndef
from sympy.solvers.solveset import NonlinearError

from parser import Add, Derivative, Divide, Equal, EquationSystem, Expression, FunctionCall, Multiply, Negate, Number, Power, Subtract, Variable


def _translate(node: Expression, symbols: dict[str, sympy.Symbol], denominators: list[sympy.Expr]) -> sympy.Expr:
    if isinstance(node, Number):
        return sympy.Integer(node.value)
    if isinstance(node, Variable):
        if node.name not in symbols:
            symbols[node.name] = sympy.Symbol(node.name, real=True)
        return symbols[node.name]
    if isinstance(node, FunctionCall):
        return sympy.Function(node.name)(_translate(node.argument, symbols, denominators))
    if isinstance(node, Derivative):
        operand = _translate(node.operand, symbols, denominators)
        variable = _translate(node.variable, symbols, denominators)
        return sympy.diff(operand, variable)
    if isinstance(node, Negate):
        return -_translate(node.operand, symbols, denominators)
    if isinstance(node, Multiply):
        return _translate(node.left, symbols, denominators) * _translate(node.right, symbols, denominators)
    if isinstance(node, Power):
        return _translate(node.left, symbols, denominators) ** _translate(node.right, symbols, denominators)
    if isinstance(node, Divide):
        left = _translate(node.left, symbols, denominators)
        right = _translate(node.right, symbols, denominators)
        denominators.append(right)
        return left / right
    if isinstance(node, Add):
        return _translate(node.left, symbols, denominators) + _translate(node.right, symbols, denominators)
    if isinstance(node, Subtract):
        return _translate(node.left, symbols, denominators) - _translate(node.right, symbols, denominators)
    raise TypeError(f"Unsupported expression: {type(node).__name__}")


def solve(ast: Equal | EquationSystem) -> str:
    if isinstance(ast, EquationSystem):
        equations = ast.equations
    elif isinstance(ast, Equal):
        equations = (ast,)
    else:
        raise TypeError("Expected an equation or equation system")
    symbols: dict[str, sympy.Symbol] = {}
    denominators: list[sympy.Expr] = []
    expressions = [
        _translate(equation.left, symbols, denominators)
        - _translate(equation.right, symbols, denominators)
        for equation in equations
    ]
    functions = set().union(*(expression.atoms(AppliedUndef) for expression in expressions))
    if functions:
        if isinstance(ast, EquationSystem) or len(functions) != 1:
            raise ValueError("Expected a single ordinary differential equation in one unknown function")
        function = next(iter(functions))
        expression = expressions[0]
        if not isinstance(function.args[0], sympy.Symbol) or not expression.has(sympy.Derivative):
            raise ValueError("Expected a derivative of a function of one independent variable")
        solution = sympy.dsolve(expression, function)
        if isinstance(solution, list):
            return ", ".join(f"{equation.lhs} = {equation.rhs}" for equation in solution)
        return f"{solution.lhs} = {solution.rhs}"
    if isinstance(ast, EquationSystem):
        variables = [symbols[name] for name in sorted(symbols)]
        return _solve_system(expressions, variables, denominators)
    if len(symbols) != 1:
        raise ValueError("Expected an equation with exactly one variable")
    variable = next(iter(symbols.values()))
    domain = sympy.S.Reals
    for denominator in denominators:
        domain -= sympy.solveset(denominator, variable, domain=sympy.S.Reals)
    solutions = sympy.solveset(expressions[0], variable, domain=domain) if domain else sympy.S.EmptySet
    if solutions == sympy.S.EmptySet:
        return "No real solutions"
    if solutions == sympy.S.Reals:
        return f"{variable} = any real number"
    if isinstance(solutions, sympy.FiniteSet):
        if len(solutions) == 1:
            return f"{variable} = {next(iter(solutions))}"
        return f"{variable} in {solutions}"
    if denominators and isinstance(solutions, sympy.Union):
        return f"{variable} in {solutions}"
    return f"Unresolved solution set for {variable}: {solutions}"


def _solve_system(
    expressions: list[sympy.Expr],
    variables: list[sympy.Symbol],
    denominators: list[sympy.Expr],
) -> str:
    if not variables:
        raise ValueError("Expected an equation system with at least one variable")

    try:
        solutions = sympy.linsolve(expressions, variables)
    except NonlinearError:
        solutions = sympy.nonlinsolve(expressions, variables)

    if solutions == sympy.S.EmptySet:
        return "No real solutions"
    if not isinstance(solutions, sympy.FiniteSet):
        return f"Unresolved solution set: {solutions}"

    real_solutions = set()
    for solution in solutions:
        if not all(isinstance(value, sympy.Expr) for value in solution):
            return f"Unresolved solution set: {solutions}"
        if any(value.is_real is False for value in solution):
            continue
        substitutions = dict(zip(variables, solution))
        residuals = [
            sympy.simplify(expression.subs(substitutions, simultaneous=True))
            for expression in expressions
        ]
        if any(residual.is_zero is False for residual in residuals):
            continue
        restrictions = [
            denominator.subs(substitutions, simultaneous=True)
            for denominator in denominators
        ]
        if any(value.is_zero is True or value.is_finite is False for value in restrictions):
            continue

        parameters = solution.free_symbols
        if len(parameters) == 1:
            parameter = next(iter(parameters))
            domain = sympy.S.Reals
            for residual in residuals:
                if residual.is_zero is not True:
                    domain &= sympy.solveset(residual, parameter, domain=sympy.S.Reals)
            for value in solution:
                if value.is_real is not True:
                    domain &= sympy.solveset(sympy.im(value), parameter, domain=sympy.S.Reals)
            for restriction in restrictions:
                domain -= sympy.solveset(restriction, parameter, domain=sympy.S.Reals)
            if domain == sympy.S.EmptySet:
                continue
            if isinstance(domain, sympy.FiniteSet):
                real_solutions.update(solution.subs(parameter, value) for value in domain)
                continue
        if any(residual.is_zero is not True for residual in residuals):
            return f"Unresolved solution set: {solutions}"
        if parameters:
            return "Infinitely many solutions"
        real_solutions.add(solution)

    if not real_solutions:
        return "No real solutions"
    ordered = sorted(real_solutions, key=sympy.default_sort_key)
    if len(ordered) == 1:
        return ", ".join(map(str, ordered[0]))
    return ", ".join(map(str, ordered))
