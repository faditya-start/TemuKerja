"""Boolean Retrieval (PRD §6.3): lexer → validasi → shunting-yard (postfix) → AST → himpunan.

Operator (tidak peka huruf besar-kecil): AND/DAN/&&/&, OR/ATAU/||/|, NOT/BUKAN/!/-istilah,
kurung, dan frasa dalam tanda kutip (= AND istilah-istilahnya). Prioritas NOT > AND > OR;
dua operand berdampingan dianggap AND. Setiap operand melewati preprocessing yang sama
dengan dokumen; operand yang habis (stopword) dibuang beserta operatornya.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from ir.index import InvertedIndex
from ir.preprocess import terms as default_analyzer

Analyzer = Callable[[str], list[str]]

AND, OR, NOT, LPAREN, RPAREN, OPERAND = "AND", "OR", "NOT", "(", ")", "OPERAND"
_WORD_OPS = {"and": AND, "dan": AND, "or": OR, "atau": OR, "not": NOT, "bukan": NOT}
_PRECEDENCE = {NOT: 3, AND: 2, OR: 1}
_STOP_CHARS = set(' \t\n()"!&|')


class BooleanSyntaxError(ValueError):
    def __init__(self, message: str, position: int) -> None:
        super().__init__(f"{message} (posisi {position})")
        self.message = message
        self.position = position


class EmptyQueryError(ValueError):
    """Query kosong, atau semua istilahnya terbuang saat preprocessing."""


@dataclass
class Token:
    kind: str
    pos: int
    text: str = ""
    terms: list[str] = field(default_factory=list)  # hanya untuk OPERAND
    implicit: bool = False


@dataclass
class BooleanResult:
    query: str
    doc_ids: list[str]
    postfix: list[str]
    warnings: list[str]
    positive_terms: list[str]
    negative_terms: list[str]

    @property
    def total(self) -> int:
        return len(self.doc_ids)


# --- lexer -------------------------------------------------------------------------------
def lex(query: str) -> list[Token]:
    tokens: list[Token] = []
    i, n = 0, len(query)
    while i < n:
        ch = query[i]
        if ch.isspace():
            i += 1
        elif ch == "(":
            tokens.append(Token(LPAREN, i, ch))
            i += 1
        elif ch == ")":
            tokens.append(Token(RPAREN, i, ch))
            i += 1
        elif ch == "!":
            tokens.append(Token(NOT, i, ch))
            i += 1
        elif ch in "&|":
            j = i + 1 if i + 1 < n and query[i + 1] == ch else i
            tokens.append(Token(AND if ch == "&" else OR, i, query[i : j + 1]))
            i = j + 1
        elif ch == '"':
            end = query.find('"', i + 1)
            if end == -1:
                raise BooleanSyntaxError("Tanda kutip pembuka tidak punya pasangan", i)
            tokens.append(Token(OPERAND, i, query[i : end + 1]))
            i = end + 1
        else:
            j = i
            while j < n and query[j] not in _STOP_CHARS:
                j += 1
            word = query[i:j]
            if word.startswith("-") and len(word) > 1:  # -istilah = NOT istilah
                tokens.append(Token(NOT, i, "-"))
                tokens.append(Token(OPERAND, i + 1, word[1:]))
            elif word.lower() in _WORD_OPS:
                tokens.append(Token(_WORD_OPS[word.lower()], i, word))
            else:
                tokens.append(Token(OPERAND, i, word))
            i = j
    return tokens


def _insert_implicit_and(tokens: list[Token]) -> list[Token]:
    out: list[Token] = []
    for tok in tokens:
        if out and out[-1].kind in (OPERAND, RPAREN) and tok.kind in (OPERAND, LPAREN, NOT):
            out.append(Token(AND, tok.pos, "", implicit=True))
        out.append(tok)
    return out


def _validate(tokens: list[Token]) -> None:
    expect_operand = True
    open_parens: list[Token] = []
    last_op: Token | None = None
    for tok in tokens:
        if expect_operand:
            if tok.kind == OPERAND:
                expect_operand = False
            elif tok.kind == LPAREN:
                open_parens.append(tok)
            elif tok.kind == NOT:
                last_op = tok
            elif tok.kind == RPAREN:
                raise BooleanSyntaxError("Kurung tutup tanpa operand sebelumnya", tok.pos)
            else:
                raise BooleanSyntaxError(f"Operator {tok.kind} tanpa operand di kiri", tok.pos)
        else:
            if tok.kind in (AND, OR):
                expect_operand = True
                last_op = tok
            elif tok.kind == RPAREN:
                if not open_parens:
                    raise BooleanSyntaxError("Kurung tutup tanpa pasangan", tok.pos)
                open_parens.pop()
            else:  # tidak terjadi setelah AND implisit disisipkan
                raise BooleanSyntaxError("Token tidak terduga", tok.pos)
    dangling = expect_operand and last_op is not None
    if dangling and (not open_parens or last_op.pos > open_parens[-1].pos):
        raise BooleanSyntaxError(f"Operator {last_op.kind} tanpa operand di kanan", last_op.pos)
    if open_parens:
        raise BooleanSyntaxError("Kurung buka tidak punya pasangan", open_parens[-1].pos)


def _shunting_yard(tokens: list[Token]) -> list[Token]:
    output: list[Token] = []
    stack: list[Token] = []
    for tok in tokens:
        if tok.kind == OPERAND:
            output.append(tok)
        elif tok.kind == NOT:  # unary, asosiatif kanan
            stack.append(tok)
        elif tok.kind in (AND, OR):
            while (
                stack
                and stack[-1].kind != LPAREN
                and _PRECEDENCE[stack[-1].kind] >= _PRECEDENCE[tok.kind]
            ):
                output.append(stack.pop())
            stack.append(tok)
        elif tok.kind == LPAREN:
            stack.append(tok)
        elif tok.kind == RPAREN:
            while stack[-1].kind != LPAREN:
                output.append(stack.pop())
            stack.pop()
    while stack:
        output.append(stack.pop())
    return output


def _display(tok: Token) -> str:
    if tok.kind != OPERAND:
        return tok.kind
    if not tok.terms:
        return "∅"
    joined = " ".join(tok.terms)
    return f'"{joined}"' if len(tok.terms) > 1 else joined


def parse(query: str, analyzer: Analyzer = default_analyzer) -> tuple[list[Token], list[str]]:
    """Return (postfix, peringatan). Melempar BooleanSyntaxError / EmptyQueryError."""
    tokens = lex(query)
    if not tokens:
        raise EmptyQueryError("Query kosong.")
    tokens = _insert_implicit_and(tokens)
    _validate(tokens)
    warnings = []
    for tok in tokens:
        if tok.kind == OPERAND:
            tok.terms = analyzer(tok.text.strip('"'))
            if not tok.terms:
                warnings.append(f"'{tok.text}' diabaikan (stopword atau tanpa istilah bermakna).")
    return _shunting_yard(tokens), warnings


def to_postfix(query: str, analyzer: Analyzer = default_analyzer) -> list[str]:
    postfix, _ = parse(query, analyzer)
    return [_display(t) for t in postfix]


# --- AST & evaluasi ----------------------------------------------------------------------
Node = tuple  # ("term", terms) | ("not", n) | ("and", a, b) | ("or", a, b) | None


def _build_ast(postfix: Sequence[Token]) -> Node | None:
    stack: list[Node | None] = []
    for tok in postfix:
        if tok.kind == OPERAND:
            stack.append(("term", tok.terms) if tok.terms else None)
        elif tok.kind == NOT:
            x = stack.pop()
            stack.append(None if x is None else ("not", x))
        else:
            b, a = stack.pop(), stack.pop()
            if a is None or b is None:  # operand stopword dibuang beserta operatornya
                stack.append(a if b is None else b)
            else:
                stack.append(("and" if tok.kind == AND else "or", a, b))
    return stack[0] if stack else None


def _evaluate(node: Node, index: InvertedIndex, universe: set[str]) -> set[str]:
    kind = node[0]
    if kind == "term":
        result: set[str] | None = None
        for t in node[1]:
            docs = set(index.postings.get(t, {}))
            result = docs if result is None else result & docs
        return result or set()
    if kind == "not":
        return universe - _evaluate(node[1], index, universe)
    a = _evaluate(node[1], index, universe)
    b = _evaluate(node[2], index, universe)
    return a & b if kind == "and" else a | b


def _collect_terms(node: Node, negated: bool, pos: list[str], neg: list[str]) -> None:
    kind = node[0]
    if kind == "term":
        target = neg if negated else pos
        target.extend(t for t in node[1] if t not in target)
    elif kind == "not":
        _collect_terms(node[1], not negated, pos, neg)
    else:
        _collect_terms(node[1], negated, pos, neg)
        _collect_terms(node[2], negated, pos, neg)


def boolean_search(
    query: str, index: InvertedIndex, analyzer: Analyzer = default_analyzer
) -> BooleanResult:
    postfix, warnings = parse(query, analyzer)
    ast = _build_ast(postfix)
    if ast is None:
        raise EmptyQueryError("Semua istilah query terbuang saat preprocessing (stopword).")
    docs = _evaluate(ast, index, set(index.doc_ids))
    pos: list[str] = []
    neg: list[str] = []
    _collect_terms(ast, False, pos, neg)
    return BooleanResult(
        query=query,
        doc_ids=sorted(docs),
        postfix=[_display(t) for t in postfix],
        warnings=warnings,
        positive_terms=pos,
        negative_terms=neg,
    )
