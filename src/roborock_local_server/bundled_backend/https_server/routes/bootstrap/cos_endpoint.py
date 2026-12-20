from __future__ import annotations

import re
from typing import Any

from shared.context import ServerContext
from shared.http_helpers import wrap_response

# Devices after the FDS/COS migration ask for the object-store endpoint during
# onboarding. The app's official areaServerMap uses the regional app host as
# cosHost (NewEndpoint robots), so point the device at the local stack's region
# host instead of a vendor bucket.
_PATH = re.compile(r"^/device/(?:[^/]+/)?cos_endpoint\.bin$")


def match(path: str, method: str = "GET") -> bool:
    return method.upper() in ("GET", "POST") and _PATH.fullmatch(path) is not None


def build(
    _ctx: ServerContext,
    _query_params: dict[str, list[str]],
    _body_params: dict[str, list[str]],
    _clean_path: str,
) -> dict[str, Any]:
    return wrap_response({
        "cosHost": "us-app.roborock.com",
        "cosPath": "",
        "newEndpoint": 1,
    })
