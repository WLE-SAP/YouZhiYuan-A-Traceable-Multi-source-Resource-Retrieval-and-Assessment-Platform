from __future__ import annotations

import html
import re
import unicodedata
from collections import Counter
from hashlib import blake2b
from typing import Iterable


_OPENCC = None
_OPENCC_CHECKED = False
_CJK = r"\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"


def _get_opencc():
    """Load OpenCC when installed; otherwise keep the original characters."""
    global _OPENCC, _OPENCC_CHECKED
    if not _OPENCC_CHECKED:
        _OPENCC_CHECKED = True
        try:
            from opencc import OpenCC  # type: ignore

            _OPENCC = OpenCC("t2s")
        except Exception:
            _OPENCC = None
    return _OPENCC


def clean_text(value: str | None, *, max_length: int = 4000) -> str:
    """Strip HTML/XML fragments, normalise whitespace and cap the length."""
    if not value:
        return ""
    text = html.unescape(str(value))
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("\u3000", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_length]


def normalize_text(value: str | None) -> str:
    text = unicodedata.normalize("NFKC", value or "").lower()
    converter = _get_opencc()
    if converter is not None:
        try:
            text = converter.convert(text)
        except Exception:
            pass
    return text


_TITLE_NOISE = [
    re.compile(r"^\s*\[(?:pdf|html|doc|ppt|epub)\]\s*", re.I),
    re.compile(r"\s*\((?:pdf|html|doc|ppt|epub|\d{1,2})\)\s*$", re.I),
    re.compile(r"\s*\[(?:j|eb/ol|m|c|d|r)\]\.?\s*$", re.I),
]


def normalize_title(value: str | None) -> str:
    """Normalise a title for comparison, not for display."""
    text = normalize_text(clean_text(value, max_length=1000))
    for pattern in _TITLE_NOISE:
        text = pattern.sub("", text)
    text = re.sub(rf"[^\w{_CJK}]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .;,:，。；：")
    return text


def title_block(normalized_title: str, width: int = 12) -> str:
    return re.sub(r"\s+", "", normalized_title)[:width] or "_"


def _hash64(value: str) -> int:
    return int.from_bytes(blake2b(value.encode("utf-8"), digest_size=8).digest(), "little")


def _simhash_tokens(text: str) -> Counter[str]:
    tokens: list[str] = []
    for match in re.finditer(rf"[a-z0-9]+|[{_CJK}]+", text):
        chunk = match.group(0)
        if re.fullmatch(rf"[{_CJK}]+", chunk):
            if len(chunk) == 1:
                tokens.append(chunk)
            else:
                tokens.extend(chunk[i : i + 2] for i in range(len(chunk) - 1))
                tokens.extend(chunk[i : i + 3] for i in range(len(chunk) - 2))
        else:
            tokens.append(chunk)
    return Counter(tokens)


def simhash_value(text: str) -> int:
    counts = _simhash_tokens(normalize_text(text))
    if not counts:
        return 0
    vectors = [0] * 64
    for token, weight in counts.items():
        hashed = _hash64(token)
        for bit in range(64):
            vectors[bit] += weight if (hashed >> bit) & 1 else -weight
    value = 0
    for bit, weight in enumerate(vectors):
        if weight > 0:
            value |= 1 << bit
    return value


def fingerprint_hex(text: str) -> str:
    return f"{simhash_value(text):016x}"


def fingerprint_bands(fingerprint: str) -> tuple[str, str, str, str]:
    fingerprint = (fingerprint or "0" * 16).rjust(16, "0")[-16:]
    return fingerprint[0:4], fingerprint[4:8], fingerprint[8:12], fingerprint[12:16]


def hamming_distance(left: str | int, right: str | int) -> int:
    if isinstance(left, str):
        left = int(left, 16)
    if isinstance(right, str):
        right = int(right, 16)
    return (int(left) ^ int(right)).bit_count()


def hash_embedding(text: str, dim: int = 512) -> list[float]:
    """Deterministic, dependency-free 512-d hashing vector for offline use."""
    text = normalize_text(text)[:3000]
    if not text or dim <= 0:
        return [0.0] * max(dim, 1)

    features: list[str] = []
    words = re.findall(r"[a-z0-9]+", text)
    for word in words:
        features.append(f"w:{word}")
        if len(word) >= 3:
            for n in (3, 4):
                if len(word) >= n:
                    features.extend(f"c:{word[i : i + n]}" for i in range(len(word) - n + 1))
    for run in re.findall(rf"[{_CJK}]+", text):
        features.extend(f"z:{ch}" for ch in run)
        for n in (2, 3):
            if len(run) >= n:
                features.extend(f"z:{run[i : i + n]}" for i in range(len(run) - n + 1))
    if not words and not re.search(rf"[{_CJK}]", text):
        features = re.findall(r"\S", text)

    vector = [0.0] * dim
    for feature in features:
        digest = blake2b(feature.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if digest[4] & 1 else -1.0
        vector[index] += sign
    norm = sum(value * value for value in vector) ** 0.5
    if norm == 0:
        return [0.0] * dim
    return [round(value / norm, 6) for value in vector]


def cosine_similarity(left: Iterable[float] | None, right: Iterable[float] | None) -> float:
    if left is None or right is None:
        return 0.0
    left_list = list(left)
    right_list = list(right)
    if not left_list or len(left_list) != len(right_list):
        return 0.0
    dot = sum(a * b for a, b in zip(left_list, right_list))
    norm_left = sum(a * a for a in left_list) ** 0.5
    norm_right = sum(b * b for b in right_list) ** 0.5
    if norm_left == 0 or norm_right == 0:
        return 0.0
    return dot / (norm_left * norm_right)


def infer_difficulty(title: str, summary: str = "") -> str:
    text = normalize_text(f"{title} {summary[:400]}")
    intro = ("introductory", "introduction", "basics", "beginner", "entry level", "入门", "基础")
    advanced = ("advanced", "research frontier", "graduate", "进阶", "前沿", "高阶")
    if any(word in text for word in advanced):
        return "进阶"
    if any(word in text for word in intro):
        return "入门"
    return "通用"

