"""
============================================================
PRD-to-User-Story Weighted Scorer
============================================================
Based on two-layer evaluation architecture:

LAYER 1 — Intrinsic Quality (QUS Framework + INVEST)
  - Syntactic  : Well-formed, Atomic, Minimal
  - Pragmatic  : Full sentence, Estimable, Uniform
  - Semantic   : Problem-oriented, Unambiguous
  - INVEST     : Independent, Valuable, Testable, Small

LAYER 2 — Extrinsic Accuracy (G-Eval Parameters vs PRD)
  - Completeness / Coverage
  - Correctness / Faithfulness (no hallucination)
  - Helpfulness / Rationale Clarity
  - Role & Intent Correctness
  - Acceptance Criteria Alignment
  - Set-Level Precision / Recall / F1

FINAL SCORE = Layer1 (40%) + Layer2 (60%)
PASS threshold = 70/100
============================================================
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ScorerResult:
    passed: bool
    score: float          # 0.0 – 1.0
    reason: str


# ─────────────────────────────────────────────────────────────────────────────
# Helper utilities
# ─────────────────────────────────────────────────────────────────────────────

STOP_WORDS = {
    "should", "able", "their", "with", "from", "that", "this",
    "will", "have", "been", "they", "them", "into", "your",
    "about", "which", "when", "where", "also", "each",
}


def _sentences(text: str) -> list[str]:
    """Split on sentence-ending punctuation."""
    return [s.strip() for s in re.split(r"[.!?\n]+", text) if s.strip()]


def _words(text: str, min_len: int = 4) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > min_len]


def _unique(seq: list[str]) -> list[str]:
    seen: set[str] = set()
    return [x for x in seq if not (x in seen or seen.add(x))]  # type: ignore[func-returns-value]


# ─────────────────────────────────────────────────────────────────────────────
# Main scorer
# ─────────────────────────────────────────────────────────────────────────────

def score(output: str, prd: str = "") -> ScorerResult:
    output_lower = output.lower()
    prd_lower    = prd.lower()

    # =========================================================================
    # LAYER 1: INTRINSIC QUALITY (40% of total)
    # =========================================================================

    # ── 1A. SYNTACTIC CHECKS (15%) ───────────────────────────────────────────
    syntactic_score   = 0
    syntactic_reasons: list[str] = []

    has_role  = bool(re.search(r"as an?\s+\w+", output, re.IGNORECASE))
    has_means = bool(re.search(r"i want\s+to", output, re.IGNORECASE))
    has_end   = bool(re.search(r"so that", output, re.IGNORECASE))

    if has_role and has_means and has_end:
        syntactic_score += 50
        syntactic_reasons.append("✅ Well-formed: role + means + end present")
    else:
        if not has_role:  syntactic_reasons.append("❌ Missing role ('As a...')")
        if not has_means: syntactic_reasons.append("❌ Missing means ('I want to...')")
        if not has_end:   syntactic_reasons.append("❌ Missing end ('so that...')")

    non_atomic = bool(re.search(r"i want to .+ and .+ (so that|in order to)", output, re.IGNORECASE))
    if not non_atomic:
        syntactic_score += 30
        syntactic_reasons.append("✅ Atomic: stories appear single-requirement")
    else:
        syntactic_reasons.append("⚠️  Non-atomic: compound 'I want' detected")

    parts = [s.strip() for s in re.split(r"[.!?]", output) if s.strip()]
    word_counts = [len(p.split()) for p in parts]
    avg_len = sum(word_counts) / len(word_counts) if word_counts else 0

    if avg_len < 35:
        syntactic_score += 20
        syntactic_reasons.append(f"✅ Minimal: concise sentences (avg {round(avg_len)} words)")
    else:
        syntactic_reasons.append(f"⚠️  Not minimal: overly verbose sentences (avg {round(avg_len)} words)")

    syntactic_weighted = (syntactic_score / 100) * 0.15

    # ── 1B. PRAGMATIC CHECKS (10%) ───────────────────────────────────────────
    pragmatic_score   = 0
    pragmatic_reasons: list[str] = []

    story_sentences = re.findall(
        r"as a[^.]+i want[^.]+so that[^.]+\.", output, re.IGNORECASE
    )
    if story_sentences:
        pragmatic_score += 40
        pragmatic_reasons.append(f"✅ Full sentence: {len(story_sentences)} complete story sentence(s)")
    else:
        pragmatic_reasons.append("⚠️  Full sentence check: role/means/end not in one clean sentence")

    has_ac      = bool(re.search(r"acceptance criteria", output, re.IGNORECASE))
    has_bullets = len(re.findall(r"[-*•]\s+.{15,}", output))

    if has_ac and has_bullets >= 2:
        pragmatic_score += 35
        pragmatic_reasons.append(f"✅ Estimable: AC present with {has_bullets} detail points")
    else:
        pragmatic_reasons.append("⚠️  Estimable: insufficient detail for sprint sizing")

    story_count  = len(re.findall(r"as an?\s+\w+", output, re.IGNORECASE))
    so_that_count = len(re.findall(r"so that", output, re.IGNORECASE))
    uniform_ratio = so_that_count / story_count if story_count > 0 else 0

    if uniform_ratio >= 0.8:
        pragmatic_score += 25
        pragmatic_reasons.append(
            f"✅ Uniform: {so_that_count}/{story_count} stories follow consistent template"
        )
    else:
        pragmatic_reasons.append(
            f"⚠️  Uniform: only {so_that_count}/{story_count} stories have 'so that' clause"
        )

    pragmatic_weighted = (pragmatic_score / 100) * 0.10

    # ── 1C. SEMANTIC CHECKS (10%) ────────────────────────────────────────────
    semantic_score   = 0
    semantic_reasons: list[str] = []

    solution_words = [
        "button", "click", "dropdown", "modal", "api call",
        "database", "sql", "http", "pixel", "css", "html",
        "endpoint", "server", "microservice",
    ]
    found_solution = [w for w in solution_words if w in output_lower]

    if not found_solution:
        semantic_score += 50
        semantic_reasons.append("✅ Problem-oriented: no solution/UI implementation language")
    else:
        semantic_reasons.append(f"⚠️  Not problem-oriented: solution language found — {', '.join(found_solution)}")

    vague_terms = [
        "etc", "and so on", "or something", "maybe", "possibly",
        "might", "kind of", "sort of", "appropriate", "suitable",
        "various", "many", "few", "several",
    ]
    found_vague = [w for w in vague_terms if w in output_lower]

    if not found_vague:
        semantic_score += 50
        semantic_reasons.append("✅ Unambiguous: no vague/ambiguous language detected")
    else:
        semantic_score += max(0, 50 - len(found_vague) * 15)
        semantic_reasons.append(f"⚠️  Ambiguous terms found: {', '.join(found_vague)}")

    semantic_weighted = (semantic_score / 100) * 0.10

    # ── 1D. INVEST CHECKLIST (5%) ────────────────────────────────────────────
    invest_score   = 0
    invest_reasons: list[str] = []

    so_that_clauses = re.findall(r"so that[^.]+\.", output, re.IGNORECASE)
    value_words = [
        "can", "able", "earn", "save", "improve", "reduce", "increase",
        "access", "manage", "track", "view", "receive", "get",
    ]
    has_value = any(
        any(w in clause.lower() for w in value_words)
        for clause in so_that_clauses
    )

    if has_value:
        invest_score += 40
        invest_reasons.append("✅ INVEST-Valuable: business value present in 'so that' clause")
    else:
        invest_reasons.append("⚠️  INVEST-Valuable: 'so that' clause lacks clear business value")

    measurable_terms = [
        "must", "shall", "should", "displays", "shows",
        "allows", "prevents", "validates", "returns", "sends",
    ]
    found_measurable = [t for t in measurable_terms if t in output_lower]

    if len(found_measurable) >= 3:
        invest_score += 30
        invest_reasons.append(
            f"✅ INVEST-Testable: measurable language — {', '.join(found_measurable[:4])}"
        )
    else:
        invest_reasons.append("⚠️  INVEST-Testable: insufficient measurable/verifiable language")

    word_count = len(output.split())
    story_count_size = max(story_count, 1)
    words_per_story  = word_count / story_count_size

    if words_per_story < 200:
        invest_score += 30
        invest_reasons.append(
            f"✅ INVEST-Small: avg {round(words_per_story)} words/story — appropriately scoped"
        )
    else:
        invest_reasons.append(
            f"⚠️  INVEST-Small: avg {round(words_per_story)} words/story — may be too large"
        )

    invest_weighted = (invest_score / 100) * 0.05

    # =========================================================================
    # LAYER 2: EXTRINSIC ACCURACY — G-EVAL PARAMETERS (60%)
    # =========================================================================

    # ── 2A. COMPLETENESS / COVERAGE (15%) ────────────────────────────────────
    completeness_score   = 0
    completeness_reasons: list[str] = []

    prd_keywords        = _unique([
        w for w in _words(prd_lower, min_len=4) if w not in STOP_WORDS
    ])
    matched_keywords    = [kw for kw in prd_keywords if kw in output_lower]
    coverage_ratio      = len(matched_keywords) / len(prd_keywords) if prd_keywords else 0
    completeness_score  = round(coverage_ratio * 100)

    if completeness_score >= 80:
        completeness_reasons.append(
            f"✅ High coverage: {len(matched_keywords)}/{len(prd_keywords)} PRD keywords"
        )
    elif completeness_score >= 50:
        completeness_reasons.append(
            f"⚠️  Partial coverage: {len(matched_keywords)}/{len(prd_keywords)} PRD keywords"
        )
    else:
        completeness_reasons.append(
            f"❌ Low coverage: only {len(matched_keywords)}/{len(prd_keywords)} PRD keywords"
        )

    prd_sentences     = [s for s in _sentences(prd) if len(s) > 10]
    covered_sentences = []
    for sentence in prd_sentences:
        words = _words(sentence.lower(), min_len=4)
        hits  = [w for w in words if w in output_lower]
        if words and hits and len(hits) / len(words) >= 0.5:
            covered_sentences.append(sentence)

    recall = len(covered_sentences) / len(prd_sentences) if prd_sentences else 0
    completeness_score = round((completeness_score + recall * 100) / 2)
    completeness_reasons.append(
        f"📊 Set-level Recall: {len(covered_sentences)}/{len(prd_sentences)} "
        f"PRD sentences covered ({round(recall * 100)}%)"
    )

    completeness_weighted = (min(completeness_score, 100) / 100) * 0.15

    # ── 2B. CORRECTNESS / FAITHFULNESS (15%) ─────────────────────────────────
    correctness_score   = 100
    correctness_reasons: list[str] = []

    hallucination_markers = [
        "blockchain", "ai-powered", "machine learning", "real-time analytics",
        "augmented reality", "voice assistant", "biometric", "facial recognition",
        "cryptocurrency", "nft", "chatbot", "iot",
    ]
    hallucinated = [h for h in hallucination_markers if h in output_lower and h not in prd_lower]

    if not hallucinated:
        correctness_reasons.append("✅ Faithful: no out-of-scope features hallucinated")
    else:
        correctness_score -= len(hallucinated) * 20
        correctness_reasons.append(f"❌ Hallucination detected: {', '.join(hallucinated)} not in PRD")

    output_sentences = [s for s in _sentences(output) if len(s) > 10]
    mapped_to_source = []
    for sentence in output_sentences:
        words = _words(sentence.lower(), min_len=4)
        hits  = [w for w in words if w in prd_lower]
        if words and hits and len(hits) / len(words) >= 0.3:
            mapped_to_source.append(sentence)

    precision = len(mapped_to_source) / len(output_sentences) if output_sentences else 0
    correctness_score = round((correctness_score + precision * 100) / 2)
    correctness_reasons.append(
        f"📊 Set-level Precision: {len(mapped_to_source)}/{len(output_sentences)} "
        f"output sentences traceable to PRD ({round(precision * 100)}%)"
    )

    correctness_weighted = (min(max(correctness_score, 0), 100) / 100) * 0.15

    # ── 2C. HELPFULNESS / RATIONALE CLARITY (10%) ────────────────────────────
    helpfulness_score   = 0
    helpfulness_reasons: list[str] = []

    business_value_words = [
        "earn", "save", "track", "manage", "access", "view", "receive",
        "improve", "increase", "reduce", "achieve", "benefit", "reward",
        "loyalty", "purchase", "redeem", "enroll", "spend",
    ]
    so_that_all    = re.findall(r"so that[^.]+\.", output, re.IGNORECASE)
    value_clauses  = [
        c for c in so_that_all
        if any(w in c.lower() for w in business_value_words)
    ]

    if so_that_all:
        help_ratio        = len(value_clauses) / len(so_that_all)
        helpfulness_score = round(help_ratio * 100)
        if help_ratio >= 0.8:
            helpfulness_reasons.append(
                f"✅ Helpful: {len(value_clauses)}/{len(so_that_all)} rationale clauses convey business value"
            )
        else:
            helpfulness_reasons.append(
                f"⚠️  Helpfulness: only {len(value_clauses)}/{len(so_that_all)} rationale clauses have clear value"
            )
    else:
        helpfulness_reasons.append("❌ No 'so that' rationale clauses found")

    helpfulness_weighted = (helpfulness_score / 100) * 0.10

    # ── 2D. ROLE & INTENT CORRECTNESS (10%) ──────────────────────────────────
    role_intent_score   = 0
    role_intent_reasons: list[str] = []

    raw_roles  = re.findall(r"as an?\s+([\w][\w\s]*?)(?:,|i want)", output, re.IGNORECASE)
    role_names = [r.strip().lower() for r in raw_roles]

    expected_roles = ["customer", "user", "member", "shopper", "buyer", "admin", "manager"]
    valid_roles    = [r for r in role_names if any(e in r for e in expected_roles)]

    if valid_roles:
        role_intent_score += 50
        role_intent_reasons.append(
            f"✅ Role correct: found roles — {', '.join(set(valid_roles))}"
        )
    elif role_names:
        role_intent_score += 20
        role_intent_reasons.append(f"⚠️  Role present but unexpected: {', '.join(role_names)}")
    else:
        role_intent_reasons.append("❌ No clear role/persona extracted")

    intent_verbs   = ["enroll", "earn", "redeem", "purchase", "view", "track", "manage", "access"]
    prd_verbs      = _unique(re.findall(r"\b(" + "|".join(intent_verbs) + r")\b", prd_lower))
    out_verbs      = _unique(re.findall(r"\b(" + "|".join(intent_verbs) + r")\b", output_lower))
    intent_matched = [v for v in prd_verbs if v in out_verbs]

    if prd_verbs:
        intent_ratio       = len(intent_matched) / len(prd_verbs)
        role_intent_score += round(intent_ratio * 50)
        role_intent_reasons.append(
            f"📊 Intent verbs matched: {len(intent_matched)}/{len(prd_verbs)} "
            f"— {', '.join(intent_matched) or 'none'}"
        )

    role_intent_weighted = (min(role_intent_score, 100) / 100) * 0.10

    # ── 2E. ACCEPTANCE CRITERIA ALIGNMENT (10%) ──────────────────────────────
    ac_align_score   = 0
    ac_align_reasons: list[str] = []

    if has_ac:
        ac_align_score += 30
        ac_align_reasons.append("✅ AC section present")
    else:
        ac_align_reasons.append("❌ No Acceptance Criteria section")

    has_given = bool(re.search(r"\bgiven\b", output, re.IGNORECASE))
    has_when  = bool(re.search(r"\bwhen\b",  output, re.IGNORECASE))
    has_then  = bool(re.search(r"\bthen\b",  output, re.IGNORECASE))

    if has_given and has_when and has_then:
        ac_align_score += 40
        ac_align_reasons.append("✅ BDD scenarios: Given/When/Then present")
    else:
        missing = [label for cond, label in [(not has_given, "Given"), (not has_when, "When"), (not has_then, "Then")] if cond]
        ac_align_reasons.append(f"⚠️  BDD incomplete: missing {', '.join(missing)}")

    ac_match = re.search(
        r"acceptance criteria([\s\S]*?)(?=###|user story|\n{3,}|$)", output, re.IGNORECASE
    )
    ac_section    = ac_match.group(0) if ac_match else ""
    prd_in_ac     = [kw for kw in prd_keywords if kw in ac_section.lower()]
    ac_align_ratio = len(prd_in_ac) / len(prd_keywords) if prd_keywords else 0
    ac_align_score += round(ac_align_ratio * 30)
    ac_align_reasons.append(
        f"📊 AC-to-PRD alignment: {len(prd_in_ac)}/{len(prd_keywords)} PRD terms in AC "
        f"({round(ac_align_ratio * 100)}%)"
    )

    ac_align_weighted = (min(ac_align_score, 100) / 100) * 0.10

    # ── SET-LEVEL F1 ──────────────────────────────────────────────────────────
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

    # =========================================================================
    # FINAL AGGREGATION
    # =========================================================================
    layer1_weighted_sum = syntactic_weighted + pragmatic_weighted + semantic_weighted + invest_weighted
    layer2_weighted_sum = (
        completeness_weighted + correctness_weighted + helpfulness_weighted +
        role_intent_weighted  + ac_align_weighted
    )

    layer1_score = round(layer1_weighted_sum * 100 / 0.40)
    layer2_score = round(layer2_weighted_sum * 100 / 0.60)
    final_score  = round((layer1_weighted_sum + layer2_weighted_sum) * 100)

    if   final_score >= 85: grade = "🏆 Excellent"
    elif final_score >= 70: grade = "✅ Good"
    elif final_score >= 50: grade = "⚠️  Needs Improvement"
    else:                   grade = "❌ Poor"

    def _join(reasons: list[str]) -> str:
        return "\n  ".join(reasons)

    summary = f"""
