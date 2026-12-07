"""Regenerate the EPK quote panels, folded insert, and press ZIP from release notes."""

from html import escape
from io import BytesIO
from os import environ
from pathlib import Path
import re
from textwrap import wrap
from zipfile import ZipFile

import fitz


press = Path(__file__).resolve().parents[1] / "press"
notes = (press / "release-notes.txt").read_text(encoding="utf-8")
glide, girl = re.findall(r"^“(.+)” \((Glide Magazine.+|Girl At The Rock Shows.+)\)$", notes, re.M)
glide_text, glide_credit = glide
girl_text, girl_credit = girl

index = press / "index.html"
page = index.read_text(encoding="utf-8")
glide_lead, glide_body = escape(glide_text, quote=False).split("! ", 1)
page = re.sub(
    r'(<figure class="quote sun">.*?)(      <blockquote>.*?</figcaption>)',
    lambda match: match[1]
    + f'''      <blockquote>
        <p class="quote-lead">“{glide_lead}!</p>
        <p>{glide_body}”</p>
      </blockquote>
      <figcaption>{escape(glide_credit, quote=False)}</figcaption>''',
    page,
    count=1,
    flags=re.S,
)
page = re.sub(
    r'(<figure class="album-quote">).*?(</figure>)',
    lambda match: match[1] + f'''
          <blockquote>“{escape(girl_text, quote=False)}”</blockquote>
          <figcaption>{escape(girl_credit, quote=False)}</figcaption>
        ''' + match[2],
    page,
    count=1,
    flags=re.S,
)
index.write_bytes(page.encode("utf-8"))

insert = press / "mail-insert.pdf"
with fitz.open(insert) as document:
    inside = document[1]
    inside.add_redact_annot(fitz.Rect(51, 468, 375, 544), fill=False, cross_out=False)
    inside.apply_redactions(images=0, graphics=0)
    gold = (239 / 255, 185 / 255, 85 / 255)
    for line_number, line in enumerate(wrap(f"“{girl_text}”", width=23)):
        inside.insert_text(
            (53.578, 489.75 + 21 * line_number),
            line,
            fontname="CaprasimoUpdate",
            fontfile=press / "assets/Caprasimo-Regular.ttf",
            fontsize=18.6,
            color=gold,
        )
    inside.insert_text(
        (53.578, 529.75),
        girl_credit,
        fontname="TrebuchetUpdate",
        fontfile=Path(environ["WINDIR"]) / "Fonts/trebuc.ttf",
        fontsize=10.23,
        color=gold,
    )
    updated_insert = document.tobytes(garbage=4, deflate=True)
insert.write_bytes(updated_insert)

archive = press / "assets/sunbunny-press-kit.zip"
updated_archive = BytesIO()
with ZipFile(archive) as original, ZipFile(updated_archive, "w") as updated:
    for member in original.infolist():
        if member.filename in {"release-notes.txt", "mail-insert.pdf"}:
            updated.writestr(member, (press / member.filename).read_bytes())
        else:
            updated.writestr(member, original.read(member.filename))
archive.write_bytes(updated_archive.getvalue())
