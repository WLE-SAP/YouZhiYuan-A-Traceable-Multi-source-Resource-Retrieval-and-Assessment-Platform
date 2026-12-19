from __future__ import annotations

import math

from app.processing.normalize import (
    cosine_similarity,
    fingerprint_bands,
    fingerprint_hex,
    hamming_distance,
    hash_embedding,
    infer_difficulty,
    normalize_text,
    normalize_title,
)


def test_normalize_title_removes_noise_and_width_variants():
    assert normalize_title("  [PDF] Ｉｎｆｏｒｍａｔｉｏｎ　Ｒｅｔｒｉｅｖａｌ (1) ") == (
        "information retrieval"
    )
    assert normalize_title("A Survey on Retrieval.") == "a survey on retrieval"
    assert normalize_title("") == ""


def test_normalize_text_nfkc_and_lowercase():
    assert normalize_text("ＡＢＣ １２３") == "abc 123"


def test_simhash_is_stable_and_near_duplicate_detected():
    left = "Information retrieval systems for academic search"
    right = "Information retrieval systems for academic search!"
    other = "Cooking recipes with seasonal vegetables"
    left_fp = fingerprint_hex(left)
    right_fp = fingerprint_hex(right)
    other_fp = fingerprint_hex(other)
    assert left_fp == fingerprint_hex(left)
    assert len(left_fp) == 16
    assert hamming_distance(left_fp, right_fp) <= 3
    assert hamming_distance(left_fp, other_fp) > 3
    assert all(len(band) == 4 for band in fingerprint_bands(left_fp))


def test_hash_embedding_similarity():
    a = hash_embedding("machine learning for information retrieval", 512)
    b = hash_embedding("machine learning for information retrieval", 512)
    c = hash_embedding("machine learning for information retrieval", 256)
    unrelated = hash_embedding("classical Chinese poetry and gardens", 512)
    assert len(a) == 512
    assert len(c) == 256
    assert math.isclose(cosine_similarity(a, b), 1.0, rel_tol=1e-6)
    assert cosine_similarity(a, unrelated) < 0.5
    assert cosine_similarity(None, a) == 0.0


def test_difficulty_heuristic():
    assert infer_difficulty("Introduction to Algorithms") == "入门"
    assert infer_difficulty("Advanced Topics in Machine Learning") == "进阶"
    assert infer_difficulty("Survey of Databases") == "通用"

