import re


def price_to_float(price_str):
    if price_str is None:
        return None
    if isinstance(price_str, (int, float)):
        return float(price_str)
    if not price_str.strip():
        return None
    cleaned = re.sub(r"[^\d,\.]", "", price_str.strip())
    if not cleaned:
        return None
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "." in cleaned:
        parts = cleaned.split(".")
        if all(len(p) == 3 for p in parts[1:]):
            cleaned = "".join(parts)
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_price_filter(value):
    if value in ("", None):
        return None
    cleaned = str(value).strip().replace(",", ".")
    if not cleaned:
        return None
    try:
        parsed = float(cleaned)
    except ValueError:
        return None
    return parsed if parsed >= 0 else None


def format_price(value, currency="EUR"):
    """Formatiert wie die uebrigen Inserate: '350 €' bzw. '350,50 €' (EUR)."""
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return ""
    symbol = "\u20ac" if currency == "EUR" else currency
    if amount == int(amount):
        return f"{int(amount)} {symbol}"
    return f"{amount:.2f}".replace(".", ",") + f" {symbol}"


def parse_exclude(value):
    if not value:
        return []
    return [w.strip().lower() for w in str(value).split(",") if w.strip()]


def filter_by_price(items, search_term):
    min_price = parse_price_filter(search_term.get("min_price"))
    max_price = parse_price_filter(search_term.get("max_price"))
    if min_price is None and max_price is None:
        return items

    filtered = []
    for item in items:
        price = item.get("price_value")
        if price is None:
            filtered.append(item)
            continue
        if min_price is not None and price < min_price:
            continue
        if max_price is not None and price > max_price:
            continue
        filtered.append(item)
    return filtered


def filter_by_keywords(items, exclude_words):
    if not exclude_words:
        return items
    return [
        item
        for item in items
        if not any(w in (item.get("title") or "").lower() for w in exclude_words)
    ]


def _item_text(item, title_only=False):
    """Suchtext eines Items: nur Titel oder Titel + Zustand/Untertitel."""
    parts = [item.get("title") or ""]
    if not title_only:
        parts.append(item.get("condition") or "")
    return " ".join(p for p in parts if p).lower()


def filter_by_required(items, required_words, title_only=False):
    """Behaelt nur Items, die mindestens einen Muss-Begriff enthalten (ODER-Logik)."""
    if not required_words:
        return items
    return [
        item for item in items if any(w in _item_text(item, title_only) for w in required_words)
    ]


DEFECT_KEYWORDS = (
    "defekt",
    "bastler",
    "ersatzteil",
    "nicht funktionsf\u00e4hig",
    "kaputt",
    "gepr\u00fcft durch defekt",  # ebay "Geprueft - defekt"-Bedingung
)


def is_defective(item):
    """Erkennt defekte Artikel per strukturiertem condition-Feld oder Stichworten."""
    condition = (item.get("condition") or "").lower()
    text = _item_text(item)
    if "defekt" in condition:
        return True
    return any(k in text for k in DEFECT_KEYWORDS)


def filter_out_defective(items, hide_defect):
    if not hide_defect:
        return items
    return [item for item in items if not is_defective(item)]


def sort_items(items, key):
    if not items:
        return items

    def _price_key(d):
        v = d.get("price_value")
        return v if v is not None else float("inf")

    def _price_key_desc(d):
        v = d.get("price_value")
        return v if v is not None else float("-inf")

    if key == "Preis aufsteigend":
        return sorted(items, key=_price_key)
    if key == "Preis absteigend":
        return sorted(items, key=_price_key_desc, reverse=True)
    if key == "Titel":
        return sorted(items, key=lambda d: d.get("title", "").lower())
    return items
