"""
CrewAI tools wrapping the LNG knowledge graph (knowledge_graph.py).
Attached to agents for real-LLM runs, where a tool-calling model
invokes them live through CrewAI's Action/Action Input loop; the
offline default (crew.py) calls these same functions directly and
embeds their output into task descriptions instead -- see
crewai-multi-agent-tutorial/docs/react_transcript_example.md for what
the live version of that loop looks like.
"""
import json

from pydantic import ConfigDict
from crewai.tools import BaseTool
from rdflib import Graph

import knowledge_graph as kg


class ListEquipmentTool(BaseTool):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "list_equipment"
    description: str = "Lists all equipment in the LNG plant knowledge graph, with type and train."
    graph: Graph = None

    def _run(self) -> str:
        return json.dumps(kg.list_equipment(self.graph))


class EquipmentStatusTool(BaseTool):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "equipment_status"
    description: str = (
        "Returns the latest sensor reading for a piece of equipment, its "
        "threshold, and whether it is currently breached. Takes one "
        "argument: equipment_id."
    )
    graph: Graph = None

    def _run(self, equipment_id: str) -> str:
        status = kg.equipment_status(self.graph, equipment_id)
        return json.dumps(status) if status else json.dumps({"error": f"no data for {equipment_id}"})


class ActiveAlertsTool(BaseTool):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "active_alerts"
    description: str = "Lists every piece of equipment currently breaching its sensor threshold."
    graph: Graph = None

    def _run(self) -> str:
        return json.dumps(kg.active_alerts(self.graph))


def build_tools(graph: Graph) -> dict[str, BaseTool]:
    return {
        "list_equipment": ListEquipmentTool(graph=graph),
        "equipment_status": EquipmentStatusTool(graph=graph),
        "active_alerts": ActiveAlertsTool(graph=graph),
    }
