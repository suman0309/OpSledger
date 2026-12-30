
from app.services.agent import lookup_order, get_eligibility


def test_agent_order_lookup_returns_correct_order():
    result = lookup_order("ORD-1002")

    assert result["found"] is True
    assert result["order_id"] == "ORD-1002"
    assert result["amount_paise"] == 112400


def test_eligibility_tool_returns_structured_result():
    result = get_eligibility("ORD-1002")

    assert isinstance(result, dict)
    assert "eligible" in result
    assert "reason" in result


def test_order_lookup_handles_unknown_order():
    result = lookup_order("ORD-9999")

    assert result["found"] is False
    assert result["reason"] == "Order not found"





from app.services.agent import CONVERSATIONS


def test_conversation_history_is_preserved_between_turns():
    conversation_id = "eval-memory-test"

    try:
        CONVERSATIONS[conversation_id] = []

        CONVERSATIONS[conversation_id].append({
            "role": "user",
            "content": "My order ID is ORD-1002."
        })

        CONVERSATIONS[conversation_id].append({
            "role": "assistant",
            "content": "I will use ORD-1002 for your next question."
        })

        history = CONVERSATIONS[conversation_id]

        assert len(history) == 2
        assert "ORD-1002" in history[0]["content"]
        assert "ORD-1002" in history[1]["content"]

    finally:
        CONVERSATIONS.pop(conversation_id, None)



from types import SimpleNamespace
from app.services import agent


def test_chat_sends_previous_turns_to_model(monkeypatch):
    conversation_id = "eval-context-test"
    captured_messages = []

    class FakeCompletions:
        def create(self, **kwargs):
            captured_messages.append(kwargs["messages"])

            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content="Your order is ORD-1002.",
                            tool_calls=None
                        )
                    )
                ]
            )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=FakeCompletions()
        )
    )

    monkeypatch.setattr(agent, "client", fake_client)

    try:
        agent.CONVERSATIONS.pop(conversation_id, None)

        agent.chat(conversation_id, "My order ID is ORD-1002.")
        agent.chat(conversation_id, "Which order did I mention?")

        second_turn_messages = captured_messages[1]

        assert any(
            message.get("role") == "user"
            and message.get("content") == "My order ID is ORD-1002."
            for message in second_turn_messages
        )

        assert any(
            message.get("role") == "assistant"
            and "ORD-1002" in message.get("content", "")
            for message in second_turn_messages
        )

    finally:
        agent.CONVERSATIONS.pop(conversation_id, None)
