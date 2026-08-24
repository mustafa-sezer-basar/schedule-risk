"""Split bilingual source comments into one language.

The portfolio site renders this project's source with a language switch, so
every comment carries both languages and a marker that says where one ends and
the other begins:

    Everything before a ``TR:`` marker is English; the marker and everything
    after it, within that same comment or docstring, is Turkish.

That is the whole rule. This module is its reference implementation and the
test suite asserts that every file in the project obeys it - which is what
stops the site from rendering half-Turkish English pages.

Usage:

    python tools/localize.py src/schedrisk/config.py --lang en

TR:

İki dilli kaynak yorumlarını tek dile ayırır.

Portfolyo sitesi bu projenin kaynağını dil anahtarıyla gösteriyor; bu yüzden
her yorum iki dili birden taşır ve birinin nerede bitip diğerinin nerede
başladığını söyleyen bir işaret içerir:

    Bir ``TR:`` işaretinden öncesi İngilizce; işaretin kendisi ve aynı yorum ya
    da docstring içinde sonrası Türkçedir.

Kural bundan ibaret. Bu modül onun referans uygulamasıdır ve test paketi,
projedeki her dosyanın buna uyduğunu doğrular; sitenin yarı Türkçe İngilizce
sayfalar basmasını engelleyen şey budur.
"""

from __future__ import annotations

import argparse
import ast
import io
import re
import sys
import tokenize
from pathlib import Path

MARKER = re.compile(r"^\s*(#\s*)?TR:\s?(.*)$")
COMMENT = re.compile(r"^\s*#")
LANGUAGES = ("en", "tr")


