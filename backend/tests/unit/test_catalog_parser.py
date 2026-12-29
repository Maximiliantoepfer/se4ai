from io import BytesIO

import pytest
from openpyxl import Workbook

from src.modules.seminars.catalog_parser import load_default_catalog, parse_catalog


def test_parse_catalog():
    header = "Kriterium,Beschreibung,Maximalpunkte,Leitfrage"
    csv = BytesIO(f'{header}\n\nMethodik,"Quelle ""A"" begründen",5,Warum?'.encode())
    excel = BytesIO()
    workbook = Workbook()
    workbook.active.append(header.split(","))
    workbook.active.append(["Methodik", 'Quelle "A" begründen', 5, "Warum?"])
    workbook.save(excel)
    excel.seek(0)

    criteria = parse_catalog(csv, "katalog.csv")
    assert parse_catalog(excel, "katalog.xlsx") == criteria
    assert criteria[0]["max_points"] == 5
    assert criteria[0]["additional_context"] == {"Leitfrage": "Warum?"}
    assert [c["name"] for c in load_default_catalog()] == ["Argumentation", "Methodik", "Reflexion"]


@pytest.mark.parametrize(
    "content, error",
    [
        ("Kriterium;Beschreibung\nMethodik;Auswahl", "Pflichtspalten"),
        ("Kriterium;Beschreibung;Maximalpunkte\nMethodik;Auswahl;0", "Zeile 2"),
        ("Kriterium;Beschreibung;Maximalpunkte\nMethodik;Auswahl;2.5", "Zeile 2"),
        (f"Kriterium;Beschreibung;Maximalpunkte\nMethodik;Auswahl;{2**63}", "Zeile 2"),
    ],
)
def test_invalid_catalog(content, error):
    with pytest.raises(ValueError, match=error):
        parse_catalog(BytesIO(content.encode()), "katalog.csv")
