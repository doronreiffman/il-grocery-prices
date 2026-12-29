"""The one place this package starts a command from, and the few it may start (docs/rebuild-past-days.md, "What it must
never do", 1). None of them writes to AWS: scripts/sync.sh, the one that asks AWS for anything, only copies from it
(tests/test_scripts.py)."""
import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from rebuild.guard import Refused


def _listed(root: Path) -> tuple[tuple[str, ...], ...]:
    """The commands, each by its first words."""
    return (("sh", "scripts/sync.sh", "--raw"), ("sh", "scripts/sync.sh", "--items"),
            ("git", "status"), ("git", "rev-parse"),
            (sys.executable, "-m", "shopper.extract"),
            (str(root / ".venv-dbt" / "bin" / "dbt"), "run"))


def run(root: Path, args: Sequence[str], cwd: Path | None = None, env: Mapping[str, str] = {}) -> str:
    """Run a listed command to its end, from `root` unless `cwd` is given, with `env` beside this process's own settings.
    A git command's output is returned; any other's is passed on, and "" returned. Refused for a command off the list,
    which is not started, for one that cannot be started (its program is not there, say) and for one that exits other
    than 0. PYTHONPATH is this process's own and goes no further: the AWS tool and dbt are Python programs and would read
    it; the extraction gets one in `env`."""
    name = next((words for words in _listed(root) if tuple(args[:len(words)]) == words), None)
    if name is None:
        raise Refused(f"this tool does not start `{' '.join(args)}`")
    own = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    try:
        done = subprocess.run(args, cwd=cwd or root, env=own | dict(env), text=True,
                              stdout=subprocess.PIPE if name[0] == "git" else None)
    except OSError as why:
        raise Refused(f"{' '.join(name)} could not be started: {why.strerror} ({why.filename})") from why
    if done.returncode != 0:
        raise Refused(f"{' '.join(name)} exited {done.returncode}")
    return done.stdout or ""
