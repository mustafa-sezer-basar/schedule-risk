"""The bilingual comment convention is only useful if it is machine-readable,
so it is enforced here rather than trusted to discipline.

TR: İki dilli yorum konvansiyonu ancak makine tarafından okunabilirse işe
yarar; bu yüzden disipline bırakılmayıp burada zorunlu kılınır.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "tools"))

from localize import localize_source  # noqa: E402

SOURCE_FILES = sorted(
    [*(PROJECT_ROOT / "src").rglob("*.py"), *(PROJECT_ROOT / "tests").rglob("*.py")]
)


@pytest.mark.parametrize("path", SOURCE_FILES, ids=lambda p: p.name)
@pytest.mark.parametrize("lang", ["en", "tr"])
def test_every_source_file_still_parses_after_localisation(path: Path, lang: str) -> None:
    """Stripping a language must never produce invalid Python.

    This is the test that protects the website: it renders these files with a
    language switch, and a broken docstring there is a broken page.

    TR: Bir dili ayıklamak asla geçersiz Python üretmemelidir.

    Siteyi koruyan test budur: site bu dosyaları dil anahtarıyla gösteriyor ve
    orada bozulan bir docstring, bozulan bir sayfa demektir.
    """
    localised = localize_source(path.read_text(encoding="utf-8"), lang)
    ast.parse(localised)


@pytest.mark.parametrize("path", SOURCE_FILES, ids=lambda p: p.name)
def test_localised_versions_keep_the_same_code(path: Path) -> None:
    """Only comments may differ between the two languages, never the code.

    Comparing the compiled AST dumps with docstrings removed proves that the
    Turkish page and the English page describe the identical program.

    TR: İki dil arasında yalnızca yorumlar farklı olabilir, kod asla.

    Docstring'leri çıkarılmış AST dökümlerini karşılaştırmak, Türkçe sayfa ile
    İngilizce sayfanın birebir aynı programı anlattığını kanıtlar.
    """
    original = path.read_text(encoding="utf-8")
    english = ast.parse(localize_source(original, "en"))
    turkish = ast.parse(localize_source(original, "tr"))

    assert _structure(english) == _structure(turkish)


def _structure(tree: ast.AST) -> str:
    """AST dump with every bare string statement blanked out.

    Not just canonical docstrings: attribute docstrings are documentation too,
    and they are expected to differ between the two languages.

    TR: Her çıplak dize ifadesi boşaltılmış AST dökümü.

    Yalnızca kanonik docstring'ler değil: öznitelik docstring'leri de
    dokümantasyondur ve iki dil arasında farklı olmaları beklenir.
    """
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        for child in body:
            if (
                isinstance(child, ast.Expr)
                and isinstance(child.value, ast.Constant)
                and isinstance(child.value.value, str)
            ):
                child.value = ast.Constant(value="")
    return ast.dump(tree)


def test_marker_splits_a_comment_block() -> None:
    source = "\n".join(
        [
            "# English line one.",
            "# English line two.",
            "# TR: Türkçe satır bir.",
            "# TR devamı sayılmaz, ayrı satır.",
            "value = 1",
        ]
    )

    english = localize_source(source, "en")
    turkish = localize_source(source, "tr")

    assert "English line one." in english
    assert "Türkçe" not in english
    assert "Türkçe satır bir." in turkish
    assert "English line one." not in turkish
    assert "value = 1" in english and "value = 1" in turkish


def test_unmarked_comments_survive_in_both_languages() -> None:
    """Banners and directives belong to no language.

    TR: Bölüm başlıkları ve yönergeler hiçbir dile ait değildir.
    """
    source = "# ---- section ----\nvalue = 1\n"

    assert "section" in localize_source(source, "en")
    assert "section" in localize_source(source, "tr")


def test_single_line_docstring_collapses_cleanly() -> None:
    source = '''def f():
    """Summary in English.

    TR: Türkçe özet.
    """
    return 1
'''

    english = localize_source(source, "en")
    turkish = localize_source(source, "tr")

    assert ast.get_docstring(ast.parse(english).body[0]) == "Summary in English."
    assert ast.get_docstring(ast.parse(turkish).body[0]) == "Türkçe özet."
