"""
Prompt Optimization Module (DSPy-style) for Cognitive Mesh.

Provides programmatic prompt engineering, signature definitions, few-shot bootstrapping,
and instruction optimization with parallel evaluation.
"""

from __future__ import annotations

import asyncio
import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class Example:
    """A single training or validation example with inputs and expected outputs."""
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def with_inputs(self, **kwargs: Any) -> Example:
        self.inputs.update(kwargs)
        return self

    def with_outputs(self, **kwargs: Any) -> Example:
        self.outputs.update(kwargs)
        return self


@dataclass
class Signature:
    """Defines the input/output contract and instructions for a prompt."""
    instruction: str
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    description: str = ""

    def format_prompt(self, inputs: Dict[str, Any], demos: List[Example] | None = None) -> str:
        """Format prompt with instruction, few-shot demonstrations, and inputs."""
        parts = [f"Instruction: {self.instruction}"]
        if self.description:
            parts.insert(0, f"Description: {self.description}")

        if demos:
            parts.append("\n--- Examples ---")
            for i, demo in enumerate(demos, 1):
                parts.append(f"\nExample {i}:")
                for k, v in demo.inputs.items():
                    if k in self.inputs:
                        parts.append(f"{k}: {v}")
                for k, v in demo.outputs.items():
                    if k in self.outputs:
                        parts.append(f"-> {k}: {v}")

        parts.append("\n--- Current Task ---")
        for k in self.inputs:
            if k in inputs:
                parts.append(f"{k}: {inputs[k]}")

        for k in self.outputs:
            parts.append(f"{k}:")

        return "\n".join(parts)


class Predictor:
    """Executes prompt generation using a signature, few-shot demos, and an LLM client."""

    def __init__(
        self,
        signature: Signature,
        llm_client: Callable[[str], Any] | None = None,
    ) -> None:
        self.signature = signature
        self.llm_client = llm_client
        self.demos: List[Example] = []
        self._log = logger.bind(component="Predictor")

    async def forward(self, **kwargs: Any) -> Dict[str, Any]:
        """Execute prediction for given input arguments."""
        prompt = self.signature.format_prompt(kwargs, self.demos)
        
        if self.llm_client is not None:
            if asyncio.iscoroutinefunction(self.llm_client):
                raw_response = await self.llm_client(prompt)
            else:
                raw_response = self.llm_client(prompt)
        else:
            raw_response = f"Simulated output for inputs: {kwargs}"

        result: Dict[str, Any] = {}
        output_text = str(raw_response)
        result["output"] = output_text

        # Robust block/multi-line parsing for output keys
        for out_key in self.signature.outputs:
            marker = f"{out_key}:"
            if marker in output_text:
                try:
                    start_idx = output_text.find(marker) + len(marker)
                    # Extract until next output key or end of text
                    val_text = output_text[start_idx:].strip()
                    for other_key in self.signature.outputs:
                        if other_key != out_key:
                            other_marker = f"\n{other_key}:"
                            if other_marker in val_text:
                                val_text = val_text.split(other_marker)[0]
                    result[out_key] = val_text.strip()
                except Exception:
                    pass

        if len(self.signature.outputs) == 1 and self.signature.outputs[0] not in result:
            result[self.signature.outputs[0]] = output_text

        return result

    async def __call__(self, **kwargs: Any) -> Dict[str, Any]:
        return await self.forward(**kwargs)


@dataclass
class OptimizeResult:
    """Result of prompt optimization."""
    best_score: float
    optimized_predictor: Predictor
    trace: List[Dict[str, Any]] = field(default_factory=list)
    best_instruction: str = ""
    best_demos: List[Example] = field(default_factory=list)


class PromptOptimizer:
    """Base class for prompt optimization teleprompters."""

    def __init__(self, metric: Callable[[Example, Dict[str, Any]], float]) -> None:
        self.metric = metric


class BootstrapFewShot(PromptOptimizer):
    """Bootstraps few-shot examples from a training set that pass the evaluation metric over rounds."""

    def __init__(
        self,
        metric: Callable[[Example, Dict[str, Any]], float],
        max_bootstrapped_demos: int = 3,
        max_rounds: int = 2,
        success_threshold: float = 0.5,
    ) -> None:
        super().__init__(metric)
        self.max_demos = max_bootstrapped_demos
        self.max_rounds = max_rounds
        self.success_threshold = success_threshold

    async def compile(self, student: Predictor, trainset: List[Example]) -> OptimizeResult:
        """Compile/optimize student predictor by iteratively bootstrapping successful demonstrations."""
        trace: List[Dict[str, Any]] = []
        successful_demos: List[Example] = []
        best_score = 0.0

        for round_idx in range(self.max_rounds):
            for example in trainset:
                pred = await student(**example.inputs)
                score = self.metric(example, pred)
                trace.append({"round": round_idx + 1, "example": example.inputs, "prediction": pred, "score": score})
                if score >= self.success_threshold and example not in successful_demos:
                    successful_demos.append(example)
                if score > best_score:
                    best_score = score

        best_demos = successful_demos[:self.max_demos]
        student.demos = best_demos

        return OptimizeResult(
            best_score=best_score or (1.0 if trainset else 0.0),
            optimized_predictor=student,
            trace=trace,
            best_instruction=student.signature.instruction,
            best_demos=best_demos,
        )


class InstructionOptimizer(PromptOptimizer):
    """Optimizes instruction text by evaluating candidate variations in parallel against a validation dataset."""

    def __init__(
        self,
        metric: Callable[[Example, Dict[str, Any]], float],
        candidate_instructions: List[str],
    ) -> None:
        super().__init__(metric)
        self.candidate_instructions = candidate_instructions

    async def compile(self, student: Predictor, valset: List[Example]) -> OptimizeResult:
        """Evaluate candidate instructions in parallel on validation set and pick the best one."""
        best_instruction = student.signature.instruction
        best_score = -1.0
        trace: List[Dict[str, Any]] = []

        original_instruction = student.signature.instruction
        candidates = [original_instruction] + self.candidate_instructions

        async def evaluate_instruction(inst: str) -> tuple[str, float]:
            student_copy = copy.deepcopy(student)
            student_copy.signature.instruction = inst
            
            async def evaluate_example(ex: Example) -> float:
                pred = await student_copy(**ex.inputs)
                return self.metric(ex, pred)

            scores = await asyncio.gather(*(evaluate_example(ex) for ex in valset))
            avg_score = sum(scores) / len(valset) if valset else 0.0
            return inst, avg_score

        results = await asyncio.gather(*(evaluate_instruction(inst) for inst in candidates))

        for inst, avg_score in results:
            trace.append({"instruction": inst, "average_score": avg_score})
            if avg_score > best_score:
                best_score = avg_score
                best_instruction = inst

        student.signature.instruction = best_instruction
        return OptimizeResult(
            best_score=best_score,
            optimized_predictor=student,
            trace=trace,
            best_instruction=best_instruction,
            best_demos=student.demos,
        )
