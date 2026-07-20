import pytest

from knowledge_graph import build_graph, list_equipment, equipment_status, active_alerts
from tools import build_tools
from crew import build_crew


@pytest.fixture(scope="module")
def graph():
    return build_graph()


def test_knowledge_graph_has_expected_equipment(graph):
    labels = {row["equipment"] for row in list_equipment(graph)}
    assert labels == {"Compressor101", "Compressor102", "Pump201", "HeatExchanger301"}


def test_equipment_status_detects_injected_breach(graph):
    status = equipment_status(graph, "Compressor101")
    assert status["breached"] is True
    assert status["sensor"] == "VIB-101"


def test_equipment_status_normal_for_unflagged_equipment(graph):
    status = equipment_status(graph, "Pump201")
    assert status["breached"] is False


def test_active_alerts_only_lists_breached_equipment(graph):
    alerts = active_alerts(graph)
    flagged = {a["equipment"] for a in alerts}
    assert flagged == {"Compressor101"}


def test_tools_wrap_knowledge_graph_correctly(graph):
    tools = build_tools(graph)
    import json

    alerts = json.loads(tools["active_alerts"].run())
    assert alerts[0]["equipment"] == "Compressor101"

    status = json.loads(tools["equipment_status"].run(equipment_id="Compressor101"))
    assert status["breached"] is True


def test_crew_runs_end_to_end_and_names_the_flagged_equipment(graph):
    crew = build_crew(graph)
    result = crew.kickoff()

    sensor_output = crew.tasks[0].output.raw
    diagnosis_output = crew.tasks[1].output.raw
    plan_output = crew.tasks[2].output.raw

    assert "Compressor101" in sensor_output
    assert "bearing wear" in diagnosis_output or "rotor imbalance" in diagnosis_output
    assert "URGENT" in plan_output
    assert result.raw == plan_output


def test_crew_reports_no_action_when_no_alerts():
    """A graph with no breaches should flow a clean 'no action needed'
    recommendation all the way through, proving the crew doesn't invent
    urgency that isn't in the data."""
    from rdflib import Graph
    import knowledge_graph as kg

    clean_graph = Graph()
    clean_graph.bind("lng", kg.LNG)
    clean_graph.parse(kg.ONTOLOGY_PATH, format="turtle")
    # Only add one piece of equipment, well within its threshold.
    from rdflib import Literal, RDF, RDFS, XSD

    eq = kg.LNG.Pump999
    sensor = kg.LNG["VIB-999"]
    clean_graph.add((eq, RDF.type, kg.LNG.Pump))
    clean_graph.add((eq, RDFS.label, Literal("Pump999")))
    clean_graph.add((eq, kg.LNG.partOfTrain, Literal("Train1")))
    clean_graph.add((eq, kg.LNG.hasSensor, sensor))
    clean_graph.add((sensor, RDF.type, kg.LNG.Sensor))
    clean_graph.add((sensor, RDFS.label, Literal("VIB-999")))
    clean_graph.add((sensor, kg.LNG.thresholdHigh, Literal("10.0", datatype=XSD.decimal)))
    m = kg.LNG["VIB-999_m0"]
    clean_graph.add((m, RDF.type, kg.LNG.Measurement))
    clean_graph.add((m, kg.LNG.measurementValue, Literal("1.0", datatype=XSD.decimal)))
    clean_graph.add((m, kg.LNG.observedAt, Literal("2026-07-15T00:00:00+00:00", datatype=XSD.dateTime)))
    clean_graph.add((sensor, kg.LNG.producedMeasurement, m))

    crew = build_crew(clean_graph)
    crew.kickoff()
    assert "No equipment is currently breaching" in crew.tasks[0].output.raw
    assert "No maintenance action is required" in crew.tasks[2].output.raw
