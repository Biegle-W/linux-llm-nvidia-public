"""Moved to router/shared/shared_transport.py (shared with the AMD server); kept for old imports."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'router/shared'))
from shared_transport import *  # noqa: E402,F401,F403
from shared_transport import clean_text, clean_value, clean_error_body, error_payload, sse_error, relay_sse  # noqa: E402,F401
