import pytest

from mcp_agent.protocol import (
    INVALID_REQUEST,
    PARSE_ERROR,
    JsonRpcError,
    decode_message,
    encode_message,
    make_error,
    make_notification,
    make_request,
    make_response,
)


def test_round_trip_request_and_notification():
    request = make_request(7, "tools/list", {})
    assert decode_message(encode_message(request)) == request
    notification = make_notification("notifications/initialized")
    assert "id" not in notification
    assert decode_message(encode_message(notification))["method"] == "notifications/initialized"


def test_response_and_error_shapes():
    assert make_response(1, {"ok": True}) == {"jsonrpc": "2.0", "id": 1, "result": {"ok": True}}
    error = make_error(1, -32601, "missing", {"method": "x"})
    assert error["error"]["code"] == -32601 and error["error"]["data"] == {"method": "x"}


def test_decode_rejects_invalid_messages():
    with pytest.raises(JsonRpcError) as info:
        decode_message("{not json")
    assert info.value.code == PARSE_ERROR
    for payload in ['[]', '{"jsonrpc": "1.0", "id": 1, "method": "x"}', '{"jsonrpc": "2.0", "id": 1}']:
        with pytest.raises(JsonRpcError) as info:
            decode_message(payload)
        assert info.value.code == INVALID_REQUEST
