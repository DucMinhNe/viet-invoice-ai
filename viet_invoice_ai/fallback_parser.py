import re


PATTERNS = {
    "tax_code": r"(?:ma so thue(?:\s*(?:/|\()\s*tax code\s*\)?)?|m\.?s\.?t(?:\s*(?:/|\()\s*tax code\s*\)?)?|tax code)\s*[:\-]?\s*([0-9]{13}|[0-9]{10}(?:\s*-\s*[0-9]{3})?)",
    "invoice_number": r"(?:so hoa don(?:\s*[:\-]|\s+)|\bso\s*h\.?d\.?\s*[:\-]|\bso\s*\(\s*no\.?\s*\)\s*[:\-]|\b(?:invoice no\.?|invoice number)(?:\s*[:\-]|\s+)|\b(?:no\.?|so)\s*[:\-])\s*([A-Z0-9\-]+)",
    "date": r"(?:ngay(?: lap(?: hoa don)?| xuat| hoa don| ky)?|invoice date|date)\s*[:\-]?\s*(\d{1,2}\s+thang\s+\d{1,2}\s+nam\s+\d{4}|\d{4}[\/\-\.]\d{1,2}[\/\-\.]\d{1,2}|\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{4})",
    "buyer": r"(?:don vi mua(?: hang)?|ten nguoi mua(?: hang)?|ho ten nguoi mua(?: hang)?|nguoi mua(?: hang)?|khach hang|buyer)\s*[:\-]?\s*(.+)",
    "description": r"(?:noi dung|description)\s*[:\-]?\s*(.+)",
    "total_amount_vnd": r"(?:tong cong tien thanh toan|tong tien thanh toan|tong cong thanh toan|tong cong tien|tong thanh toan|tong cong|tong tien|thanh tien|total|thanh toan)\s*[:\-]?\s*([0-9][0-9\., ]*)",
}


def normalize(text):
    replacements = str.maketrans({
        "Đ": "D", "đ": "d",
        "á": "a", "à": "a", "ả": "a", "ã": "a", "ạ": "a",
        "ă": "a", "ắ": "a", "ằ": "a", "ẳ": "a", "ẵ": "a", "ặ": "a",
        "â": "a", "ấ": "a", "ầ": "a", "ẩ": "a", "ẫ": "a", "ậ": "a",
        "é": "e", "è": "e", "ẻ": "e", "ẽ": "e", "ẹ": "e",
        "ê": "e", "ế": "e", "ề": "e", "ể": "e", "ễ": "e", "ệ": "e",
        "í": "i", "ì": "i", "ỉ": "i", "ĩ": "i", "ị": "i",
        "ó": "o", "ò": "o", "ỏ": "o", "õ": "o", "ọ": "o",
        "ô": "o", "ố": "o", "ồ": "o", "ổ": "o", "ỗ": "o", "ộ": "o",
        "ơ": "o", "ớ": "o", "ờ": "o", "ở": "o", "ỡ": "o", "ợ": "o",
        "ú": "u", "ù": "u", "ủ": "u", "ũ": "u", "ụ": "u",
        "ư": "u", "ứ": "u", "ừ": "u", "ử": "u", "ữ": "u", "ự": "u",
        "ý": "y", "ỳ": "y", "ỷ": "y", "ỹ": "y", "ỵ": "y",
    })
    return text.lower().translate(replacements)


def amount_to_int(value):
    digits = re.sub(r"[^0-9]", "", value or "")
    return int(digits) if digits else None


VENDOR_HEADER_PREFIXES = (
    "hoa don",
    "invoice",
    "ban the hien",
    "mau so",
    "ky hieu",
    "so hoa don",
    "so:",
    "lien ",
    "phieu xuat kho",
)
VENDOR_LABEL_PREFIX_RE = re.compile(
    r"^(?:don vi ban(?: hang)?|nguoi ban|ten (?:nguoi ban|don vi ban)|seller|vendor)\s*[:\-]\s*(.+)$",
    re.I,
)


def extract_vendor(text):
    for line in text.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        cleaned_norm = normalize(cleaned).strip("()[]{} '\"`")
        if any(cleaned_norm.startswith(prefix) for prefix in VENDOR_HEADER_PREFIXES):
            continue
        label_match = VENDOR_LABEL_PREFIX_RE.match(cleaned_norm)
        if label_match:
            prefix_len = len(cleaned_norm) - len(label_match.group(1))
            vendor_name = cleaned[prefix_len:].strip()
            if vendor_name:
                return vendor_name
            continue
        return cleaned
    return None


def extract_with_rules(text):
    normalized = normalize(text)
    result = {
        "vendor": extract_vendor(text),
        "tax_code": None,
        "invoice_number": None,
        "date": None,
        "buyer": None,
        "description": None,
        "total_amount_vnd": None,
        "confidence": 0.0,
        "notes": "Extracted with regex fallback because local AI was unavailable.",
    }

    for key, pattern in PATTERNS.items():
        match = re.search(pattern, normalized, flags=re.I)
        if match:
            # normalize() is a 1:1 character translation plus lowercasing, so the
            # match spans line up with the original text. Slice the value out of
            # `text` to keep the real casing and diacritics (e.g. "HD-2026-0420",
            # "Cong ty Co phan Minh An") instead of the lowercased, accent-stripped
            # form that is only meant for matching.
            start, end = match.span(1)
            result[key] = text[start:end].strip()

    result["total_amount_vnd"] = amount_to_int(result["total_amount_vnd"])
    found = sum(1 for key, value in result.items() if key not in {"confidence", "notes"} and value is not None)
    result["confidence"] = round(found / 7, 2)
    return result