╔══════════════════════════════════════════════════════╗
║       PRD-TO-USER-STORY QUALITY SCORECARD           ║
╠══════════════════════════════════════════════════════╣
║  LAYER 1 — INTRINSIC QUALITY           [40% weight] ║
║  ┌─────────────────────────────────────────────┐    ║
║  │ Syntactic  (15%): {round(syntactic_score):<3}%  → {round(syntactic_weighted * 100):<3} pts          │    ║
║  │ Pragmatic  (10%): {round(pragmatic_score):<3}%  → {round(pragmatic_weighted * 100):<3} pts          │    ║
║  │ Semantic   (10%): {round(semantic_score):<3}%  → {round(semantic_weighted * 100):<3} pts          │    ║
║  │ INVEST      (5%): {round(invest_score):<3}%  → {round(invest_weighted * 100):<3} pts          │    ║
║  │ Layer 1 Sub-total: {layer1_score:<3}/100                    │    ║
║  └─────────────────────────────────────────────┘    ║
║  LAYER 2 — EXTRINSIC ACCURACY          [60% weight] ║
║  ┌─────────────────────────────────────────────┐    ║
║  │ Completeness  (15%): {min(completeness_score,100):<3}% → {round(completeness_weighted * 100):<3} pts      │    ║
║  │ Correctness   (15%): {min(max(correctness_score,0),100):<3}% → {round(correctness_weighted * 100):<3} pts      │    ║
║  │ Helpfulness   (10%): {helpfulness_score:<3}% → {round(helpfulness_weighted * 100):<3} pts      │    ║
║  │ Role & Intent (10%): {min(role_intent_score,100):<3}% → {round(role_intent_weighted * 100):<3} pts      │    ║
║  │ AC Alignment  (10%): {min(ac_align_score,100):<3}% → {round(ac_align_weighted * 100):<3} pts      │    ║
║  │ Layer 2 Sub-total: {layer2_score:<3}/100                    │    ║
║  └─────────────────────────────────────────────┘    ║
║  SET-LEVEL TRACEABILITY METRICS                     ║
║  ┌─────────────────────────────────────────────┐    ║
║  │ Precision : {round(precision * 100):<3}%                             │    ║
║  │ Recall    : {round(recall * 100):<3}%                             │    ║
║  │ F1 Score  : {round(f1 * 100):<3}%                             │    ║
║  └─────────────────────────────────────────────┘    ║
╠══════════════════════════════════════════════════════╣
║  FINAL SCORE : {final_score:<3}/100        GRADE: {grade:<20}║
╚══════════════════════════════════════════════════════╝

