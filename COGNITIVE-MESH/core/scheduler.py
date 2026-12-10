"""
Async task scheduler with DAG execution, priority queues, and concurrency control.

Supports three scheduling modes:
- **schedule_parallel**: fan-out a list of tasks to run concurrently.
- **schedule_sequential**: run tasks one after another, piping results forward.
- **schedule_dag**: execute a directed acyclic graph of tasks respecting
  dependency edges, with maximum parallelism within each ready set.

Every task is wrapped in retry logic with exponential backoff and per-task
timeout enforcement.
"""

from __future__ import annotations

import asyncio
import time
import traceback
from dataclasses import dataclass, field
from enum import IntEnum
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Set,
    Tuple,
)

import structlog

logger = structlog.get_logger(__name__)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

class TaskPriority(IntEnum):
    """Priority levels – lower number = higher priority."""
    CRITICAL = 1
    HIGH = 3
    NORMAL = 5
    LOW = 7
    BACKGROUND = 9


@dataclass(order=True)
class ScheduledTask:
    """A unit of work to be executed by the scheduler.

    The *work* callable must be an async function that accepts
    ``(**kwargs)`` and returns a result value.
    """

    priority: int = TaskPriority.NORMAL
    task_id: str = field(default="", compare=False)
    work: Callable[..., Awaitable[Any]] = field(default=None, compare=False)  # type: ignore[assignment]
    kwargs: Dict[str, Any] = field(default_factory=dict, compare=False)
    depends_on: List[str] = field(default_factory=list, compare=False)
    timeout_seconds: float = field(default=120.0, compare=False)
    max_retries: int = field(default=2, compare=False)
    retry_backoff: float = field(default=1.0, compare=False)  # base seconds
    metadata: Dict[str, Any] = field(default_factory=dict, compare=False)


@dataclass
class TaskResult:
    """Outcome of a single scheduled task execution."""

    task_id: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    retries: int = 0
    latency_ms: float = 0.0


# Callback type for progress notifications
ProgressCallback = Callable[[str, str, Optional[Any]], Awaitable[None]]
# (task_id, event, optional_data)


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

