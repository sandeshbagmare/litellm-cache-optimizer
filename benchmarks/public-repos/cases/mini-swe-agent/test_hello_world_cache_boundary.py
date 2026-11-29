import copy
from unittest.mock import patch

import litellm
import pytest
from minisweagent.models.utils.cache_control import set_cache_control
from minisweagent.run.hello_world import main


def test_tool_cache_marker_preserves_append_only_history_representation():
    messages = [{"role": "tool", "tool_call_id": "call_probe", "content": "unchanged observation"}]
    original = copy.deepcopy(messages)
    assert set_cache_control(messages) == [{**original[0], "cache_control": {"type": "ephemeral"}}]
    assert messages == original
    grown = [*messages, {"role": "assistant", "content": "continue"},
             {"role": "tool", "tool_call_id": "call_next", "content": "next observation"}]
    assert set_cache_control(grown)[:-1] == grown[:-1]


@pytest.mark.parametrize(
    ("model_name", "expected_markers"),
    [("anthropic/claude-sonnet-4-5-20250929", 1), ("openai/gpt-4.1", 0)],
)
def test_hello_world_uses_existing_cache_policy_without_changing_content(model_name, expected_markers):
    requests = []

    def completion(**kwargs):
        requests.append(copy.deepcopy(kwargs))
        return litellm.ModelResponse(
            choices=[
                {
                    "message": {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_submit",
                                "type": "function",
                                "function": {
                                    "name": "bash",
                                    "arguments": '{"command":"echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"}',
                                },
                            }
                        ],
                    },
                    "finish_reason": "tool_calls",
                }
            ]
        )

    with (
        patch("litellm.completion", side_effect=completion),
        patch("litellm.cost_calculator.completion_cost", return_value=0.001),
    ):
        agent = main(task="Verify the cache boundary without modifying files.", model_name=model_name)

    assert agent.n_calls == 1
    assert len(requests) == 1
    sent = requests[0]["messages"]
    markers = sum(
        bool(message.get("cache_control"))
        + sum(bool(block.get("cache_control")) for block in message["content"] if isinstance(block, dict))
        if isinstance(message["content"], list)
        else bool(message.get("cache_control"))
        for message in sent
    )
    assert markers == expected_markers
    assert requests[0]["model"] == model_name
    assert len(requests[0]["tools"]) == 1
    assert requests[0]["tools"][0]["function"]["name"] == "bash"
    for actual, original in zip(sent, agent.messages[:2], strict=True):
        content = actual["content"]
        if isinstance(content, list):
            content = "".join(block["text"] for block in content)
        assert actual["role"] == original["role"]
        assert content == original["content"]