LAYER 1 DETAILS:
▸ Syntactic (Well-formed / Atomic / Minimal):
  {_join(syntactic_reasons)}

▸ Pragmatic (Full sentence / Estimable / Uniform):
  {_join(pragmatic_reasons)}

▸ Semantic (Problem-oriented / Unambiguous):
  {_join(semantic_reasons)}

▸ INVEST (Valuable / Testable / Small):
  {_join(invest_reasons)}

LAYER 2 DETAILS:
▸ Completeness / Coverage:
  {_join(completeness_reasons)}

▸ Correctness / Faithfulness:
  {_join(correctness_reasons)}

▸ Helpfulness / Rationale Clarity:
  {_join(helpfulness_reasons)}

▸ Role & Intent Correctness:
  {_join(role_intent_reasons)}

▸ Acceptance Criteria Alignment:
  {_join(ac_align_reasons)}
"""

    return ScorerResult(
        passed=final_score >= 70,
        score=final_score / 100,
        reason=summary,
    )


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    # Quick smoke-test when run directly
    sample_prd = """
    The loyalty program allows customers to enroll, earn points on purchases,
    view their balance, track redemption history, and redeem points for rewards.
    Members should be able to manage their account and access exclusive offers.
    """

    sample_output = """
    ### User Story 1
    As a customer, I want to enroll in the loyalty program so that I can start
    earning points on my purchases.

    ### User Story 2
    As a member, I want to view my points balance so that I can track how
    many points I have available to redeem.

    ### User Story 3
    As a customer, I want to redeem my points for rewards so that I can
    benefit from my loyalty to the brand.

    ### Acceptance Criteria
    - Given a registered user, when they complete a purchase, then points must
      be added to their account.
    - Given a logged-in member, when they visit the dashboard, then the system
      displays their current balance.
    - The system should validate point eligibility before allowing redemption.
    - The portal allows members to manage their profile and track history.
    """

    prd_arg    = sys.argv[1] if len(sys.argv) > 1 else sample_prd
    output_arg = sys.argv[2] if len(sys.argv) > 2 else sample_output

    result = score(output_arg, prd_arg)
    print(result.reason)
    print(f"\npass={result.passed}  score={result.score:.2f}")

def get_assert(output: str, context: dict) -> dict:
    prd = context.get("vars", {}).get("prd", "")
    result = score(output, prd)
    return {
        "pass": result.passed,
        "score": result.score,
        "reason": result.reason,
    }