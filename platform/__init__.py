import os
import sys
import importlib.util

# Forward standard library platform attributes so libraries like SQLAlchemy, uvicorn, etc. don't break
_stdlib_path = os.path.join(os.path.dirname(os.__file__), "platform.py")
if os.path.exists(_stdlib_path):
    _spec = importlib.util.spec_from_file_location("_stdlib_platform", _stdlib_path)
    _std_platform = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_std_platform)
    for _attr in dir(_std_platform):
        if not _attr.startswith("__"):
            globals()[_attr] = getattr(_std_platform, _attr)
