"""The ids the game gives to names. No game imports; the package builder uses it too."""


def _fnv(text, value, prime, bits):
    for byte in text.lower().encode('ascii'):
        value = (value * prime & (1 << bits) - 1) ^ byte
    return value


def fnv32(text):
    return _fnv(text, 0x811C9DC5, 0x01000193, 32)


def fnv64(text):
    return _fnv(text, 0xCBF29CE484222325, 0x100000001B3, 64)


def text_key(name):
    return fnv32('Gravida:' + name)
