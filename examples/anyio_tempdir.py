"""Check temporary directory cleanup on normal return and AnyIO cancellation."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import anyio
from anyio.lowlevel import checkpoint

from cancellens import Case, Completion, require, sweep


async def factory() -> TemporaryDirectory[str]:
    return TemporaryDirectory(prefix="cancellens-")


async def operation(directory: TemporaryDirectory[str]) -> None:
    try:
        (Path(directory.name) / "example.txt").write_text("example\n", encoding="utf-8")
        await checkpoint()
    finally:
        directory.cleanup()


async def oracle(directory: TemporaryDirectory[str], completion: Completion) -> None:
    require(completion.state in ("returned", "scope_cancelled"), "expected operation termination")
    directory_exists = await anyio.Path(directory.name).exists()
    require(not directory_exists, "temporary directory removed before teardown")


async def teardown(directory: TemporaryDirectory[str]) -> None:
    directory.cleanup()


async def main() -> None:
    report = await sweep(
        Case(factory, operation, oracle, teardown), cancellation_mode="anyio", backend="asyncio"
    )
    report.assert_passed()
    print(f"AnyIO {report.anyio_version} ({report.backend})")
    for attempt in report.attempts:
        print(f"{attempt.completion.state}: {attempt.outcome.value}")


if __name__ == "__main__":
    anyio.run(main, backend="asyncio")
