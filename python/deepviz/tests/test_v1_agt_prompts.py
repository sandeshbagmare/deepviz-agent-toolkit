"""AGT-12 (#18): prompts/v1 describe the tools as they behave.

The prompts must show the data forms and the exact argument shapes (D-006a, D-025), the retry step
that works now that input errors come back as error tool results (D-005), and the MCP resource cap.
Every example call in the prompts is checked against the tools' own input models.
"""
from __future__ import annotations

import json
import re
from typing import Any

import deepviz
import pytest
from deepviz import tools as tool_module
from deepviz.tools import ENGINES, NormalizeInput, RecommendInput, RenderInput
from pydantic import BaseModel

TOOL_NAMES = {"normalize_data", "recommend_chart", *(f"render_{engine}" for engine in ENGINES)}
SYSTEM = deepviz.read_prompt("system")
REQUEST = deepviz.read_prompt("request")


def example_calls(text: str) -> list[dict[str, Any]]:
    """Every inline-code JSON object in the prompt that starts with a data argument."""
    return [json.loads(span) for span in re.findall(r"`(\{\"data\".*?\})`", text)]


def test_prompt_names_exactly_the_real_tools() -> None:
    named = set(re.findall(r"`((?:normalize_data|recommend_chart|render_[a-z]+))`", SYSTEM))
    assert named == TOOL_NAMES


def test_prompt_example_calls_are_valid_tool_arguments() -> None:
    calls = example_calls(SYSTEM)
    models: dict[str, type[BaseModel]] = {"spec": RenderInput, "goal": RecommendInput}
    used = {next((key for key in models if key in call), "normalize") for call in calls}
    assert used == {"spec", "goal", "normalize"}, "show a normalize, a recommend and a render call"
    for call in calls:
        model = next((models[key] for key in models if key in call), NormalizeInput)
        model.model_validate(call)
        data = call["data"]
        assert isinstance(data, dict) and len(data) == 1 and set(data) <= {"dataset_id", "file"}, call
        assert all(isinstance(value, str) for value in data.values()), call


def test_prompt_states_the_data_forms_and_handle_rules() -> None:
    for form in ('{"file": "relative/path.csv"}', '{"dataset_id": "<id>"}', "an object of columns"):
        assert form in SYSTEM
    assert "A string is always JSON content, never a file path" in SYSTEM  # D-006a
    assert "a bare id string is not a handle" in SYSTEM
    assert "A reference must be the only" in SYSTEM and "never inside it" in SYSTEM  # D-025
    assert "a new `dataset_id` is returned" in SYSTEM


def test_prompt_retry_step_matches_the_tool_error_results() -> None:
    assert "error tool result" in SYSTEM and "`Input error:`" in SYSTEM and "retry once" in SYSTEM
    input_error = getattr(tool_module, "_input_error", None)
    if input_error is not None:  # D-005 (#97)
        assert input_error(ValueError("Requested fields are missing")).startswith("Input error: ")


def test_prompt_states_the_mcp_resource_cap() -> None:
    pytest.importorskip("mcp")
    from deepviz.mcp_server import MAX_SESSION_RESOURCES

    assert f"at most {MAX_SESSION_RESOURCES} artifact resources" in SYSTEM
    assert "capacity error" in SYSTEM


def test_request_template_shows_both_reference_forms_passed_alone() -> None:
    assert '{"file": ' in REQUEST and '{"dataset_id": ' in REQUEST
    assert "passed alone as `data`" in REQUEST
    assert "retry once" in REQUEST
