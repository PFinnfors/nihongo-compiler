from __future__ import annotations

from typing import TYPE_CHECKING

from api.models.schemas import StructuralError

if TYPE_CHECKING:
    import spacy.tokens

# Common animate nouns (hiragana lemmas). Expandable over time.
ANIMATE_NOUNS: set[str] = {
    # People
    "ひと", "こども", "おとな", "おとこ", "おんな",
    "せんせい", "がくせい", "ともだち", "かぞく",
    "おかあさん", "おとうさん", "おねえさん", "おにいさん",
    "いもうと", "おとうと", "あかちゃん",
    # Animals
    "いぬ", "ねこ", "とり", "さかな", "うま", "うし",
    "ぶた", "ひつじ", "さる", "うさぎ", "ねずみ",
    "むし", "どうぶつ",
    # Kanji forms
    "人", "子供", "大人", "男", "女",
    "先生", "学生", "友達", "家族",
    "犬", "猫", "鳥", "魚", "馬", "牛",
    "豚", "羊", "猿", "兎", "鼠",
    "虫", "動物",
}


def _build_iru_suggestion(verb_token) -> str:
    """Build the いる replacement for an ある verb token + its auxiliaries.

    GiNZA tokenizes e.g. "あります" as "あり"(VERB) + "ます"(AUX).
    ある 連用形 "あり" → いる 連用形 "い", so "あります" → "います".
    ある 終止形 "ある" → いる 終止形 "いる".
    """
    # Map ある conjugated forms to いる equivalents
    aru_to_iru = {
        "ある": "いる",   # 終止形 (dictionary/plain)
        "あり": "い",     # 連用形 (before ます, た, etc.)
        "あれ": "いれ",   # 仮定形 (conditional)
        "あら": "いら",   # 未然形 (before ない — though いない is more common)
        "あっ": "いっ",   # 促音便 (before た)
    }
    verb_form = aru_to_iru.get(verb_token.text, "いる")

    # Collect following auxiliaries (ます, た, etc.)
    aux_text = ""
    for child in verb_token.children:
        if child.dep_ == "aux" and child.i > verb_token.i:
            aux_text += child.text

    return verb_form + aux_text


def check_animate_existence(doc: spacy.tokens.Doc) -> list[StructuralError]:
    """Check for ある used with animate nouns (should be いる)."""
    errors: list[StructuralError] = []

    for token in doc:
        if token.lemma_ != "ある" or token.pos_ != "VERB":
            continue

        animate_noun = None

        # Look for an animate subject in the dependency tree
        for child in token.children:
            if child.dep_ in ("nsubj", "nsubj:pass", "dislocated") and (
                child.lemma_ in ANIMATE_NOUNS
            ):
                animate_noun = child
                break

        # Fallback: check via particle が positionally
        if animate_noun is None and token.i >= 2:
            prev = doc[token.i - 1]
            prev_prev = doc[token.i - 2]
            if prev.text == "が" and prev_prev.lemma_ in ANIMATE_NOUNS:
                animate_noun = prev_prev

        if animate_noun is not None:
            errors.append(
                StructuralError(
                    type="grammar",
                    rule="animate-existence",
                    message=(
                        f"Use いる instead of ある for "
                        f"'{animate_noun.text}' (animate noun)"
                    ),
                    suggestion=_build_iru_suggestion(token),
                )
            )

    return errors
