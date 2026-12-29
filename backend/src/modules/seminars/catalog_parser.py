import csv
from collections.abc import Iterator
from contextlib import closing
from io import StringIO
from pathlib import Path
from typing import BinaryIO
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from openpyxl import load_workbook

SQLITE_MAX_INTEGER = 2**63 - 1


def parse_catalog(file: BinaryIO, filename: str) -> list[dict]:
    extension = Path(filename).suffix.lower()
    if extension == ".csv":
        rows = _read_csv(file)
    elif extension == ".xlsx":
        rows = _read_excel(file)
    else:
        raise ValueError("Nur CSV- und XLSX-Dateien werden unterstützt.")

    headers = None
    criteria = []
    for number, row in enumerate(rows, start=1):
        values = [str(value).strip() if value is not None else "" for value in row]
        if not any(values):
            continue
        if headers is None:
            headers = values
            if "" in headers or len(set(headers)) != len(headers):
                raise ValueError("Spaltenüberschriften müssen ausgefüllt und eindeutig sein.")
            if not {"Kriterium", "Beschreibung", "Maximalpunkte"}.issubset(headers):
                raise ValueError("Pflichtspalten sind Kriterium, Beschreibung und Maximalpunkte.")
            continue

        if len(values) > len(headers):
            raise ValueError(f"Zeile {number} enthält zu viele Spalten.")
        data = {key: value for key, value in zip(headers, values) if value}
        name = data.pop("Kriterium", "")
        description = data.pop("Beschreibung", "")
        if not name or not description:
            raise ValueError(f"Zeile {number} benötigt Kriterium und Beschreibung.")

        points = data.pop("Maximalpunkte", "").lstrip("0")
        max_points = int(points) if points.isdecimal() and len(points) <= 19 else 0
        if not 1 <= max_points <= SQLITE_MAX_INTEGER:
            raise ValueError(
                f"Maximalpunkte in Zeile {number} müssen eine ganze Zahl von 1 bis {SQLITE_MAX_INTEGER} sein."
            )

        guidance = data.pop("Orientierung", None)
        criteria.append(
            {
                "name": name,
                "description": description,
                "max_points": max_points,
                "guidance": guidance,
                "additional_context": data or None,
            }
        )

    if not criteria:
        raise ValueError("Der Katalog enthält keine Kriterien.")
    return criteria


def _read_csv(file: BinaryIO) -> Iterator[list[str]]:
    try:
        text = StringIO(file.read().decode("utf-8-sig"), newline="")
        header = next((line for line in text if line.strip()), "")
        delimiter = csv.Sniffer().sniff(header, delimiters=";,").delimiter
        text.seek(0)
        yield from csv.reader(text, delimiter=delimiter, strict=True)
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError("Ungültige CSV-Datei. Erwartet wird UTF-8 mit Semikolon oder Komma.") from exc


def _read_excel(file: BinaryIO) -> Iterator[tuple]:
    try:
        with closing(load_workbook(file, read_only=True)) as workbook:
            yield from workbook.worksheets[0].values
    except (BadZipFile, IndexError, KeyError, OSError, ParseError, ValueError) as exc:
        raise ValueError("Ungültige XLSX-Datei.") from exc


def load_default_catalog() -> list[dict]:
    path = Path(__file__).with_name("default_evaluation_catalog.csv")
    with path.open("rb") as file:
        return parse_catalog(file, path.name)
