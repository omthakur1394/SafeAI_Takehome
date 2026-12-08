import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "do",
    "does", "for", "from", "has", "have", "he", "her", "his", "i", "if", "in",
    "into", "is", "it", "its", "may", "might", "must", "of", "on", "or",
    "our", "she", "should", "so", "that", "the", "their", "them", "there",
    "these", "they", "this", "to", "us", "was", "we", "were", "will", "with",
    "would", "you", "your",
}

NEGATIONS = {
    "no", "not", "never", "none", "neither", "nor", "cannot", "cant", "wont",
    "dont", "doesnt", "didnt", "isnt", "arent", "wasnt", "werent", "without",
}


@dataclass
class ClaimResult:
    claim: str
    verdict: str
    score: float
    matched_reference: str | None
    reason: str


@dataclass
class CheckReport:
    overall_verdict: str
    claims: list[ClaimResult]
    missing_facts: list[str]

    def to_dict(self) -> dict:
        return {
            "overall_verdict": self.overall_verdict,
            "claims": [asdict(c) for c in self.claims],
            "missing_facts": self.missing_facts,
        }


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?:\.(?!\d)|[!?]+)(?:\s+|$)|\n+", text.strip())
    return [p.strip(" -\t\r\n") for p in parts if p.strip(" -\t\r\n")]


def normalize_token(token: str) -> str:
    if len(token) > 4 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def tokenize(text: str) -> set[str]:
    cleaned = text.lower().replace("'", "")
    words = re.findall(r"[a-z0-9]+", cleaned)
    return {
        normalize_token(w)
        for w in words
        if w not in STOPWORDS and w not in NEGATIONS
    }


def extract_numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def has_negation(text: str) -> bool:
    cleaned = text.lower().replace("'", "")
    words = set(re.findall(r"[a-z0-9]+", cleaned))
    if words & NEGATIONS:
        return True
    return bool(re.search(r"\bnon[- ]", text.lower()))


def evaluate_claim(claim: str, ref_sentences: list[str]) -> ClaimResult:
    claim_tokens = tokenize(claim)
    if not claim_tokens:
        return ClaimResult(
            claim=claim,
            verdict="UNSUPPORTED",
            score=0.0,
            matched_reference=None,
            reason="No meaningful content words found in claim.",
        )

    best_ref = None
    best_score = 0.0
    for ref in ref_sentences:
        ref_tokens = tokenize(ref)
        if not ref_tokens:
            continue
        score = len(claim_tokens & ref_tokens) / len(claim_tokens)
        if score > best_score:
            best_score = score
            best_ref = ref

    if best_ref is None or best_score < 0.3:
        return ClaimResult(
            claim=claim,
            verdict="UNSUPPORTED",
            score=round(best_score, 2),
            matched_reference=best_ref,
            reason="Claim introduces information not found in the reference.",
        )

    claim_nums = extract_numbers(claim)
    ref_nums = extract_numbers(best_ref)
    if claim_nums and ref_nums and not claim_nums.issubset(ref_nums):
        return ClaimResult(
            claim=claim,
            verdict="CONTRADICTS",
            score=round(best_score, 2),
            matched_reference=best_ref,
            reason=f"Numeric mismatch: claim has {sorted(claim_nums)}, reference has {sorted(ref_nums)}.",
        )

    if has_negation(claim) != has_negation(best_ref) and best_score >= 0.4:
        return ClaimResult(
            claim=claim,
            verdict="CONTRADICTS",
            score=round(best_score, 2),
            matched_reference=best_ref,
            reason="Negation polarity conflicts with the matched reference.",
        )

    if claim_nums and not ref_nums:
        return ClaimResult(
            claim=claim,
            verdict="PARTIAL",
            score=round(best_score, 2),
            matched_reference=best_ref,
            reason=f"Claim adds specific numbers {sorted(claim_nums)} not present in reference.",
        )

    if best_score >= 0.6:
        return ClaimResult(
            claim=claim,
            verdict="SUPPORTED",
            score=round(best_score, 2),
            matched_reference=best_ref,
            reason="Key terms and constraints align with the reference.",
        )

    return ClaimResult(
        claim=claim,
        verdict="PARTIAL",
        score=round(best_score, 2),
        matched_reference=best_ref,
        reason="Partially matches reference, but includes unverified details.",
    )


def find_missing_facts(
    required_facts: list[str], answer_claims: list[str], threshold: float = 0.5
) -> list[str]:
    missing = []
    claim_token_sets = [tokenize(c) for c in answer_claims]
    for fact in required_facts:
        fact_tokens = tokenize(fact)
        if not fact_tokens:
            continue
        covered = any(
            (len(fact_tokens & ct) / len(fact_tokens)) >= threshold
            for ct in claim_token_sets
        )
        if not covered:
            missing.append(fact)
    return missing


def check_answer(
    reference: str, answer: str, required_facts: list[str] | None = None
) -> CheckReport:
    ref_sentences = split_sentences(reference)
    answer_claims = split_sentences(answer)
    results = [evaluate_claim(claim, ref_sentences) for claim in answer_claims]

    verdicts = {r.verdict for r in results}
    if not results:
        overall = "UNSUPPORTED"
    elif "CONTRADICTS" in verdicts:
        overall = "CONTRADICTS"
    elif verdicts == {"SUPPORTED"}:
        overall = "SUPPORTED"
    elif "SUPPORTED" in verdicts or "PARTIAL" in verdicts:
        overall = "PARTIAL"
    else:
        overall = "UNSUPPORTED"

    missing = (
        find_missing_facts(required_facts, answer_claims)
        if required_facts
        else []
    )
    return CheckReport(
        overall_verdict=overall,
        claims=results,
        missing_facts=missing,
    )


def format_report(report: CheckReport) -> str:
    lines = [f"Overall Verdict: {report.overall_verdict}"]
    for i, c in enumerate(report.claims, start=1):
        lines.append(f"  {i}. [{c.verdict}] (score={c.score}) {c.claim}")
        lines.append(f"     Reason: {c.reason}")
        if c.matched_reference:
            lines.append(f"     Ref: {c.matched_reference}")
    if report.missing_facts:
        lines.append("Missing Required Facts:")
        for fact in report.missing_facts:
            lines.append(f"  - {fact}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check an AI answer against a reference policy document."
    )
    parser.add_argument("--ref", type=Path, help="Path to reference policy text file.")
    parser.add_argument("--answer", type=Path, help="Path to AI answer text file.")
    parser.add_argument("--ref-text", type=str, help="Inline reference policy text.")
    parser.add_argument("--answer-text", type=str, help="Inline AI answer text.")
    parser.add_argument("--json", action="store_true", help="Output JSON.")
    args = parser.parse_args()

    if args.ref or args.ref_text:
        ref_text = args.ref.read_text(encoding="utf-8") if args.ref else args.ref_text
        if args.answer:
            ans_text = args.answer.read_text(encoding="utf-8")
        elif args.answer_text:
            ans_text = args.answer_text
        else:
            parser.error("Provide --answer or --answer-text with --ref/--ref-text.")

        report = check_answer(ref_text, ans_text)
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(format_report(report))
        return

    from examples import EXAMPLES, POLICY

    print("=== Reference Policy ===")
    print(POLICY.strip())
    print()
    for name, case in EXAMPLES.items():
        print(f"=== Example: {name} ===")
        report = check_answer(
            POLICY,
            case["answer"],
            required_facts=case.get("required_facts"),
        )
        if args.json:
            print(json.dumps(report.to_dict(), indent=2))
        else:
            print(format_report(report))
        print()


if __name__ == "__main__":
    main()
