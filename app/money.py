import re


def format_inr(paise):
    if paise is None:
        paise = 0
    if type(paise) is not int:
        raise TypeError("Currency amounts must be integer paise.")

    negative = paise < 0
    rupees, fraction = divmod(abs(paise), 100)
    digits = str(rupees)
    if len(digits) > 3:
        groups = [digits[-3:]]
        digits = digits[:-3]
        while digits:
            groups.insert(0, digits[-2:])
            digits = digits[:-2]
        whole = ",".join(groups)
    else:
        whole = digits

    amount = f"₹{whole}"
    if fraction:
        amount += f".{fraction:02d}"
    return f"-{amount}" if negative else amount


def format_rupees_input(paise):
    if type(paise) is not int or paise < 0:
        raise ValueError("Input currency must be non-negative integer paise.")
    rupees, fraction = divmod(paise, 100)
    return f"{rupees}.{fraction:02d}"


def parse_inr_to_paise(value):
    text = str(value).strip() if value is not None else ""
    if not re.fullmatch(r"-?\d+(?:\.\d{1,2})?", text):
        raise ValueError("Enter a valid amount with up to two decimal places.")

    negative = text.startswith("-")
    unsigned = text[1:] if negative else text
    whole, separator, fraction = unsigned.partition(".")
    paise = int(whole) * 100 + int((fraction if separator else "").ljust(2, "0") or "0")
    return -paise if negative else paise
