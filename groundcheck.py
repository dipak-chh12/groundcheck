#!/usr/bin/env python3
"""Deterministic groundedness checker for policy-based AI answers.

This is intentionally a small, explainable prototype. It does not call an AI
model: it compares answer claims with policy sentences using token overlap and
checks for a few obvious contradictions such as mismatched numbers or
negations.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "can",
    "customers",
    "customer",
    "for",
    "from",
    "in",
    "is",
    "it",
    "may",
    "of",
    "on",
    "or",
    "that",
    "the",
    "their",
    "them",
    "they",
    "this",
    "to",
    "we",
    "will",
    "with",
    "you",
    "your",
}

NEGATION_WORDS = {
    "cannot",
    "ineligible",
    "never",
    "no",
    "not",
    "non-refundable",
    "nonrefundable",
}

OPPOSITE_PAIRS = (
    ("used", "unused"),
    ("refundable", "non-refundable"),
    ("refundable", "nonrefundable"),
    ("eligible", "ineligible"),
    ("can", "cannot"),
    ("allowed", "not allowed"),
    ("immediately", "within"),
    ("original", "any"),
    ("pay", "responsible"),
)


@dataclass
class ClaimResult:
    claim: str
    verdict: str
    evidence: str | None
    score: float
    reason: str


@dataclass
class GroundingResult:
    overall_verdict: str
    claims: list[ClaimResult]
    missing_facts: list[str]
    flags: list[str]


def split_sentences(text: str) -> list[str]:
    """Split plain text into short claims/sentences."""

    pieces = re.split(r"(?:[.!?]+|\n+|;)+", text)
    return [piece.strip() for piece in pieces if piece.strip()]


def canonical_token(token: str) -> str:
    """Normalize a word enough to match simple singular/plural variants."""

    token = token.lower()
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("s") and not token.endswith("ss") and len(token) > 3:
        return token[:-1]
    return token


def tokens(text: str, include_stopwords: bool = False) -> set[str]:
    raw_tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+(?:-[a-z]+)?", text.lower())
    normalized = {canonical_token(token) for token in raw_tokens}
    if include_stopwords:
        return normalized
    return {token for token in normalized if token not in STOPWORDS}


def token_list(text: str) -> list[str]:
    raw_tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+(?:-[a-z]+)?", text.lower())
    return [canonical_token(token) for token in raw_tokens]


def phrase_present(text: str, phrase: str) -> bool:
    phrase_tokens = [canonical_token(token) for token in re.findall(
        r"\d+(?:\.\d+)?|[a-z]+(?:-[a-z]+)?", phrase.lower()
    )]
    text_tokens = token_list(text)
    width = len(phrase_tokens)
    return any(
        text_tokens[index : index + width] == phrase_tokens
        for index in range(len(text_tokens) - width + 1)
    )


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def has_negation(text: str) -> bool:
    lowered = text.lower()
    return any(word in lowered for word in NEGATION_WORDS) or bool(
        re.search(r"\b(?:not|never|no|cannot)\b", lowered)
    )


def overlap_score(claim: str, reference: str) -> float:
    claim_tokens = tokens(claim)
    reference_tokens = tokens(reference)
    if not claim_tokens:
        return 0.0
    return len(claim_tokens & reference_tokens) / len(claim_tokens)


def opposite_claim(claim: str, reference: str) -> bool:
    for left, right in OPPOSITE_PAIRS:
        if phrase_present(claim, left) and phrase_present(reference, right):
            return True
        if phrase_present(claim, right) and phrase_present(reference, left):
            return True

    # "eligible" is also a token inside "not eligible", so handle this pair
    # explicitly to avoid calling two identical negative statements opposite.
    if (
        phrase_present(claim, "eligible")
        and not phrase_present(claim, "not eligible")
        and phrase_present(reference, "not eligible")
    ) or (
        phrase_present(reference, "eligible")
        and not phrase_present(reference, "not eligible")
        and phrase_present(claim, "not eligible")
    ):
        return True

    claim_numbers = numbers(claim)
    reference_numbers = numbers(reference)
    if claim_numbers and reference_numbers and claim_numbers != reference_numbers:
        return True

    if has_negation(claim) != has_negation(reference):
        # Only treat negation as a contradiction when the claim has meaningful
        # lexical overlap with the evidence; otherwise it may simply be about
        # a different topic.
        return overlap_score(claim, reference) >= 0.35

    return False


def best_evidence(claim: str, reference_sentences: Iterable[str]) -> tuple[str | None, float]:
    best_sentence: str | None = None
    best_score = 0.0
    for sentence in reference_sentences:
        score = overlap_score(claim, sentence)
        if score > best_score:
            best_sentence = sentence
            best_score = score
    return best_sentence, best_score


def classify_claim(claim: str, reference_sentences: list[str]) -> ClaimResult:
    evidence, score = best_evidence(claim, reference_sentences)

    if evidence and opposite_claim(claim, evidence):
        return ClaimResult(
            claim=claim,
            verdict="contradicted",
            evidence=evidence,
            score=round(score, 3),
            reason="The claim conflicts with the closest policy sentence.",
        )

    if evidence and score >= 0.65:
        return ClaimResult(
            claim=claim,
            verdict="supported",
            evidence=evidence,
            score=round(score, 3),
            reason="The policy contains the claim's key facts.",
        )

    return ClaimResult(
        claim=claim,
        verdict="unsupported",
        evidence=evidence,
        score=round(score, 3),
        reason="The policy does not contain enough matching facts.",
    )


def find_missing_facts(
    reference_sentences: list[str], answer_claims: list[str]
) -> list[str]:
    """Find substantive policy sentences not sufficiently covered by the answer."""

    missing: list[str] = []
    for fact in reference_sentences:
        # Skip headings and very short fragments that are unlikely to be facts.
        if fact.lower().strip().endswith("policy") or len(tokens(fact)) < 3:
            continue
        coverage = max(
            (overlap_score(fact, claim) for claim in answer_claims),
            default=0.0,
        )
        if coverage < 0.55:
            missing.append(fact)
    return missing


def check_grounding(reference_text: str, answer_text: str) -> GroundingResult:
    """Check an answer against a reference policy document."""

    reference_sentences = split_sentences(reference_text)
    answer_claims = split_sentences(answer_text)

    claim_results = [
        classify_claim(claim, reference_sentences) for claim in answer_claims
    ]
    supported_count = sum(result.verdict == "supported" for result in claim_results)

    if claim_results and supported_count == len(claim_results):
        overall = "supported"
    elif supported_count > 0:
        overall = "partially_supported"
    else:
        overall = "unsupported"

    flags: list[str] = []
    if not claim_results or all(result.score < 0.2 for result in claim_results):
        flags.append("off_topic")
    if any(result.verdict == "contradicted" for result in claim_results):
        flags.append("contradicts_reference")

    return GroundingResult(
        overall_verdict=overall,
        claims=claim_results,
        missing_facts=find_missing_facts(reference_sentences, answer_claims),
        flags=flags,
    )


def load_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check whether an AI answer is grounded in a reference policy."
    )
    parser.add_argument("--reference", required=True, help="Path to the policy text")
    parser.add_argument("--answer", required=True, help="Path to the AI answer text")
    parser.add_argument(
        "--pretty", action="store_true", help="Print indented JSON output"
    )
    args = parser.parse_args()

    result = check_grounding(load_text(args.reference), load_text(args.answer))
    output = json.dumps(asdict(result), indent=2 if args.pretty else None)
    print(output)


if __name__ == "__main__":
    main()
