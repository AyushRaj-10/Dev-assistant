# AEGIS — Multi-Agent Emergency Intelligence & Response Coordination System

**AEGIS** is a multi-agent emergency intelligence and advisory response planning system built with **Google Agent Development Kit (ADK)**, **Pydantic**, and **Gemini (`gemini-3.8-flash`)**.

Given raw, potentially conflicting or unverified emergency reports, AEGIS first performs structured intelligence triage to separate confirmed facts from unverified claims and missing details, stores shared incident state in the ADK session, and then concurrently generates structured advisory plans for **communications**, **resource logistics**, and **rescue response**.

> [!IMPORTANT]
> **Advisory-Only Design:** AEGIS is strictly an intelligence and planning assistant. Every agent is instructed never to invent facts or casualties, never to treat unverified witness claims as confirmed, never to issue autonomous dispatch or evacuation orders, and never to replace qualified human emergency responders.

---

## Architecture Diagram

```mermaid
flowchart TB
    Input["Incoming Emergency Reports<br/>(User / Operator Input)"] --> Coordinator

    subgraph Coordinator["aegis_coordinator (SequentialAgent) — agent.py"]
        direction TB

        subgraph Stage1["Stage 1: Intelligence Triage"]
            Sentinel["SENTINEL Agent<br/>(agents/sentinal/agent.py)<br/>Model: gemini-3.8-flash"]
        end

        subgraph SessionState["ADK Session State (Shared Memory)"]
            IncidentObj["state['incident']<br/>• incident_id<br/>• original_report<br/>• status: REPORTED | UNDER_ASSESSMENT | COORDINATING | RESOLVED<br/>• actions_taken: list of agent audit entries"]
            AssessmentObj["state['sentinel_assessment']<br/>IntelligenceAssessment (Pydantic)"]
            PlanOutputs["Parallel Plan Outputs<br/>• state['relay_communication_plan'] (CommunicationPlan)<br/>• state['supplynet_resource_plan'] (ResourcePlan)<br/>• state['rescue_plan'] (RescuePlan)"]
        end

        subgraph Stage2["Stage 2: response_analysis (ParallelAgent) — agent.py"]
            direction LR
            Relay["RELAY Agent<br/>(agents/relay/agent.py)<br/>Communication Planning"]
            SupplyNet["SUPPLYNET Agent<br/>(agents/supplynet/agent.py)<br/>Resource & Logistics Planning"]
            Rescue["RESCUE Agent<br/>(agents/rescue/agent.py)<br/>Safety & Rescue Planning"]
        end

        Sentinel -- "initialize_incident<br/>update_incident_status<br/>record_incident_action" --> IncidentObj
        Sentinel -- "output_key='sentinel_assessment'" --> AssessmentObj

        AssessmentObj -. "get_sentinel_assessment()" .-> Relay
        AssessmentObj -. "get_sentinel_assessment()" .-> SupplyNet
        AssessmentObj -. "get_sentinel_assessment()" .-> Rescue

        IncidentObj -. "get_incident() /<br/>record_incident_action()" .-> Relay
        IncidentObj -. "get_incident() /<br/>record_incident_action()" .-> SupplyNet
        IncidentObj -. "get_incident() /<br/>record_incident_action()" .-> Rescue

        Relay -- "output_key='relay_communication_plan'" --> PlanOutputs
        SupplyNet -- "output_key='supplynet_resource_plan'" --> PlanOutputs
        Rescue -- "output_key='rescue_plan'" --> PlanOutputs
    end

    PlanOutputs --> Output["Structured Multi-Domain Advisory Plans<br/>(Communication, Resource, Rescue)"]
```

---

## How the System Works (Step-by-Step)

### 1. Two-Stage Orchestration (`agent.py`)
The root entry point is `root_agent` (`name="aegis_coordinator"`), implemented as a `google.adk.agents.SequentialAgent`:

1. **Sequential Stage 1 — Intelligence Analysis (`sentinel_agent`)**:
   - Runs first on the incoming emergency report.
   - Initializes and updates the incident record in ADK session state and produces a structured `IntelligenceAssessment` stored at `sentinel_assessment`.
2. **Parallel Stage 2 — Concurrent Response Planning (`response_analysis`)**:
   - Implemented as a `google.adk.agents.ParallelAgent` containing three sub-agents (`relay_agent`, `supplynet_agent`, `rescue_agent`).
   - All three agents execute concurrently once SENTINEL finishes, reading both the shared `incident` state and `sentinel_assessment` to generate domain-specific structured plans and log their planning actions back into `incident["actions_taken"]`.

---

## Detailed Breakdown of All Components

### 2. Specialized Agents (`agents/`)

All four agents use `google.adk.agents.Agent` backed by `gemini-3.8-flash` and enforce strict Pydantic `output_schema` contracts.

