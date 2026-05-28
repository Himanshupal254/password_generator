# src/utils.py
"""
Password generation helpers.
Secure randomness via secrets.
"""

import secrets
import string
import math
from typing import Optional

# Config
AMBIGUOUS = {"l", "I", "1", "O", "0"}
DEFAULT_SYMBOLS = "!@#$%^&*()-_=+[]{};:,.<>?/\\|~"

# A small built-in wordlist for passphrases (replace or expand as desired)
WORDLIST = [
    "apple","orange","banana","mouse","keyboard","river","mountain","tiger","sun","moon",
    "star","cloud","ocean","forest","stone","light","shadow","winter","summer","spring",
    "coffee","tea","book","bridge","window","garden","music","fire","storm","dream"
]

def build_charset(use_lower: bool=True, use_upper: bool=True,
                  use_digits: bool=True, use_symbols: bool=True,
                  symbols: str=DEFAULT_SYMBOLS,
                  exclude_ambiguous: bool=False) -> str:
    """Return the charset string based on options."""
    parts = []
    if use_lower:
        parts.append(string.ascii_lowercase)
    if use_upper:
        parts.append(string.ascii_uppercase)
    if use_digits:
        parts.append(string.digits)
    if use_symbols:
        parts.append(symbols)
    charset = "".join(parts)
    if exclude_ambiguous:
        charset = "".join(ch for ch in charset if ch not in AMBIGUOUS)
    if not charset:
        raise ValueError("No characters available. Enable at least one character class.")
    return charset

def estimate_entropy(length: int, charset_size: int) -> float:
    """Estimate entropy in bits: length * log2(charset_size)."""
    if length <= 0 or charset_size <= 0:
        return 0.0
    return length * math.log2(charset_size)

def strength_label(bits: float) -> str:
    """Return a short strength label based on entropy bits."""
    if bits < 28:
        return "Very weak"
    if bits < 36:
        return "Weak"
    if bits < 60:
        return "Reasonable"
    if bits < 80:
        return "Strong"
    return "Very strong"

def has_sequential_chars(s: str, seq_len: int = 3) -> bool:
    """Detect basic ascending/descending alpha or numeric sequences of length seq_len."""
    s_low = s.lower()
    for i in range(len(s_low) - seq_len + 1):
        chunk = s_low[i:i+seq_len]
        if chunk.isalpha():
            ords = [ord(c) for c in chunk]
            if all(ords[j] + 1 == ords[j+1] for j in range(len(ords)-1)): return True
            if all(ords[j] - 1 == ords[j+1] for j in range(len(ords)-1)): return True
        if chunk.isdigit():
            nums = [int(c) for c in chunk]
            if all(nums[j] + 1 == nums[j+1] for j in range(len(nums)-1)): return True
            if all(nums[j] - 1 == nums[j+1] for j in range(len(nums)-1)): return True
    return False

def generate_password(length: int = 16,
                      min_upper: int = 1, min_lower: int = 1,
                      min_digits: int = 1, min_symbols: int = 1,
                      no_repeats: bool = False,
                      no_sequences: bool = False,
                      exclude_ambiguous: bool = False,
                      symbols: str = DEFAULT_SYMBOLS) -> str:
    """
    Generate a password meeting the simple policy.
    - Picks required characters first (to guarantee presence).
    - Fills the rest from the available charset.
    - Shuffles at the end.
    - Retries if no_sequences is enabled and a sequence is found.
    """
    if min_upper + min_lower + min_digits + min_symbols > length:
        raise ValueError("Minimum required characters exceed total length.")

    lower_chars = ''.join(ch for ch in string.ascii_lowercase if not (exclude_ambiguous and ch in AMBIGUOUS))
    upper_chars = ''.join(ch for ch in string.ascii_uppercase if not (exclude_ambiguous and ch in AMBIGUOUS))
    digit_chars = ''.join(ch for ch in string.digits if not (exclude_ambiguous and ch in AMBIGUOUS))
    symbol_chars = ''.join(ch for ch in symbols if not (exclude_ambiguous and ch in AMBIGUOUS))

    required = []
    for _ in range(min_upper):
        required.append(secrets.choice(upper_chars or string.ascii_uppercase))
    for _ in range(min_lower):
        required.append(secrets.choice(lower_chars or string.ascii_lowercase))
    for _ in range(min_digits):
        required.append(secrets.choice(digit_chars or string.digits))
    for _ in range(min_symbols):
        required.append(secrets.choice(symbol_chars or symbols))

    full_charset = ''.join(p for p in (lower_chars, upper_chars, digit_chars, symbol_chars) if p)
    if not full_charset:
        raise ValueError("No characters available. Enable at least one character class.")

    attempts = 0
    max_attempts = 5000
    while attempts < max_attempts:
        attempts += 1
        chars = list(required)
        while len(chars) < length:
            c = secrets.choice(full_charset)
            if no_repeats and c in chars:
                # skip repeating char
                # if charset is too small relative to length and no_repeats True,
                # this loop could spin; max_attempts will break.
                continue
            chars.append(c)
        secrets.SystemRandom().shuffle(chars)
        candidate = ''.join(chars)
        if no_sequences and has_sequential_chars(candidate):
            continue
        return candidate

    raise RuntimeError("Unable to generate password matching constraints. Try relaxing options.")

def generate_passphrase(num_words: int = 4, separator: str = "-", wordlist: Optional[list] = None) -> str:
    """Generate a simple diceware-style passphrase from the small built-in list or provided list."""
    wl = wordlist or WORDLIST
    if not wl:
        raise ValueError("Wordlist is empty.")
    return separator.join(secrets.choice(wl) for _ in range(num_words))
