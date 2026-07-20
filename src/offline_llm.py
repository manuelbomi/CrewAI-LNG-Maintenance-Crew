"""
A deterministic, zero-API-key stand-in LLM for this crew's three
agents. Same pattern as crewai-multi-agent-tutorial/src/offline_llm.py
(see that repo for the fully-documented version and a captured
real-LLM transcript) -- kept as its own copy here so this repo clones
and runs standalone.

`respond()` is dispatched by agent role, and each branch parses
whatever data was embedded into the task description or upstream
context by crew.py -- never anything else. That's what keeps the
crew's final report traceable to real knowledge-graph facts instead of
invented ones.
"""
import json
import os
import re
from abc import abstractmethod

from crewai import BaseLLM

_ROLE_RE = re.compile(r"You are (.*?)\.")
_TASK_RE = re.compile(r"Current Task:\s*(.*?)\n\nThis is the expected criteria", re.DOTALL)
_CONTEXT_RE = re.compile(
    r"This is the context you're working with:\n(.*?)\n\nProvide your complete response", re.DOTALL
)


def extract_role(text: str) -> str:
    m = _ROLE_RE.search(text)
    return m.group(1) if m else "Agent"


def extract_current_task(text: str) -> str:
    m = _TASK_RE.search(text)
    return m.group(1).strip() if m else ""


def extract_context(text: str) -> str:
    m = _CONTEXT_RE.search(text)
    return m.group(1).strip() if m else ""


class DeterministicLLM(BaseLLM):
    def __init__(self, model: str = "offline/deterministic"):
        super().__init__(model=model)

    @abstractmethod
    def respond(self, role: str, task: str, context: str) -> str: ...

    def call(self, messages, tools=None, callbacks=None, available_functions=None,
              from_task=None, from_agent=None, response_model=None) -> str:
        text = messages if isinstance(messages, str) else " ".join(
            str(m.get("content", "")) for m in messages
        )
        answer = self.respond(extract_role(text), extract_current_task(text), extract_context(text))
        return f"Thought: I now know the final answer\nFinal Answer: {answer}"


def real_llm():
    """Swap-in for a genuine reasoning model. Requires ANTHROPIC_API_KEY."""
    from crewai import LLM

    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("Set ANTHROPIC_API_KEY to use a real model instead of DeterministicLLM.")
    return LLM(model="anthropic/claude-sonnet-5")


class SensorAnalystLLM(DeterministicLLM):
    """Reads the pre-fetched active-alerts data embedded in its task
    description and reports it factually -- no diagnosis, just facts."""

    def respond(self, role: str, task: str, context: str) -> str:
        if "ALERTS_DATA::" not in task:
            return "No sensor data was provided."
        alerts = json.loads(task.split("ALERTS_DATA::", 1)[1].split("::END", 1)[0])
        if not alerts:
            return "No equipment is currently breaching its sensor threshold."
        parts = [
            f"{a['equipment']} ({a['sensor']}): {a['value']} exceeds threshold {a['threshold_high']}"
            for a in alerts
        ]
        return "Sensor findings: " + "; ".join(parts) + "."


class ReliabilityEngineerLLM(DeterministicLLM):
    """Reads the Sensor Analyst's findings (via context) and adds a
    root-cause hypothesis per equipment type mentioned."""

    _HYPOTHESES = {
        "Compressor": "vibration breach is consistent with early-stage bearing wear or rotor imbalance",
        "Pump": "vibration breach is consistent with cavitation or misalignment",
        "HeatExchanger": "temperature breach is consistent with fouling or reduced coolant flow",
    }

    def respond(self, role: str, task: str, context: str) -> str:
        if not context or "No equipment is currently breaching" in context:
            return "No anomalies to diagnose: sensor findings showed nothing out of range."
        hypotheses = []
        for equipment_type, hypothesis in self._HYPOTHESES.items():
            if equipment_type in context:
                hypotheses.append(f"{equipment_type}: {hypothesis}")
        if not hypotheses:
            return f"Reviewed findings ('{context[:60]}...'); no equipment type matched a known failure hypothesis."
        return "Root-cause hypotheses based on the sensor findings: " + "; ".join(hypotheses) + "."


class MaintenancePlannerLLM(DeterministicLLM):
    """Reads the Reliability Engineer's hypotheses (via context) and
    proposes a concrete, urgency-ranked maintenance action."""

    def respond(self, role: str, task: str, context: str) -> str:
        if not context or "No anomalies to diagnose" in context:
            return "No maintenance action is required; no active findings were reported."
        urgency = "URGENT" if "bearing wear" in context or "rotor imbalance" in context else "ROUTINE"
        return (
            f"[{urgency}] Recommend scheduling an inspection work order based on: "
            f"'{context[:100]}...'. Assign to the mechanical reliability team."
        )
