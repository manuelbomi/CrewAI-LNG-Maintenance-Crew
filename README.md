# CrewAI LNG Maintenance Crew

A three-agent [CrewAI](https://docs.crewai.com) crew — **Sensor Data
Analyst → Reliability Engineer → Maintenance Planner** — that
investigates an LNG plant's equipment health and produces an
urgency-ranked maintenance recommendation, grounded end to end in a
real OWL/RDF knowledge graph rather than invented reasoning.

This is the applied-to-energy half of a 2-part CrewAI mini-portfolio,
itself part of a larger semantics/ontology/agent-frameworks portfolio.
See also:

- [`crewai-multi-agent-tutorial`](../crewai-multi-agent-tutorial) — the CrewAI fundamentals this crew applies (agents, tasks, sequential process, tools, grounding)
- [`crewai-manufacturing-quality-crew`](../crewai-manufacturing-quality-crew) — the manufacturing sibling, with sequential and hierarchical variants
- [`lng-plant-ontology-kg`](../lng-plant-ontology-kg) — a much deeper standalone treatment of the LNG ontology (SHACL shapes, OWL-RL reasoning, SPARQL-UPDATE predictive-maintenance rules); this repo uses a compact version of the same ontology to focus on the CrewAI orchestration story

## Why ground a crew in a knowledge graph

An LLM asked "what's wrong with Compressor101?" with no data access
will produce something plausible-sounding and wrong. This crew never
gets the chance: its first agent's task description is built by
**calling a real SPARQL query against the knowledge graph in Python
first**, then embedding the actual result into the prompt. Every
downstream agent only ever sees what an earlier agent said — so the
final recommendation is traceable, step by step, back to real sensor
readings.

```mermaid
flowchart LR
    KG[(LNG Knowledge Graph<br/>ontology/lng_ontology.ttl)] -->|SPARQL, via ActiveAlertsTool| A[Sensor Data Analyst]
    A -->|Task context| B[Reliability Engineer]
    B -->|Task context| C[Maintenance Planner]
    C --> R[Urgency-ranked recommendation]

    style KG fill:#4c6ef5,color:#fff
    style R fill:#e8590c,color:#fff
```

## Ontology (compact)

```mermaid
classDiagram
    class Equipment
    class Compressor
    class Pump
    class HeatExchanger
    class Sensor
    class Measurement
    class FailureMode

    Equipment <|-- Compressor
    Equipment <|-- Pump
    Equipment <|-- HeatExchanger
    Equipment "1" --> "1" Sensor : hasSensor
    Sensor "1" --> "many" Measurement : producedMeasurement
    Equipment "many" ..> "1" FailureMode : hasFailureMode
```

Full definition: [`ontology/lng_ontology.ttl`](ontology/lng_ontology.ttl).
The synthetic dataset in [`src/knowledge_graph.py`](src/knowledge_graph.py)
seeds one deliberate anomaly — `Compressor101`'s vibration sensor
(`VIB-101`) reads above its own `thresholdHigh` — so the crew has a
genuine finding to investigate.

## The crew

```mermaid
sequenceDiagram
    participant KG as Knowledge Graph
    participant SA as Sensor Data Analyst
    participant RE as Reliability Engineer
    participant MP as Maintenance Planner

    KG->>SA: ActiveAlertsTool() -> Compressor101 (VIB-101) = 8.64, threshold 6.0
    SA->>SA: report facts only, no diagnosis
    SA->>RE: Task context: sensor findings
    RE->>RE: Compressor + vibration -> bearing wear / rotor imbalance hypothesis
    RE->>MP: Task context: root-cause hypotheses
    MP->>MP: bearing wear mentioned -> URGENT
    MP-->>KG: (conceptually) work order raised
```

Each agent's `respond()` (in [`src/offline_llm.py`](src/offline_llm.py))
only ever reads the specific data embedded in its own task or handed
to it via CrewAI's `Task(context=[...])` — never anything else, so a
clean run (no threshold breaches) flows a "no action required" result
all the way through instead of inventing urgency. See
[`tests/test_pipeline.py`](tests/test_pipeline.py)'s
`test_crew_reports_no_action_when_no_alerts` for that case exercised
directly.

## Zero API key by default

Every agent runs against `DeterministicLLM`, a rule-based
implementation of CrewAI's `BaseLLM` interface — no API key required.
Set `ANTHROPIC_API_KEY` and `run_demo.py` automatically switches all
three agents to a real model (`offline_llm.real_llm()`); the
Agents/Tasks/Tools/Crew wiring is unchanged either way. See
`crewai-multi-agent-tutorial`'s
[`docs/react_transcript_example.md`](../crewai-multi-agent-tutorial/docs/react_transcript_example.md)
for exactly what a real model's live tool-calling transcript looks
like against this same kind of tool.

## Getting started

### Prerequisites

- Python 3.10, 3.11, or 3.12

### Setup

```bash
git clone <this-repo-url>
cd crewai-lng-maintenance-crew
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Run the demo

```bash
python run_demo.py
```

### Inspect the knowledge graph directly

```bash
python src/knowledge_graph.py
```

### Run the test suite

```bash
pytest -v
```

### Use a real LLM

```bash
export ANTHROPIC_API_KEY=sk-...   # Windows: $env:ANTHROPIC_API_KEY="sk-..."
python run_demo.py
```

## Project structure

```
crewai-lng-maintenance-crew/
├── ontology/
│   └── lng_ontology.ttl        # compact OWL equipment/sensor/failure-mode ontology
├── src/
│   ├── knowledge_graph.py      # builds + queries the populated RDF graph
│   ├── tools.py                # CrewAI BaseTool wrappers around the graph
│   ├── offline_llm.py          # DeterministicLLM (per-role) + real_llm() swap-in
│   └── crew.py                 # builds the 3-agent sequential crew
├── tests/
├── run_demo.py
├── pytest.ini
└── requirements.txt
```

## Tech stack

| Concern              | Library     |
|-----------------------|-------------|
| Agent orchestration    | [CrewAI](https://docs.crewai.com) |
| RDF graph & SPARQL     | [rdflib](https://rdflib.readthedocs.io/) |
| Testing                | [pytest](https://docs.pytest.org/) |

## License

[MIT](LICENSE)

---


### Thank you for reading

#### Please consider giving a star if you find the repo useful. Thank you.

---

### **AUTHOR'S BACKGROUND**
### Author's Name:  Emmanuel Oyekanlu
```
Skillset:   I have experience spanning several years in data science, enterprise AI architecture and solutions, developing scalable enterprise data pipelines,
enterprise solution architecture, architecting enterprise systems data and AI applications,
software and AI solution design and deployments, data engineering, industrial intelligent vision systems, high performance computing (GPU, CUDA), machine learning,
NLP, Agentic-AI and LLM applications as well as deploying scalable solutions (apps) on-prem and in the cloud.

I can be reached through: manuelbomi@yahoo.com

Publications:  https://scholar.google.com/citations?user=S-jTMfkAAAAJ&hl=en
LinkedIn:  https://www.linkedin.com/in/emmanuel-oyekanlu-6ba98616
Github:  https://github.com/manuelbomi

```
[![Icons](https://skillicons.dev/icons?i=aws,azure,gcp,scala,mongodb,redis,cassandra,kafka,anaconda,matlab,nodejs,django,py,c,anaconda,git,github,mysql,docker,kubernetes&theme=dark)](https://skillicons.dev)