#### A. SENTINEL (`agents/sentinal/agent.py`)
* **ADK Name:** `sentinel` *(note: folder is spelled `sentinal`)*
* **Role:** Intelligence Analysis Agent
* **Responsibilities:**
  1. Analyze incoming emergency reports.
  2. Extract key findings.
  3. Identify conflicting claims across multiple reports.
  4. Identify missing information critical to situational awareness.
  5. Separate independently verified facts from unverified claims.
  6. Produce a structured `IntelligenceAssessment` saved under `output_key="sentinel_assessment"`.
* **Guardrails:** Never invents facts, never treats unverified claims as confirmed, communicates uncertainty clearly, and makes no operational decisions.
* **Tools:** `initialize_incident`, `get_incident`, `update_incident_status`, `record_incident_action`.

#### B. RELAY (`agents/relay/agent.py`)
* **ADK Name:** `relay`
* **Role:** Emergency Communication Agent
* **Responsibilities:**
  1. Retrieve current incident data and SENTINEL's intelligence assessment.
  2. Identify target groups/teams that require incident updates.
  3. Assign communication priorities (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
  4. Draft clear, uncertainty-aware messages for each recipient group.
  5. Identify information gaps affecting communications.
  6. Record the completed planning action in the incident audit log.
  7. Output a `CommunicationPlan` under `output_key="relay_communication_plan"`.
* **Guardrails:** Never invents information, never presents unverified claims as confirmed facts, never makes operational/dispatch decisions, never claims a message was sent, and never independently contacts emergency services.
* **Tools:** `get_incident`, `get_sentinel_assessment`, `record_incident_action`.

#### C. SUPPLYNET (`agents/supplynet/agent.py`)
* **ADK Name:** `supplynet`
* **Role:** Resource Intelligence & Logistics Planning Agent
* **Responsibilities:**
  1. Retrieve current incident data and SENTINEL's assessment.
  2. Identify emergency resource needs (e.g., ambulances, rescue teams, firefighters, medical personnel).
  3. Estimate quantities *only* when sufficient evidence exists (otherwise sets `quantity_estimate` to `null` / `None`).
  4. Classify urgency (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) and supporting evidence (`VERIFIED`, `UNVERIFIED`, `ESTIMATED`, `UNKNOWN`).
  5. Document resource constraints, operational warnings, and missing information.
  6. Record the planning action and output a `ResourcePlan` under `output_key="supplynet_resource_plan"`.
* **Guardrails:** Never invents or assumes resource availability, never invents affected population counts, never treats estimates as verified facts, and never dispatches resources autonomously.
* **Tools:** `get_incident`, `get_sentinel_assessment`, `record_incident_action`.

#### D. RESCUE (`agents/rescue/agent.py`)
* **ADK Name:** `rescue`
* **Role:** Emergency Response & Rescue Planning Agent
* **Responsibilities:**
  1. Retrieve current incident data and SENTINEL's assessment.
  2. Evaluate rescue priorities with evidence status and justification.
  3. Identify structural and environmental hazards (`SafetyRisk`) along with severity and precautions for qualified personnel.
  4. Evaluate evacuation considerations and immediate advisory recommendations.
  5. Document missing information needed for a reliable response plan.
  6. Record the planning action and output a `RescuePlan` under `output_key="rescue_plan"`.
* **Guardrails:** Never invents victims or casualties, never assumes people are trapped without evidence, never declares a dangerous location safe, never issues autonomous rescue/evacuation orders, and never replaces qualified responders.
* **Tools:** `get_incident`, `get_sentinel_assessment`, `record_incident_action`.

---

### 3. Structured Output Schemas (`schemas/`)

Every agent outputs validated JSON conforming to Pydantic `BaseModel` schemas:

| File | Models | Key Fields & Constraints |
| :--- | :--- | :--- |
| `schemas/intelligence.py` | `IntelligenceAssessment` | `incident_summary`, `key_findings`, `verified_information`, `unverified_information`, `conflicting_information`, `missing_information` |
| `schemas/communication.py` | `CommunicationMessage`, `CommunicationPlan` | `communication_summary`, `target_groups`, `priority` (`LOW`/`MEDIUM`/`HIGH`/`CRITICAL`), `messages` (`recipient`, `priority`, `message`), `information_gaps` |
| `schemas/resources.py` | `ResourceRequirement`, `ResourcePlan` | `resource_summary`, `requirements` (`resource_type`, `purpose`, `quantity_estimate: int \| None` with `ge=0`, `urgency`, `evidence_status`, `justification`), `resource_constraints`, `missing_information`, `operational_warnings` |
| `schemas/rescue.py` | `RescuePriority`, `SafetyRisk`, `RescuePlan` | `response_summary`, `rescue_priorities` (`target`, `priority`, `justification`, `evidence_status`), `identified_risks` (`risk`, `severity`, `precaution`), `evacuation_considerations`, `immediate_recommendations`, `missing_information` |

**Common Evidence Classification Values** (used in `ResourceRequirement` and `RescuePriority`):
* `VERIFIED` — Independently confirmed
* `UNVERIFIED` — Reported but unconfirmed
* `ESTIMATED` — Derived/estimated from available signals
* `UNKNOWN` — Insufficient information

---

### 4. ADK Session Tools (`tools/incident_tools.py`)

Agents interact with shared ADK `ToolContext.state` through five tool functions:

* `initialize_incident(incident_id, original_report, tool_context)` — Creates `state["incident"]` with status `"REPORTED"` and an empty `actions_taken` list. Prevents overwriting if an incident already exists in the session.
* `get_incident(tool_context)` — Returns the active incident dictionary from `state["incident"]`, or an error if none exists.
* `update_incident_status(status, tool_context)` — Validates and updates `incident["status"]` to one of:
  * `REPORTED`
  * `UNDER_ASSESSMENT`
  * `COORDINATING`
  * `RESOLVED`
* `record_incident_action(agent_name, action, tool_context)` — Appends `{ "agent": agent_name, "action": action }` to `incident["actions_taken"]` as an audit trail of agent activity.
* `get_sentinel_assessment(tool_context)` — Reads `state["sentinel_assessment"]` so downstream parallel agents (`RELAY`, `SUPPLYNET`, `RESCUE`) can consume SENTINEL's structured triage output.

---

### 5. Incident State Management (`state/incident_state.py`)

Provides the core state-dictionary helpers used by `tools/incident_tools.py` (and available for direct testing):
* `initialize_incident(state, incident_id, original_report)`
* `get_incident(state)`
* `update_incident_status(state, status)` (raises `ValueError` on invalid status or missing incident)
* `store_sentinel_assessment(state, assessment)`
* `add_incident_action(state, action)`

These maintain the shared `state["incident"]` structure (`incident_id`, `original_report`, `status`, `sentinel_assessment`, `actions_taken`) and reassign `state["incident"]` on updates for ADK session state delta tracking.

---

### 6. Execution Entry Point (`main.py`)

`main.py` loads `.env`, ensures the `aegis` package is importable when executed directly, sets up an ADK `InMemorySessionService` and `Runner` (`APP_NAME = "aegis"`, `USER_ID = "operator_001"`) against `aegis.agent.root_agent` (`aegis_coordinator`), and runs a sample multi-source emergency scenario:
* **Incident ID:** `INC-001`
* **Location:** Sector 12, North District
* **Report 1:** Resident reports building collapse following an explosion
* **Report 2:** Shopkeeper reports smoke but does not confirm a collapse
* **Report 3:** Caller claims ~20 people may be trapped inside
* **Verification Note:** No official emergency team has verified the reports yet

After execution, it prints each agent's final response (`SENTINEL`, `RELAY`, `SUPPLYNET`, `RESCUE`) and inspects `incident`, `sentinel_assessment`, `relay_communication_plan`, `supplynet_resource_plan`, and `rescue_plan` in session state.

---

## Project Directory Structure

```text
aegis/
├── __init__.py
├── agent.py                        # Root SequentialAgent (aegis_coordinator) + ParallelAgent (response_analysis)
├── main.py                         # Async ADK Runner script executing the full AEGIS coordinator
├── requirements.txt                # Dependency manifest (currently empty)
├── agents/
│   ├── __init__.py
│   ├── sentinal/
│   │   ├── __init__.py
│   │   └── agent.py                # SENTINEL intelligence analysis agent
│   ├── relay/
│   │   ├── __init__.py
│   │   └── agent.py                # RELAY communication planning agent
│   ├── supplynet/
│   │   ├── __init__.py
│   │   └── agent.py                # SUPPLYNET resource planning agent
│   └── rescue/
│       ├── __init__.py
│       └── agent.py                # RESCUE emergency response planning agent
├── schemas/
│   ├── __init__.py
│   ├── intelligence.py             # IntelligenceAssessment schema
│   ├── communication.py            # CommunicationPlan & CommunicationMessage schemas
│   ├── resources.py                # ResourcePlan & ResourceRequirement schemas
│   └── rescue.py                   # RescuePlan, RescuePriority & SafetyRisk schemas
├── state/
│   ├── __init__.py
│   └── incident_state.py           # Core incident state management helpers
└── tools/
    ├── __init__.py
    └── incident_tools.py           # ADK ToolContext wrappers delegating to state/incident_state.py
```

---

## Current Project Notes

1. **`requirements.txt`:** Currently empty; runtime requires `google-adk`, `google-genai`, `pydantic`, and `python-dotenv` (plus an authenticated Gemini API environment via `.env`).
2. **Directory Naming:** The SENTINEL agent directory is named `agents/sentinal/` while its ADK agent `name` is `"sentinel"`.
