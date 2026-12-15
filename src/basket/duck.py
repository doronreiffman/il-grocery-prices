"""The DuckDB connection the basket code opens: its temp folder, memory ceiling and thread count come from the
environment.

In Lambda the working directory is read-only and DuckDB's default temp folder is `.tmp` under it, and its
default memory limit is 80% of what it reads as the machine's RAM, which is not the function's memory. Left alone,
DuckDB also runs a thread a processor it sees, and Lambda gives a function processing power in proportion to its
memory, so a change of memory may change the threads (the processors DuckDB sees in Lambda are not logged:
UNVERIFIED), and the memory a query needs changes with them (docs/operations.md, "Sizing"). The Lambda sets
`DUCKDB_TEMP_DIRECTORY` (a folder under `/tmp`), `DUCKDB_MEMORY_LIMIT` (e.g. `1200MB`) and `DUCKDB_THREADS` (e.g.
`2`); on the Mac they stay unset and DuckDB's defaults stand.
A variable that is unset, empty or only spaces is unset; a temp folder is read without the spaces around it, as
`basket.handler.Config` reads the folder it sweeps. A temp folder that is not there yet is created, its parents too.
Each setting is passed as a prepared parameter, never put into the SQL text. DuckDB rounds a thread count with a
fraction and refuses one it cannot read as a number, or under 1, so the connection fails then.
"""
import os
from collections.abc import Mapping
from pathlib import Path

import duckdb

TEMP_DIRECTORY_VAR = "DUCKDB_TEMP_DIRECTORY"
MEMORY_LIMIT_VAR = "DUCKDB_MEMORY_LIMIT"
THREADS_VAR = "DUCKDB_THREADS"


def connect(env: Mapping[str, str] | None = None) -> duckdb.DuckDBPyConnection:
    """An in-memory connection with the temp folder, memory limit and thread count `env` names (default
    `os.environ`)."""
    env = os.environ if env is None else env
    con = duckdb.connect()
    temp_directory = env.get(TEMP_DIRECTORY_VAR, "").strip()
    if temp_directory:
        Path(temp_directory).mkdir(parents=True, exist_ok=True)
        con.execute("SET temp_directory = ?", [temp_directory])
    memory_limit = env.get(MEMORY_LIMIT_VAR, "")
    if memory_limit.strip():
        con.execute("SET memory_limit = ?", [memory_limit])
    threads = env.get(THREADS_VAR, "")
    if threads.strip():
        con.execute("SET threads = ?", [threads])
    return con
