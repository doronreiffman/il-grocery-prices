"""The one place this package starts a command from, and the few it may start (docs/rebuild-past-days.md, "What it must
never do", 1). None of them writes to AWS: scripts/sync.sh, the one that asks AWS for anything, only copies from it
(tests/test_scripts.py)."""
import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from rebuild.guard import Refused

# This process's settings that a program does not get, by how their names begin. Git's can point it at another folder
# than the project's. dbt takes any of its options from one: with DBT_EMPTY it counts nothing and ends well, and with
# DBT_PROFILES_DIR or GROCERY_DBT_DB it writes its database elsewhere.
KEPT_FROM = {"git": ("GIT_",), "dbt": ("DBT_", "GROCERY_")}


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
    it; the extraction gets one in `env`. Nor do git and dbt get what KEPT_FROM names, and git is told not to write its
    index again, as `git status` may."""
    name = next((words for words in _listed(root) if tuple(args[:len(words)]) == words), None)
    if name is None:
        raise Refused(f"this tool does not start `{' '.join(args)}`")
    git, kept = name[0] == "git", KEPT_FROM.get(Path(name[0]).name, ())
    own = {key: value for key, value in os.environ.items() if key != "PYTHONPATH" and not key.startswith(kept)}
    if git:
        own["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        done = subprocess.run(args, cwd=cwd or root, env=own | dict(env), text=True,
                              stdout=subprocess.PIPE if git else None)
    except OSError as why:
        raise Refused(f"{' '.join(name)} could not be started: {why.strerror} ({why.filename})") from why
    if done.returncode != 0:
        raise Refused(f"{' '.join(name)} exited {done.returncode}")
    return done.stdout or ""
