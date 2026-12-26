"""Validate the standalone landing page and stage only its approved HTML."""
from html.parser import HTMLParser
from pathlib import Path
import re
import os


class Landing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.ids = set()
        self.lang = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "id" in fields:
            self.ids.add(fields["id"])
        if tag == "html":
            self.lang = fields.get("lang")
        for attr, value in attrs:
            if attr in {"src", "srcset", "poster", "data", "action"}:
                raise ValueError(f"Unexpected resource on {tag}")
            if attr in {"href", "xlink:href"}:
                if tag == "a":
                    self.links.add(value)
                elif not value.startswith("#"):
                    raise ValueError("External reference")


def check(page):
    parser = Landing()
    parser.feed(page)
    parser.close()
    assert parser.lang == "en"
    anchors = {"home", "progress", "research", "about", "publications", "collaboration"}
    assert anchors <= parser.ids
    assert parser.links == {"#" + name for name in anchors} | {
        "#en", "#id", "mailto:contact@nlptoba.org", "https://feliksmakarios.github.io/"
    }
    assert re.findall(r'<b class="semester">([^<]+)</b>', page) == ["2025-1", "2025-2", "2026-1"]
    for required in ("Research milestones", "Capaian riset", "Mengapa bahasa Batak Toba?",
                     "Naskah dalam penyusunan", "Fokus riset kami", "Ketertarikan kolaborasi", "Diskusi hasil riset terkini",
                     "Lainnya", "dialog.showModal()", "HORAS!", "NLP Toba Research Lab", "Hubungi kami",
                     "Advancing Language Technology for Batak Toba and Beyond.",
                     "Memajukan Teknologi Bahasa untuk Batak Toba dan Bahasa Lainnya."):
        assert required in page
    forbidden = r"assets/data|github\.com|\.csv|\.conllu|\.docx|search_index|fetch\s*\(|url\((?!#)"
    contact = "fetch('https://formspree.io/f/' + formId,"
    if page.count(contact) != 1 or re.search(forbidden, page.replace(contact, ""), re.I):
        raise ValueError("Unexpected download or external data reference")


if __name__ == "__main__":
    html = Path("landing/index.html").read_text(encoding="utf-8")
    form_id = os.getenv("FORMSPREE_ID", "")
    if form_id and not re.fullmatch(r"[a-zA-Z0-9]{6,32}", form_id):
        raise ValueError("Expected a public Formspree ID")
    assert html.count("const formId = '';") == 1
    html = html.replace("const formId = '';", f"const formId = '{form_id}';")
    check(html)
    output = Path("public-landing")
    output.mkdir(exist_ok=True)
    target = output / "index.html"
    if output.is_symlink() or target.is_symlink() or set(output.iterdir()) - {target}:
        raise ValueError("Use an empty staging directory")
    target.write_text(html, encoding="utf-8")
    print("Landing page validated")
