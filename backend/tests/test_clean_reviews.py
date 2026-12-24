"""Tests for the review filter: what counts as English, and what is removed from a block."""

from collections import Counter

import pytest
from clean_reviews import clean_review_block, is_english


@pytest.mark.parametrize(
    "text",
    [
        "Good quality cable, fast charging works.",
        "Main issue is the battery, not good to me",  # "main" and "me" are also Hindi words
        "I have an iPhone SE, works fine",
        "gud prodct, delivery was very fst",  # typos are still English
        "Bought it for 1,099 and it is worth it 👍",
        "It was worth every single paisa I spent on it",  # one Hindi word in a long sentence
    ],
)
def test_english_is_kept(text):
    assert is_english(text)


@pytest.mark.parametrize(
    "text",
    [
        "बहुत अच्छा",  # Hindi
        "Very good product, बहुत अच्छा है",  # English and Hindi mixed
        "রিমোট কাজ করছে",  # Bengali
        "நல்ல தயாரிப்பு",  # Tamil
    ],
)
def test_indian_scripts_are_not_english(text):
    assert not is_english(text)


@pytest.mark.parametrize(
    "text",
    [
        "Sound achi hai",
        "Paisa wasul hai",
        "SOUND ACHI HAI",  # upper case must not matter
        "Ab mujhe computer ki jarurat nahi padti",
    ],
)
def test_hinglish_is_not_english(text):
    assert not is_english(text)


def test_only_the_hinglish_sentence_is_removed():
    removed = Counter()
    text = clean_review_block("Good quality,Sound achi hai,Fast delivery", removed)
    assert text == "Good quality, Fast delivery"
    assert removed["non-English sentences"] == 1


def test_link_is_removed_and_text_after_it_is_kept():
    removed = Counter()
    text = clean_review_block("Nice cable,https://example.com/a/71r._SY88.jpg,Works well", removed)
    assert text == "Nice cable, Works well"
    assert removed["links"] == 1


def test_link_joined_to_the_next_review_does_not_remove_it():
    text = clean_review_block("Nice,https://example.com/a.jpgWorks well", Counter())
    assert text == "Nice, Works well"


def test_punctuation_only_pieces_are_removed():
    assert clean_review_block("Good,-,..,Sturdy", Counter()) == "Good, Sturdy"


def test_emojis_and_numbers_are_kept():
    assert clean_review_block("Paid ₹1,099 only 👍", Counter()) == "Paid ₹1,099 only 👍"


def test_block_with_no_english_becomes_empty():
    assert clean_review_block("Sound achi hai,बहुत अच्छा", Counter()) == ""
