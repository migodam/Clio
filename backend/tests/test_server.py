import sys
import types
from unittest.mock import MagicMock


def test_server_main_disables_default_uvicorn_logging(monkeypatch):
    import server

    fake_app = object()
    fake_settings = types.SimpleNamespace(BACKEND_PORT=8765)

    monkeypatch.setitem(sys.modules, "main", types.SimpleNamespace(app=fake_app))
    monkeypatch.setitem(sys.modules, "config", types.SimpleNamespace(settings=fake_settings))

    mock_run = MagicMock()
    monkeypatch.setattr(server.uvicorn, "run", mock_run)

    server.main()

    mock_run.assert_called_once()
    kwargs = mock_run.call_args.kwargs
    assert kwargs["log_config"] is None
    assert kwargs["access_log"] is False
    assert kwargs["port"] == 8765
