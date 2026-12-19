"""Convert equation text into tokens, preserving original spelling."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    position: int

    def __str__(self) -> str:
        if self.kind == "NUMBER":
            return f"NUMBER({self.value})"
        if self.kind == "IDENT":
            return f"IDENT({self.value})"
        return self.kind


_PATTERN = re.compile(
    r"(?P<NUMBER>[0-9]+)|(?P<IDENT>[a-zA-Z_][a-zA-Z_0-9]*)|"
    r"(?P<STAR>\*)|(?P<SLASH>/)|(?P<CARET>\^)|(?P<PLUS>\+)|(?P<MINUS>-)|(?P<EQUALS>=)|"
    r"(?P<LPAREN>\()|(?P<RPAREN>\))|(?P<COMMA>,)|"
    r"(?P<NEWLINE>\r\n|\n|\r)|(?P<SPACE>[ \t]+)"
)


def tokenize(source: str) -> list[Token]:
    tokens = []
    position = 0
    while position < len(source):
        match = _PATTERN.match(source, position)
        if match is None:
            raise SyntaxError(f"Unexpected character {source[position]!r} at position {position + 1}")
        if match.lastgroup != "SPACE":
            tokens.append(Token(match.lastgroup, match.group(), position))
        position = match.end()
    return tokens
