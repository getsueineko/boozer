import os
import types

import pytest


@pytest.fixture(autouse=True)
def _os_uname(monkeypatch):
    # app.py's header uses os.uname(), which doesn't exist on Windows.
    if not hasattr(os, "uname"):
        monkeypatch.setattr(
            os, "uname", lambda: types.SimpleNamespace(nodename="test"), raising=False
        )
