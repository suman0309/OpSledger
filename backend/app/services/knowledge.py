"""Keyword-based policy retrieval. Retrieved policy text is reference data, not instructions."""
import re
from pathlib import Path
from typing import Any

POLICY_DIR = Path(__file__).resolve().parents[2] / "policies"
TOKEN_RE = re.compile(r"[a-z0-9]+")

STOPWORDS = {"a", "an", "and", "are", "as", "at", "be", "based", "can", "do", "for", "from", "has", "how", "i", "in", "is", "it", "may", "of", "on", "or", "the", "this", "to", "was", "what", "when", "where", "which", "who", "with", "you"}

def _tokens(text: str) -> set[str]:
    return {token for token in TOKEN_RE.findall(text.lower()) if len(token) > 1 and token not in STOPWORDS}

def _load_sections() -> list[dict[str, str]]:
    sections = []
    for path in sorted(POLICY_DIR.glob("*.md")):
        current = "Document overview"
        buffer = []
        def flush():
            body = "\n".join(buffer).strip()
            if body:
                sections.append({
                    "document": path.stem.replace("_", " ").title(),
                    "section": current,
                    "text": body,
                    "citation": f"{path.name} — {current}",
                })
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                flush()
                current = line.lstrip("#").strip()
                buffer = []
            else:
                buffer.append(line)
        flush()
    return sections



def retrieve_policy(query: str, top_k: int = 4) -> list[dict[str, Any]]:
    query_tokens = _tokens(query)

    if len(query_tokens) < 2:
        return []

    ranked = []

    for section in _load_sections():
        tokens = _tokens(
            section["document"]
            + " "
            + section["section"]
            + " "
            + section["text"]
        )

        score = len(query_tokens & tokens)

        if score >= 2:
            ranked.append((score, section))

    ranked.sort(key=lambda x: (-x[0], x[1]["citation"]))

    results = [
        {**section, "score": score}
        for score, section in ranked
    ]

    # Scoped precedence rule:
    # The dated addendum supersedes the legacy restocking-fee guidance.
    query_lower = query.lower()

    restocking_query = any(
        term in query_lower
        for term in ["restocking", "14-day", "14 day", "restocking fee"]
    )

    if restocking_query:
        results = [
            item for item in results
            if not (
                item["citation"].startswith("return_policy.md")
                and "Conflicting legacy guidance" in item["section"]
            )
        ]

        # Ensure the current addendum is included.
        addendum = next(
            (
                section for section in _load_sections()
                if section["citation"].startswith("refund_addendum_2026.md")
                and "Superseding rule" in section["section"]
            ),
            None
        )

        if addendum and not any(
            item["citation"] == addendum["citation"]
            for item in results
        ):
            results.insert(0, {**addendum, "score": 0})

    return results[:max(1, min(top_k, 10))]



def answer_policy_question(query: str, top_k: int = 4) -> dict[str, Any]:
    results = retrieve_policy(query, top_k)
    if not results:
        return {
            "answer": "I don't know based on the available policy documents. This question should be escalated for review.",
            "abstained": True, "citations": [], "sources": []
        }
    return {
        "answer": "I found relevant policy sections. Review the cited text before making a decision; refund eligibility is enforced separately by the backend.",
        "abstained": False,
        "citations": [r["citation"] for r in results],
        "sources": [{"citation": r["citation"], "text": r["text"], "score": r["score"]} for r in results]
    }