class Scheduler:
    """Async task scheduler with bounded concurrency.

    Args:
        max_concurrency: maximum number of tasks running simultaneously.
        progress_callback: optional async callback fired on task events.
    """

    def __init__(
        self,
        max_concurrency: int = 5,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> None:
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._max_concurrency = max_concurrency
        self._progress_cb = progress_callback
        self._log = logger.bind(component="Scheduler")
        self._active_tasks: Dict[str, asyncio.Task[Any]] = {}

    # -- progress helpers -----------------------------------------------------

    async def _emit(self, task_id: str, event: str, data: Any = None) -> None:
        if self._progress_cb:
            try:
                await self._progress_cb(task_id, event, data)
            except Exception:
                pass  # never let a bad callback crash the scheduler

    # -- single task execution ------------------------------------------------

    async def _run_one(self, task: ScheduledTask) -> TaskResult:
        """Execute a single task with retries, backoff, and timeout."""
        retries = 0
        last_error: Optional[str] = None
        t0 = time.perf_counter()

        while retries <= task.max_retries:
            try:
                async with self._semaphore:
                    await self._emit(task.task_id, "started", {"retry": retries})
                    self._log.debug("task.running", task_id=task.task_id, retry=retries)

                    result = await asyncio.wait_for(
                        task.work(**task.kwargs),
                        timeout=task.timeout_seconds,
                    )

                elapsed = (time.perf_counter() - t0) * 1000
                await self._emit(task.task_id, "completed", result)
                return TaskResult(
                    task_id=task.task_id,
                    success=True,
                    result=result,
                    retries=retries,
                    latency_ms=round(elapsed, 2),
                )

            except asyncio.TimeoutError:
                last_error = f"Timeout after {task.timeout_seconds}s"
                self._log.warning("task.timeout", task_id=task.task_id, retry=retries)
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                self._log.warning(
                    "task.error",
                    task_id=task.task_id,
                    retry=retries,
                    error=last_error,
                    traceback=traceback.format_exc(),
                )

            retries += 1
            if retries <= task.max_retries:
                backoff = task.retry_backoff * (2 ** (retries - 1))
                self._log.info("task.retrying", task_id=task.task_id, backoff_s=backoff)
                await asyncio.sleep(backoff)

        elapsed = (time.perf_counter() - t0) * 1000
        await self._emit(task.task_id, "failed", last_error)
        return TaskResult(
            task_id=task.task_id,
            success=False,
            error=last_error,
            retries=retries - 1,
            latency_ms=round(elapsed, 2),
        )

    # -- scheduling modes -----------------------------------------------------

    async def schedule_parallel(
        self, tasks: List[ScheduledTask]
    ) -> Dict[str, TaskResult]:
        """Fan-out: run all tasks concurrently (bounded by semaphore).

        Returns:
            Mapping of task_id → TaskResult.
        """
        self._log.info("schedule.parallel", count=len(tasks))
        # Sort by priority so higher-priority tasks are submitted first
        sorted_tasks = sorted(tasks, key=lambda t: t.priority)

        coros = {t.task_id: self._run_one(t) for t in sorted_tasks}
        results_list = await asyncio.gather(*coros.values(), return_exceptions=False)
        return {tid: res for tid, res in zip(coros.keys(), results_list)}

    async def schedule_sequential(
        self, tasks: List[ScheduledTask]
    ) -> Dict[str, TaskResult]:
        """Run tasks one after another; each can access prior results via kwargs.

        The result of each task is injected into the next task's kwargs under
        the key ``"previous_result"``.
        """
        self._log.info("schedule.sequential", count=len(tasks))
        results: Dict[str, TaskResult] = {}
        previous: Any = None

        for task in tasks:
            if previous is not None:
                task.kwargs["previous_result"] = previous
            result = await self._run_one(task)
            results[task.task_id] = result
            if result.success:
                previous = result.result
            else:
                self._log.warning(
                    "schedule.sequential_abort",
                    failed_task=task.task_id,
                    error=result.error,
                )
                break  # stop the chain on failure

        return results

    async def schedule_dag(
        self, tasks: List[ScheduledTask]
    ) -> Dict[str, TaskResult]:
        """Execute tasks respecting dependency edges (DAG).

        Tasks whose dependencies have all completed successfully are launched
        in parallel.  If a dependency fails the dependent task is marked
        as failed without execution.

        Returns:
            Mapping of task_id → TaskResult for every task in the DAG.
        """
        self._log.info("schedule.dag", count=len(tasks))

        task_map: Dict[str, ScheduledTask] = {t.task_id: t for t in tasks}
        results: Dict[str, TaskResult] = {}
        completed: Set[str] = set()
        failed: Set[str] = set()
        remaining: Set[str] = set(task_map.keys())

        # Validate DAG (simple cycle check via topological sort attempt)
        self._validate_dag(task_map)

        while remaining:
            # Identify ready tasks: all deps satisfied
            ready: List[ScheduledTask] = []
            for tid in list(remaining):
                t = task_map[tid]
                deps = set(t.depends_on)
                if deps <= completed:
                    ready.append(t)
                elif deps & failed:
                    # dependency failed – skip this task
                    results[tid] = TaskResult(
                        task_id=tid,
                        success=False,
                        error="Dependency failed: " + ", ".join(deps & failed),
                    )
                    remaining.discard(tid)
                    failed.add(tid)

            if not ready:
                # Nothing is ready and nothing new can become ready → stuck
                for tid in remaining:
                    results[tid] = TaskResult(
                        task_id=tid,
                        success=False,
                        error="Deadlocked – unresolvable dependencies",
                    )
                break

            # Inject dependency results into kwargs
            for t in ready:
                dep_results = {
                    dep_id: results[dep_id].result
                    for dep_id in t.depends_on
                    if dep_id in results and results[dep_id].success
                }
                if dep_results:
                    t.kwargs["dependency_results"] = dep_results
                remaining.discard(t.task_id)

            # Run ready batch in parallel
            batch_results = await self.schedule_parallel(ready)
            results.update(batch_results)

            for tid, res in batch_results.items():
                if res.success:
                    completed.add(tid)
                else:
                    failed.add(tid)

        return results

    # -- utilities ------------------------------------------------------------

    @staticmethod
    def _validate_dag(task_map: Dict[str, ScheduledTask]) -> None:
        """Raise ValueError if the dependency graph contains a cycle."""
        visited: Set[str] = set()
        in_stack: Set[str] = set()

        def _dfs(node: str) -> None:
            if node in in_stack:
                raise ValueError(f"Cycle detected involving task {node!r}")
            if node in visited:
                return
            in_stack.add(node)
            if node in task_map:
                for dep in task_map[node].depends_on:
                    _dfs(dep)
            in_stack.discard(node)
            visited.add(node)

        for tid in task_map:
            _dfs(tid)

    async def cancel_all(self) -> None:
        """Cancel all actively tracked asyncio tasks."""
        for tid, atask in list(self._active_tasks.items()):
            if not atask.done():
                atask.cancel()
                self._log.info("task.cancelled", task_id=tid)
        self._active_tasks.clear()
