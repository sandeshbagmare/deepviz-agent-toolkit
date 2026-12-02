"""AGT additions to the release security acceptance coverage."""
from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest

from deepviz.tools import ToolSession


@pytest.mark.parametrize("encoded", [False, True], ids=["url-string", "json-url-string"])
def test_tool_input_url_is_rejected_without_opening_a_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, encoded: bool,
) -> None:
    def forbid_network(*args: object, **kwargs: object) -> None:
        raise AssertionError("Tool input attempted a network connection")

    for name in ("create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, name, forbid_network)
    monkeypatch.setattr(socket.socket, "connect", forbid_network)
    monkeypatch.setattr(socket.socket, "connect_ex", forbid_network)

    url = "https://example.invalid/deepviz-local-fixture.json"
    data = json.dumps(url) if encoded else url
    output_dir = tmp_path / "outputs"
    with pytest.raises(ValueError):
        ToolSession(output_dir).normalize_data(data)
    assert not output_dir.exists()
