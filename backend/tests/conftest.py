import os
import tempfile

_storage = tempfile.TemporaryDirectory()
os.environ["CD_DATA"] = _storage.name
os.environ["CD_APPROVED"] = '["examples/buggy-demo-repository"]'
