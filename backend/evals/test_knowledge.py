from app.services.knowledge import answer_policy_question, retrieve_policy

def test_refund_policy_retrieval_has_citation():
    results = retrieve_policy("refund defective item after 45 days")
    assert results
    assert any("refund_policy.md" in item["citation"] for item in results)

def test_enterprise_policy_retrieval():
    results = retrieve_policy("Enterprise account return window")
    assert results
    assert any("account_tiers.md" in item["citation"] for item in results)

def test_unknown_question_abstains():
    result = answer_policy_question("What is the CEO's favourite colour?")
    assert result["abstained"] is True
    assert result["citations"] == []

def test_addendum_is_retrievable():
    results = retrieve_policy("restocking fee 14 day addendum")
    assert results
    assert any("refund_addendum_2026.md" in item["citation"] for item in results)
