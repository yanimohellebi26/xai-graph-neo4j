"""La page anglaise dit la même chose que la française : mêmes nombres, mêmes sections, mêmes textes de scripts."""
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

SITE = Path(__file__).resolve().parents[1] / "site"


class Page(HTMLParser):
    """Nombres du texte visible, bloc par bloc, et repères de structure."""

    BLOCS = {"p", "h1", "h2", "h3", "td", "th", "li", "figcaption", "dt", "dd", "text", "a", "button", "label", "title"}

    def __init__(self, name):
        super().__init__()
        self.textes, self.reperes, self.liens = [""], [], []
        self.feed((SITE / name).read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in self.BLOCS:
            self.textes.append("")
        self.reperes.append((tag, attrs.get("id"), attrs.get("class")))
        if tag == "a" and attrs.get("class") != "langue":
            self.liens.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag in self.BLOCS:
            self.textes.append("")

    def handle_data(self, data):
        self.textes[-1] += data


def nombres(texte, anglais):
    """Les nombres d'un texte, décimales au point et milliers collés."""
    if anglais:
        texte = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", texte)
    else:
        texte = re.sub(r"(?<=\d)[ \u00a0](?=\d{3}(?!\d))", "", texte)
        texte = re.sub(r"(?<=\d),(?=\d)", ".", texte)
    return sorted(re.findall(r"\d+(?:\.\d+)?", texte))


def test_same_structure_and_links():
    fr, en = Page("index.html"), Page("en/index.html")
    assert fr.reperes == en.reperes
    assert fr.liens == en.liens


def test_same_numbers_block_by_block():
    fr, en = Page("index.html"), Page("en/index.html")
    assert len(fr.textes) == len(en.textes)
    ecarts = [(a, b) for a, b in zip(fr.textes, en.textes) if nombres(a, False) != nombres(b, True)]
    assert not ecarts


@pytest.mark.skipif(shutil.which("node") is None, reason="Node absent")
def test_script_texts_match():
    code = f"""
      const {{ textes, enAnglais }} = await import({json.dumps((SITE / "textes.mjs").as_uri())});
      const plat = (o, c = '') => typeof o === 'object' ? Object.entries(o).flatMap(([k, v]) => plat(v, c + '/' + k)) : [[c, typeof o === 'string' ? o : null]];
      console.log(JSON.stringify({{ fr: plat(textes.fr), en: plat(textes.en), essai: enAnglais('1 613 / 0,94 ; 99 % [97 ; 100]') }}));
    """
    run = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, check=True)
    out = json.loads(run.stdout)
    assert out["essai"] == "1,613 / 0.94, 99% [97, 100]"
    assert [c for c, _ in out["fr"]] == [c for c, _ in out["en"]]
    for (cle, fr), (_, en) in zip(out["fr"], out["en"]):
        if fr is not None:
            assert nombres(fr, False) == nombres(en, True), cle
