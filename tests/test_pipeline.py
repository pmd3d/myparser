import json
from pathlib import Path
import unittest


CASES = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


class PipelineTests(unittest.TestCase):
    def test_tokens(self) -> None:
        from lexer import tokenize

        for case in CASES:
            with self.subTest(case=case["name"]):
                tokens = tokenize(case["input"])
                self.assertEqual([str(token) for token in tokens], case["tokens"])

    def test_ast(self) -> None:
        from lexer import tokenize
        from parser import parse

        for case in CASES:
            with self.subTest(case=case["name"]):
                ast = parse(tokenize(case["input"]))
                self.assertEqual(str(ast), case["ast"])

    def test_solution(self) -> None:
        from interpreter import solve
        from lexer import tokenize
        from parser import parse

        for case in CASES:
            with self.subTest(case=case["name"]):
                solution = solve(parse(tokenize(case["input"])))
                self.assertEqual(str(solution), case["solution"])


if __name__ == "__main__":
    unittest.main()
