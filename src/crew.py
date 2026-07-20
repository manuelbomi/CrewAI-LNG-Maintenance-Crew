"""
Builds the three-agent LNG maintenance crew:

  Sensor Data Analyst -> Reliability Engineer -> Maintenance Planner

The Sensor Data Analyst's task description embeds the *real* output of
ActiveAlertsTool (called directly in Python -- see the module
docstring in tools.py for why), so its report is grounded in actual
knowledge-graph facts rather than invented ones. The Reliability
Engineer and Maintenance Planner each receive their predecessor's
output via `Task(context=[...])`, CrewAI's built-in sequential
hand-off mechanism -- nothing here manually stitches prompts together.

Run:
    python src/crew.py
"""
from _common import banner  # noqa: F401 (sets CREWAI_TRACING_ENABLED=false on import)

from crewai import Agent, Task, Crew, Process
from rdflib import Graph

from knowledge_graph import build_graph
from tools import build_tools
from offline_llm import SensorAnalystLLM, ReliabilityEngineerLLM, MaintenancePlannerLLM


def build_crew(graph: Graph, *, use_real_llm: bool = False) -> Crew:
    tools = build_tools(graph)

    if use_real_llm:
        from offline_llm import real_llm

        analyst_llm = reliability_llm = planner_llm = real_llm()
    else:
        analyst_llm = SensorAnalystLLM()
        reliability_llm = ReliabilityEngineerLLM()
        planner_llm = MaintenancePlannerLLM()

    sensor_analyst = Agent(
        role="Sensor Data Analyst",
        goal="Report exactly what the plant's sensors show, with no interpretation",
        backstory=(
            "You monitor the LNG plant's live sensor knowledge graph. You report "
            "facts only -- readings, thresholds, breaches -- never diagnoses."
        ),
        tools=[tools["active_alerts"], tools["equipment_status"]],
        llm=analyst_llm,
        verbose=False,
    )
    reliability_engineer = Agent(
        role="Reliability Engineer",
        goal="Turn sensor findings into root-cause hypotheses",
        backstory=(
            "You are a rotating-equipment reliability engineer who translates "
            "sensor anomalies into likely failure mechanisms."
        ),
        llm=reliability_llm,
        verbose=False,
    )
    maintenance_planner = Agent(
        role="Maintenance Planner",
        goal="Turn root-cause hypotheses into a concrete, prioritized action",
        backstory="You convert engineering findings into work orders with clear urgency.",
        llm=planner_llm,
        verbose=False,
    )

    # Pre-fetch the real tool output and embed it -- see tools.py and
    # crewai-multi-agent-tutorial's m3_custom_tools.py for why this is
    # the offline-safe grounding pattern.
    alerts_json = tools["active_alerts"].run()

    sensing_task = Task(
        description=(
            "Report the plant's current sensor findings. "
            f"ALERTS_DATA::{alerts_json}::END"
        ),
        expected_output="A factual list of any equipment breaching its sensor threshold.",
        agent=sensor_analyst,
    )
    diagnosis_task = Task(
        description="Given the sensor findings, propose root-cause hypotheses for each flagged equipment.",
        expected_output="One root-cause hypothesis per flagged equipment.",
        agent=reliability_engineer,
        context=[sensing_task],
    )
    planning_task = Task(
        description="Given the reliability engineer's hypotheses, propose a prioritized maintenance action.",
        expected_output="A concrete, urgency-ranked maintenance recommendation.",
        agent=maintenance_planner,
        context=[diagnosis_task],
    )

    return Crew(
        agents=[sensor_analyst, reliability_engineer, maintenance_planner],
        tasks=[sensing_task, diagnosis_task, planning_task],
        process=Process.sequential,
        verbose=False,
        tracing=False,
    )


def main() -> None:
    import os

    banner("LNG Maintenance Crew")
    graph = build_graph()
    crew = build_crew(graph, use_real_llm=bool(os.environ.get("ANTHROPIC_API_KEY")))
    result = crew.kickoff()

    print("=== LNG Maintenance Crew Report ===\n")
    for task in crew.tasks:
        print(f"[{task.agent.role}]\n  {task.output.raw}\n")
    print(f"Final recommendation:\n  {result.raw}")


if __name__ == "__main__":
    main()
