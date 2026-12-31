from subprocess import CalledProcessError

from ..core.config import settings
from ..ingestion.git_loader import git
from .ast_parser import parse


def changed_symbols(root, revision, path):
    def definitions(rev):
        spec = f"{rev}:{path}"
        try:
            if int(git(root, "cat-file", "-s", spec)) > settings.max_file:
                return None
            body = git(root, "cat-file", "blob", spec).decode()
        except CalledProcessError:
            return {}
        except UnicodeError:
            return None
        parsed = parse(path, body)
        if parsed["error"]:
            return None
        lines = body.splitlines()
        return {
            n["id"]: lines[n["start"] - 1 : n["end"]]
            for n in parsed["nodes"]
            if n["kind"] != "module"
        }

    before, after = definitions(revision + "^"), definitions(revision)
    if before is None or after is None:
        return None
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
