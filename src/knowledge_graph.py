"""
Builds the small LNG equipment knowledge graph the crew's tool queries.

This mirrors the pipeline in the sibling `lng-plant-ontology-kg` repo
(ontology -> populate -> query) at a scale that fits inside one file:
this repo's point is the CrewAI orchestration, not re-deriving the
ontology/SHACL/reasoning story already told in depth over there.

Run directly for a smoke test:
    python src/knowledge_graph.py
"""
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, RDFS, XSD

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY_PATH = ROOT / "ontology" / "lng_ontology.ttl"
LNG = Namespace("https://example.org/ontology/lng-crew#")

random.seed(11)

# id, type, train, rated_power_kw, sensor_id, unit, normal_high
EQUIPMENT = [
    ("Compressor101", "Compressor", "Train1", 3200, "VIB-101", "mm/s", 6.0),
    ("Compressor102", "Compressor", "Train2", 3200, "VIB-102", "mm/s", 6.0),
    ("Pump201", "Pump", "Train1", 450, "VIB-201", "mm/s", 4.5),
    ("HeatExchanger301", "HeatExchanger", "Train1", 0, "TEMP-301", "C", 120.0),
]

# Sensor ids whose latest reading should breach threshold, so the crew
# has a genuine finding to reason about.
INJECTED_ANOMALIES = {"VIB-101"}

READINGS_PER_SENSOR = 4
START_TIME = datetime(2026, 7, 15, 0, 0, tzinfo=timezone.utc)


def build_graph() -> Graph:
    g = Graph()
    g.bind("lng", LNG)
    g.parse(ONTOLOGY_PATH, format="turtle")

    for eq_id, eq_type, train, power, sensor_id, unit, threshold_high in EQUIPMENT:
        equipment = LNG[eq_id]
        sensor = LNG[sensor_id]

        g.add((equipment, RDF.type, LNG[eq_type]))
        g.add((equipment, RDFS.label, Literal(eq_id)))
        g.add((equipment, LNG.partOfTrain, Literal(train)))
        g.add((equipment, LNG.ratedPowerKW, Literal(str(power), datatype=XSD.decimal)))
        g.add((equipment, LNG.hasSensor, sensor))

        g.add((sensor, RDF.type, LNG.Sensor))
        g.add((sensor, RDFS.label, Literal(sensor_id)))
        g.add((sensor, LNG.thresholdHigh, Literal(str(threshold_high), datatype=XSD.decimal)))

        for i in range(READINGS_PER_SENSOR):
            ts = START_TIME + timedelta(hours=i)
            is_last = i == READINGS_PER_SENSOR - 1
            if is_last and sensor_id in INJECTED_ANOMALIES:
                value = round(threshold_high * random.uniform(1.3, 1.6), 2)
            else:
                value = round(threshold_high * random.uniform(0.4, 0.9), 2)

            measurement = LNG[f"{sensor_id}_m{i}"]
            g.add((measurement, RDF.type, LNG.Measurement))
            g.add((measurement, LNG.measurementValue, Literal(str(value), datatype=XSD.decimal)))
            g.add((measurement, LNG.observedAt, Literal(ts.isoformat(), datatype=XSD.dateTime)))
            g.add((sensor, LNG.producedMeasurement, measurement))

    return g


_QUERY_PREFIX = "PREFIX lng: <https://example.org/ontology/lng-crew#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"


def list_equipment(g: Graph) -> list[dict]:
    query = _QUERY_PREFIX + """
        SELECT ?label ?type ?train WHERE {
            ?e a ?type ; rdfs:label ?label ; lng:partOfTrain ?train .
            FILTER (?type != lng:Equipment)
        } ORDER BY ?label
    """
    return [
        {"equipment": str(r.label), "type": str(r.type).rsplit("#", 1)[-1], "train": str(r.train)}
        for r in g.query(query)
    ]


def equipment_status(g: Graph, equipment_id: str) -> dict | None:
    """Latest reading for the given equipment's sensor, plus whether it
    breaches that sensor's own threshold -- the single fact-lookup the
    crew's tool exposes."""
    query = _QUERY_PREFIX + f"""
        SELECT ?sensorLabel ?value ?unit ?threshold ?ts WHERE {{
            lng:{equipment_id} lng:hasSensor ?sensor .
            ?sensor rdfs:label ?sensorLabel ; lng:thresholdHigh ?threshold ; lng:producedMeasurement ?m .
            ?m lng:measurementValue ?value ; lng:observedAt ?ts .
        }} ORDER BY DESC(?ts) LIMIT 1
    """
    rows = list(g.query(query))
    if not rows:
        return None
    r = rows[0]
    value = float(r.value)
    threshold = float(r.threshold)
    return {
        "equipment": equipment_id,
        "sensor": str(r.sensorLabel),
        "value": value,
        "threshold_high": threshold,
        "breached": value > threshold,
        "observed_at": str(r.ts),
    }


def active_alerts(g: Graph) -> list[dict]:
    alerts = []
    for row in list_equipment(g):
        status = equipment_status(g, row["equipment"])
        if status and status["breached"]:
            alerts.append({**row, **status})
    return alerts


def main() -> None:
    g = build_graph()
    print(f"Graph has {len(g)} triples.\n")
    print("Equipment inventory:")
    for row in list_equipment(g):
        print(f"  {row}")
    print("\nActive alerts:")
    for alert in active_alerts(g):
        print(f"  {alert}")


if __name__ == "__main__":
    main()
