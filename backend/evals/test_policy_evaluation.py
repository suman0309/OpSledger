
from app.services.knowledge import retrieve_policy, answer_policy_question


def test_dated_addendum_and_original_policy_are_both_retrievable():
    results = retrieve_policy(
        "standard return window 30 calendar days restocking fee"
    )

    citations = [item["citation"] for item in results]

    assert any("refund_policy.md" in citation for citation in citations)
    assert any("refund_addendum_2026.md" in citation for citation in citations)


def test_enterprise_exception_and_delivery_requirement_are_retrievable():
    results = retrieve_policy(
        "Enterprise account exception delivery requirement non-defective"
    )

    combined_text = " ".join(item["text"].lower() for item in results)

    assert any("account_tiers.md" in item["citation"] for item in results)
    assert "delivery" in combined_text
    assert "enterprise" in combined_text


def test_refund_calculation_policy_cites_addendum():
    result = answer_policy_question(
        "How is the full refundable order amount calculated in integer paise?"
    )

    assert result["abstained"] is False
    assert any(
        "refund_addendum_2026.md" in citation
        for citation in result["citations"]
    )





def test_superseded_restocking_fee_guidance_is_not_returned_as_current():
    results = retrieve_policy(
        "What is the restocking fee after 14 days?"
    )

    citations = [item["citation"] for item in results]

    assert any(
        "refund_addendum_2026.md" in citation
        for citation in citations
    )

    assert not any(
        "return_policy.md" in citation
        and "Conflicting legacy guidance" in citation
        for citation in citations
    )
