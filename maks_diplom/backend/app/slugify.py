import re


_CYR = str.maketrans(
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "abvgdeejzijklmnoprstufhzcss_y_eua",
)


def slugify(text: str, *, default: str = "item") -> str:
    t = (text or "").lower().translate(_CYR)
    t = re.sub(r"[^a-z0-9]+", "-", t)
    t = t.strip("-")
    return t or default
