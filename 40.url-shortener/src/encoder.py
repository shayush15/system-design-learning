ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)


def encode_base62(num: int, min_len: int = 6) -> str:
    if num < 0:
        raise ValueError("num must be non-negative")
    if num == 0:
        return ALPHABET[0].rjust(min_len, ALPHABET[0])
    chars: list[str] = []
    while num > 0:
        num, rem = divmod(num, BASE)
        chars.append(ALPHABET[rem])
    return "".join(reversed(chars)).rjust(min_len, ALPHABET[0])