def _indent(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def _marker_index(lines: list[str]) -> int | None:
    """Position of the ``TR:`` line inside a block, if there is one.

    TR: Blok içindeki ``TR:`` satırının konumu, varsa.
    """
    for index, line in enumerate(lines):
        if MARKER.match(line):
            return index
    return None


def _strip_marker(line: str) -> str:
    """Remove the ``TR:`` marker, keeping indentation and any comment hash.

    TR: ``TR:`` işaretini kaldırır; girintiyi ve varsa yorum işaretini korur.
    """
    match = MARKER.match(line)
    if not match:
        return line
    prefix = _indent(line) + (match.group(1) or "").rstrip() + (" " if match.group(1) else "")
    rest = match.group(2)
    return (prefix + rest).rstrip() if rest else prefix.rstrip()


def localize_block(lines: list[str], lang: str) -> list[str]:
    """Keep one language's half of a comment block or docstring body.

    A block with no marker is language-neutral - a section banner, a ``noqa``
    directive - and survives untouched in both versions.

    TR: Bir yorum bloğunun ya da docstring gövdesinin tek dile ait yarısını
    tutar. İşaretsiz blok dilden bağımsızdır; bölüm başlığı, ``noqa``
    yönergesi gibi, ve iki sürümde de olduğu gibi kalır.
    """
    index = _marker_index(lines)
    if index is None:
        return lines

    if lang == "en":
        kept = lines[:index]
    else:
        first = _strip_marker(lines[index])
        rest = lines[index + 1 :]
        # A lone "TR:" introduces a block; anything else is the first line of it.
        # TR: Tek başına "TR:" bir bloğu açar; başka her şey o bloğun ilk satırıdır.
        kept = rest if not first.strip().lstrip("#").strip() else [first, *rest]

    def blank(line: str) -> bool:
        return not line.strip().lstrip("#").strip()

    while kept and blank(kept[0]):
        kept.pop(0)
    while kept and blank(kept[-1]):
        kept.pop()
    return kept


QUOTE = '"""'


def _localize_docstring(lines: list[str], lang: str) -> list[str]:
    """Rewrite a triple-quoted docstring, preserving its quotes and indentation.

    Both closing styles are accepted - on its own line or trailing the last
    sentence - and both normalise to the first, so the output style is
    consistent regardless of how the source was written.

    TR: Üç tırnaklı bir docstring'i, tırnaklarını ve girintisini koruyarak
    yeniden yazar.

    İki kapanış biçimi de kabul edilir; kendi satırında ya da son cümlenin
    sonunda, ve ikisi de birinciye normalleştirilir; böylece çıktı biçimi,
    kaynağın nasıl yazıldığından bağımsız olarak tutarlı kalır.
    """
    raw = "\n".join(lines)
    indent = _indent(lines[0])

    start = raw.index(QUOTE) + len(QUOTE)
    end = raw.rindex(QUOTE)
    inner = raw[start:end].split("\n")

    kept = localize_block(inner, lang)
    if not kept:
        return [f"{indent}{QUOTE}{QUOTE}"]

    if len(kept) == 1:
        return [f"{indent}{QUOTE}{kept[0].strip()}{QUOTE}"]

    return [f"{indent}{QUOTE}{kept[0].strip()}", *kept[1:], f"{indent}{QUOTE}"]


def _docstring_ranges(text: str) -> dict[int, int]:
    """First line -> last line of every bare string statement in the file.

    Attribute docstrings count. A module that documents a parameter with a bare
    string placed after the assignment is writing a comment in every sense that
    matters here.

    TR: Dosyadaki her çıplak dize ifadesinin ilk satırı -> son satırı.

    Öznitelik docstring'leri de sayılır. Bir parametreyi atamanın ardına konan
    çıplak bir dizeyle belgeleyen modül, burada önemli olan her anlamda yorum
    yazmış olur.
    """
    ranges: dict[int, int] = {}
    for node in ast.walk(ast.parse(text)):
        # `body` is a statement list on modules and blocks, but a single
        # expression on nodes like `IfExp` - only the former can hold one.
        # TR: `body`, modül ve bloklarda bir ifade listesidir ama `IfExp` gibi
        # düğümlerde tek bir ifadedir; yalnızca ilki docstring taşıyabilir.
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        for child in body:
            if (
                isinstance(child, ast.Expr)
                and isinstance(child.value, ast.Constant)
                and isinstance(child.value.value, str)
                and child.end_lineno is not None
            ):
                ranges[child.lineno] = child.end_lineno
    return ranges


def _own_line_comments(text: str) -> set[int]:
    """Rows holding a comment and nothing else.

    Found with the tokenizer rather than a regex, so a ``#`` inside a string
    literal is never mistaken for a comment.

    TR: Yalnızca yorum içeren satırlar.

    Regex yerine tokenizer ile bulunur; böylece bir dize literali içindeki
    ``#`` asla yorum sanılmaz.
    """
    rows: set[int] = set()
    reader = io.StringIO(text).readline
    for token in tokenize.generate_tokens(reader):
        if token.type == tokenize.COMMENT and not token.line[: token.start[1]].strip():
            rows.add(token.start[0])
    return rows


def localize_source(text: str, lang: str) -> str:
    """Return the source with only ``lang`` comments left in place.

    TR: Kaynağı, yalnızca ``lang`` dilindeki yorumlar kalacak şekilde döndürür.
    """
    if lang not in LANGUAGES:
        raise ValueError(f"unknown language {lang!r}; expected one of {LANGUAGES}")

    lines = text.splitlines()
    docstrings = _docstring_ranges(text)
    comments = _own_line_comments(text)

    output: list[str] = []
    row = 1

    while row <= len(lines):
        if row in docstrings:
            end = docstrings[row]
            output.extend(_localize_docstring(lines[row - 1 : end], lang))
            row = end + 1
            continue

        if row in comments:
            start = row
            while row in comments:
                row += 1
            output.extend(localize_block(lines[start - 1 : row - 1], lang))
            continue

        output.append(lines[row - 1])
        row += 1

    return "\n".join(output) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path)
    parser.add_argument("--lang", choices=LANGUAGES, default="en")
    args = parser.parse_args(argv)

    sys.stdout.write(localize_source(args.path.read_text(encoding="utf-8"), args.lang))
    return 0


if __name__ == "__main__":
    sys.exit(main())
