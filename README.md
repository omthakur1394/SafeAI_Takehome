# Policy Claim Checker

A lightweight, deterministic Python checker that compares an AI-generated support answer against a reference policy document and returns a verdict for each claim.

## Quick Start

Run the built-in examples with one command (uses Python standard library only):

```bash
python checker.py
```

Check custom files or inline text:

```bash
python checker.py --ref policy.txt --answer answer.txt
python checker.py --ref-text "Refunds are allowed within 30 days." --answer-text "Refunds are allowed within 60 days."
```

Run the web UI with one command:

```bash
python app.py
```

Then open `http://127.0.0.1:8000` in your browser.

Run the test suite:

```bash
python -m unittest -v
```

## How It Works

1. **Sentence & claim splitting**: Splits the reference policy and AI answer into individual sentences/claims.
2. **Token normalization**: Lowercases text, strips punctuation, removes stopwords and negation words, and applies basic plural normalization.
3. **Claim evaluation**:
   - Finds the closest reference sentence by content-word overlap (`len(claim_tokens & ref_tokens) / len(claim_tokens)`).
   - Flags `CONTRADICTS` if numbers differ from the matched reference or if negation polarity (`no`, `not`, `non-`, etc.) conflicts.
   - Flags `SUPPORTED` when overlap is high (`>= 0.6`) without conflicts, `PARTIAL` for mid-range overlap (`>= 0.3`) or unverified numbers, and `UNSUPPORTED` below `0.3`.
4. **Missing required facts (optional)**: When `required_facts` are passed to `check_answer()`, any required fact not covered by the answer is reported in `missing_facts`.

## Included Examples

Defined in `examples.py` and verified in `test_checker.py`:
- `supported`: Every claim aligns with the policy (plus demonstrates `missing_facts` detection).
- `unsupported`: Confidently invents perks and support channels not in the policy.
- `in_between`: Mixes one accurate policy claim with one fabricated claim.
- `contradicts`: Conflicts with policy numbers (`60 days` vs `30 days`) and negation (`refundable` vs `non-refundable`).
- `off_topic`: Unrelated statements with no policy support.

## Where This Checker Gets It Wrong & What I'd Change

- **Paraphrasing & synonyms**: Because matching relies on exact normalized token overlap, valid paraphrases using different words (e.g., *"no cost"* vs *"free"*, *"within one month"* vs *"within 30 days"*) can be downgraded to `PARTIAL` or `UNSUPPORTED`.
- **Multi-sentence or compound claims**: A single sentence containing two clauses (one true, one false) is scored as one claim instead of being split into atomic propositions.
- **What I'd do differently**: Split compound sentences into atomic claims and add a semantic similarity / NLI (Natural Language Inference) pass—or a small local/hosted cross-encoder—after the fast deterministic number/negation checks so paraphrases are handled accurately while keeping deterministic guardrails for numbers and negations.
