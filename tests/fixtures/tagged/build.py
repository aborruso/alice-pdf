"""Rebuild the tagged PDF fixtures. Requires typst and LibreOffice (soffice).

Run from this directory: python3 build.py
"""

import subprocess
import tempfile

# (tag, attributes, children or text). Custom names are resolved by the RoleMap.
CUSTOM = [
    ("Tabella", "", [
        ("Riga", "", [("Testata", "", "Codice"), ("Testata", "", "Nome"), ("Testata", "", "Nome")]),
        # Attributes as an array with a revision number, as the PDF spec allows
        ("Riga", "", [("Cella", "/A [<< /O /Table /ColSpan 2 >> 0]", "unita"), ("Cella", "", "c")]),
        ("Riga", "", [("Cella", "", "solo una")]),
        ("Riga", "", [("Cella", "", "1"), ("Cella", "", "2"), ("Cella", "", "3"), ("Cella", "", "4")]),
    ]),
    # No header cells, first row mostly empty, table nested in a cell
    ("Table", "", [
        ("TR", "", [("TD", "", "x"), ("TD", "", ""), ("TD", "", "")]),
        ("TR", "", [("TD", "", "a"), ("TD", "", "b"), ("TD", "", [
            ("Table", "", [
                ("TR", "", [("TH", "", "H1"), ("TH", "", "H2")]),
                ("TR", "", [("TD", "", "n1"), ("TD", "", "n2")]),
            ]),
        ])]),
        ("TR", "", [("TD", "", "d"), ("TD", "", "e"), ("TD", "", "f")]),
    ]),
]
ROLE_MAP = "<< /Tabella /Griglia /Griglia /Table /Riga /TR /Testata /TH /Cella /TD /Loop /Loop >>"


def build_custom(path):
    """Write by hand a PDF with custom tags, ragged rows and a nested table."""
    objects = {}
    content = []

    def add(body=""):
        objects[len(objects) + 1] = body
        return len(objects)

    catalog, pages, page, font, stream, root = (add() for _ in range(6))

    def element(node, parent):
        tag, attributes, children = node
        number = add()
        if isinstance(children, str):
            kids = ""
            if children:
                mcid = len(content)
                content.append(
                    f"/{tag} << /MCID {mcid} >> BDC BT /F1 10 Tf 50 {750 - 15 * mcid} Td ({children}) Tj ET EMC"
                )
                kids = f"/K {mcid}"
        else:
            kids = "/K [" + " ".join(f"{element(c, number)} 0 R" for c in children) + "]"
        objects[number] = (
            f"<< /Type /StructElem /S /{tag} /P {parent} 0 R /Pg {page} 0 R {attributes} {kids} >>"
        )
        return number

    tables = " ".join(f"{element(t, root)} 0 R" for t in CUSTOM)
    data = "\n".join(content)
    objects[catalog] = (
        f"<< /Type /Catalog /Pages {pages} 0 R /StructTreeRoot {root} 0 R /MarkInfo << /Marked true >> >>"
    )
    objects[pages] = f"<< /Type /Pages /Kids [{page} 0 R] /Count 1 >>"
    objects[page] = (
        f"<< /Type /Page /Parent {pages} 0 R /MediaBox [0 0 595 842] /Contents {stream} 0 R "
        f"/Resources << /Font << /F1 {font} 0 R >> >> >>"
    )
    objects[font] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    objects[stream] = f"<< /Length {len(data)} >>\nstream\n{data}\nendstream"
    objects[root] = f"<< /Type /StructTreeRoot /K [{tables}] /RoleMap {ROLE_MAP} >>"

    out = "%PDF-1.7\n"
    offsets = []
    for number, body in objects.items():
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root {catalog} 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    with open(path, "w", encoding="latin-1", newline="\n") as f:
        f.write(out)


def build_libreoffice():
    with tempfile.TemporaryDirectory() as tmp:
        soffice = ["soffice", f"-env:UserInstallation=file://{tmp}/profile", "--headless"]
        subprocess.run(
            soffice + ["--infilter=HTML (StarWriter)", "--convert-to", "odt:writer8", "--outdir", tmp, "libreoffice.html"],
            check=True,
        )
        export = 'pdf:writer_pdf_Export:{"UseTaggedPDF":{"type":"boolean","value":"true"}}'
        subprocess.run(soffice + ["--convert-to", export, "--outdir", ".", f"{tmp}/libreoffice.odt"], check=True)


if __name__ == "__main__":
    build_custom("custom_tags.pdf")
    subprocess.run(["typst", "compile", "typst_multipage.typ"], check=True)
    subprocess.run(["typst", "compile", "no_tables.typ"], check=True)
    subprocess.run(["typst", "compile", "--no-pdf-tags", "untagged.typ"], check=True)
    build_libreoffice()
