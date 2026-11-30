"""Заполнение печатного акта приёма-передачи в формате Word."""

from collections.abc import Iterable
from datetime import date
from io import BytesIO
from pathlib import Path
from re import sub
from xml.dom import minidom
from zipfile import ZIP_DEFLATED, ZipFile

TEMPLATE = Path(__file__).with_name("assets") / "handover-act.docx"
DOCUMENT = "word/document.xml"


def _fill(element: minidom.Element, fields: dict[str, str]) -> None:
    for text in element.getElementsByTagName("w:t"):
        if text.firstChild is not None:
            text.firstChild.data = sub(
                r"\[\[([A-Z_]+)\]\]",
                lambda marker: fields.get(marker[1], marker[0]),
                text.firstChild.data,
            )


def render_act(student: str, act_date: date, return_date: date,
               equipment: Iterable[tuple[str, int]]) -> bytes:
    output = BytesIO()
    with ZipFile(TEMPLATE) as template, minidom.parseString(template.read(DOCUMENT)) as doc:
        _fill(doc.documentElement, {
            "STUDENT": student,
            "ACT_DATE": act_date.strftime("%d.%m.%Y"),
            "RETURN_DATE": return_date.strftime("%d.%m.%Y"),
        })
        _, item_row = doc.getElementsByTagName("w:tr")
        for number, (name, quantity) in enumerate(equipment, 1):
            row = item_row.cloneNode(deep=True)
            _fill(row, {"NUMBER": str(number), "EQUIPMENT": name, "QUANTITY": str(quantity)})
            item_row.parentNode.insertBefore(row, item_row)
        item_row.parentNode.removeChild(item_row)

        with ZipFile(output, "w", compression=ZIP_DEFLATED) as result:
            for name in template.namelist():
                contents = doc.toxml(encoding="UTF-8") if name == DOCUMENT else template.read(name)
                result.writestr(name, contents)
    return output.getvalue()
