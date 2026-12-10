"""
Continuous Deep Reasoning & Self-Healing Swarm Manager (Cognitive Mesh Ultimate)
Enables sustained multi-minute/hour deep reasoning sessions with MCTS tree search,
multi-agent debate, automated pytest validation, and iterative self-healing.
Updated to run for the FULL specified duration without early stopping.
"""

import asyncio
import time
import re
import structlog
from typing import Dict, Any, List, Callable

logger = structlog.get_logger(__name__)

def parse_time_duration(user_input: str) -> int:
    """
    Parses time duration in minutes from expressions like 'trong 10 phút', '2 giờ', '30 phút'.
    Returns duration in minutes (0 if no time expression found).
    """
    lower = user_input.lower()
    
    # Check hours
    hour_match = re.search(r'(?:trong|suốt)?\s*(\d+)\s*(?:giờ|h)', lower)
    if hour_match:
        return int(hour_match.group(1)) * 60
        
    # Check minutes
    min_match = re.search(r'(?:trong|suốt)?\s*(\d+)\s*(?:phút|m)', lower)
    if min_match:
        return int(min_match.group(1))
        
    return 0

class ContinuousDeepReasoningManager:
    def __init__(self, orchestrator, max_duration_minutes: int = 10):
        self.orchestrator = orchestrator
        self.max_duration_seconds = max_duration_minutes * 60
        self.log = logger.bind(component="ContinuousDeepReasoningManager")

    async def execute_deep_reasoning_session(self, task_description: str, refinement_callback: Callable = None) -> Dict[str, Any]:
        """
        Executes a sustained, multi-phase deep reasoning and self-healing session
        for the ENTIRE specified duration, continuously exploring MCTS paths, debating,
        and refining without early stopping.
        """
        start_time = time.time()
        self.log.info("deep_reasoning.session_start", task=task_description, max_duration_sec=self.max_duration_seconds)

        iterations = 0
        best_result = None
        session_history: List[Dict[str, Any]] = []

        # Run continuously for the FULL duration specified by the user
        while (time.time() - start_time) < self.max_duration_seconds:
            iterations += 1
            elapsed = time.time() - start_time
            remaining = self.max_duration_seconds - elapsed
            self.log.info("deep_reasoning.iteration_start", iteration=iterations, elapsed_sec=round(elapsed, 2), remaining_sec=round(remaining, 2))

            result = await self.orchestrator.process(task_description)
            
            session_history.append({
                "iteration": iterations,
                "success": result.success,
                "confidence": result.confidence,
                "output_length": len(result.output),
                "timestamp": time.time()
            })

            if result.success and (best_result is None or result.confidence >= best_result.confidence):
                best_result = result

            if refinement_callback:
                await refinement_callback(iterations, result)

            # Pause briefly between heavy multi-agent reasoning waves
            await asyncio.sleep(3.0)

        total_elapsed = time.time() - start_time
        self.log.info("deep_reasoning.session_complete", iterations=iterations, total_time_sec=round(total_elapsed, 2))

        return {
            "success": best_result.success if best_result else False,
            "best_output": best_result.output if best_result else "Session timed out without successful convergence.",
            "confidence": best_result.confidence if best_result else 0.0,
            "total_iterations": iterations,
            "duration_seconds": round(total_elapsed, 2),
            "history": session_history
        }
