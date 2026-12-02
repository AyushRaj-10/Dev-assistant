# Google ADK Learning Guide & Mastery Checklist

This guide tracks what you have already built and learned in **AEGIS** (using `google-adk 2.15.0`) and gives you a structured roadmap + checklist for the rest of the **Google Agent Development Kit (ADK)** framework.

---

## Part 1: What You Have Already Learned (Built in AEGIS)

By building AEGIS, you already covered the core foundations of multi-agent development in ADK:

1. **LLM Agents (`Agent` / `LlmAgent`)**
   - Defining specialized agents (`sentinel`, `relay`, `supplynet`, `rescue`) with `name`, `model`, `description`, and role-specific `instruction` prompts (`agents/*/agent.py`).
2. **Workflow Composition (`SequentialAgent` & `ParallelAgent`)**
   - Chaining stages in order with `SequentialAgent` (`aegis_coordinator` in `agent.py`).
   - Fanning out independent specialists concurrently with `ParallelAgent` (`response_analysis` running `relay`, `supplynet`, and `rescue` in parallel).
3. **Custom Function Tools & `ToolContext`**
   - Exposing Python functions as agent tools (`initialize_incident`, `get_incident`, `update_incident_status`, `record_incident_action`, `get_sentinel_assessment` in `tools/incident_tools.py`).
   - Using `ToolContext` inside tools to read and update session state.
4. **Shared Session State & `output_key`**
   - Passing structured results between agents via `tool_context.state` and `output_key` (`sentinel_assessment`, `relay_communication_plan`, `supplynet_resource_plan`, `rescue_plan`).
5. **Structured Outputs (`output_schema`) with Tools**
   - Enforcing Pydantic `BaseModel` schemas (`IntelligenceAssessment`, `CommunicationPlan`, `ResourcePlan`, `RescuePlan` in `schemas/`) alongside `tools=[...]`.
6. **Agent Lifecycle Callbacks**
   - Using `before_agent_callback` and `after_agent_callback` with `CallbackContext` in `agents/sentinal/agent.py`.
7. **Programmatic Execution (`Runner` & `InMemorySessionService`)**
   - Creating sessions, sending `google.genai.types.Content`, iterating async events with `runner.run_async(...)`, filtering `event.is_final_response()`, identifying authors (`event.author`), and inspecting `session.state` (`main.py`).
8. **ADK CLI Basics**
   - Structuring an agent folder (`agent.py` exposing `root_agent` + `.env`) compatible with `adk run` / `adk web` (evidenced by `.adk/session.db`).

---

## Part 2: What's Left to Learn in Google ADK

Here are the remaining ADK capabilities (grouped from next steps to advanced/production topics):

### A. Agent Patterns & Routing (Next Step)
- **`LoopAgent` + `exit_loop`:** Iterative refinement (e.g., a Critic/Verifier agent checking a RescuePlan and looping until quality rules pass or `max_iterations` is reached).
- **Dynamic Delegation (`transfer_to_agent`):** Giving a parent `Agent` `sub_agents` so the LLM decides at runtime which specialist to route to (and controlling handoffs with `disallow_transfer_to_parent` / `disallow_transfer_to_peers`).
- **`AgentTool`:** Wrapping a sub-agent as a callable tool so the coordinator gets the sub-agent's output back and stays in control (instead of transferring the conversation).
- **Custom `BaseAgent`:** Subclassing `BaseAgent` and overriding `_run_async_impl` for deterministic Python routing, branching, or custom event emission.
- **Graph Workflows (`google.adk.workflow`):** Using `Workflow`, `Node`, `FunctionNode`, `Edge`, and `JoinNode` (note: in ADK 2.15.0, `ParallelAgent` emits a deprecation notice pointing toward `Workflow` for newer graph-style pipelines).

### B. State Scopes, Context & Dynamic Instructions
- **State Key Prefixes:**
  - Unprefixed (`incident`): scoped to the current session.
  - `user:` (e.g. `user:preferred_unit`): persists across sessions for the same `user_id`.
  - `app:` (e.g. `app:sop_version`): shared across all users and sessions of the app.
  - `temp:` (e.g. `temp:scratch`): discarded after the current invocation.
- **Instruction State Templating:** Injecting state directly into instructions (e.g., `{sentinel_assessment}` or `{incident?}` for optional keys) instead of always needing a `get_*` tool call.
- **Dynamic `InstructionProvider`:** Passing a Python callable `(ReadonlyContext) -> str` as `instruction` to build prompts dynamically from state.
- **State Validation (`state_schema`) & Context Caching (`context_cache_config`):** Enforcing schema checks on session state and caching large static prompts/documents.

### C. Callbacks, Guardrails & Plugins
- **Model & Tool Callbacks:**
  - `before_model_callback` / `after_model_callback` (inspect/modify LLM requests, enforce safety guardrails, or short-circuit responses).
  - `before_tool_callback` / `after_tool_callback` (validate tool arguments, block unauthorized actions, log/mask tool outputs, or mock tools in tests).
- **Plugins (`BasePlugin` / `PluginManager`):** Writing reusable cross-cutting hooks (`google.adk.plugins`) applied globally across all agents in an `App` or `Runner`.

### D. Advanced Tools & Human-in-the-Loop
- **Human-in-the-Loop (`LongRunningFunctionTool`, `tool_confirmation`, `get_user_choice`, `request_input`):** Pausing execution so a human operator can approve a rescue/dispatch recommendation before proceeding (a natural fit for AEGIS).
- **MCP Integration (`MCPToolset` / `McpToolset`):** Connecting agents to external tools via the Model Context Protocol.
- **Built-in ADK Tools:** `google_search`, `url_context`, `google_maps_grounding`, `load_artifacts`, `load_memory`, `preload_memory`.
- **Example Few-Shot Tooling (`ExampleTool`):** Providing dynamic few-shot examples in prompts.

### E. Planners & Code Execution
- **Planners (`google.adk.planners`):** `BuiltInPlanner` (configuring Gemini thinking budgets/levels) and `PlanReActPlanner` (explicit `PLANNING` / `ACTION` / `REASONING` / `FINAL_ANSWER` structure).
- **Code Execution (`google.adk.code_executors`):** Letting agents write and run calculation/analysis code (e.g., `UnsafeLocalCodeExecutor` for local prototyping).

### F. Persistence, Long-Term Memory, Artifacts & `App`
- **Persistent Sessions:** Switching from `InMemorySessionService` to `DatabaseSessionService` (SQLite/Postgres) or `VertexAiSessionService`.
- **Long-Term Memory (`google.adk.memory`):** Using `BaseMemoryService` + `load_memory` / `preload_memory` so agents recall information from past incidents across different sessions.
- **Artifacts (`google.adk.artifacts`):** Storing and reading files, PDFs, images, or generated reports via `BaseArtifactService` (`save_artifact` / `load_artifacts`).
- **`App` (`google.adk.apps.app.App`):** Packaging `root_agent` with plugins, resumability, and event compaction/summarization.

### G. Streaming, Live Mode & Production Operations
- **`RunConfig` & Streaming:** Controlling token streaming (`StreamingMode`), `max_llm_calls`, and speech/multimodal settings.
- **Bidirectional Live Streaming:** Real-time audio/text/video interactions using `LiveRequestQueue` and `runner.run_live(...)`.
- **Evaluation (`google.adk.evaluation` / `adk eval` / `adk test`):** Writing `.evalset.json` / `.test.json` cases to assert tool-call trajectories and response quality via `AgentEvaluator`.
- **Observability (`adk telemetry`):** Inspecting OpenTelemetry traces for multi-agent latency, token usage, and tool calls.
- **Serving & A2A (`adk web`, `adk api_server`, `adk deploy`, `google.adk.a2a`):** Exposing agents over FastAPI, deploying to Cloud Run / Agent Engine, and connecting remote agents using the Agent-to-Agent (`a2a`) protocol and `adk generate_agent_card`.

---

## Part 3: Your Google ADK Learning Checklist

Check off items as you practice them. Items marked `[x]` are already demonstrated in AEGIS!

### Level 1 — Foundations (Completed in AEGIS)
- [x] Create single-purpose LLM agents with `Agent` (`name`, `model`, `description`, `instruction`)
- [x] Build custom Python tools and access session state via `ToolContext`
- [x] Enforce structured JSON outputs with Pydantic `output_schema`
- [x] Share outputs across agents with `output_key`
- [x] Orchestrate pipelines with `SequentialAgent` and `ParallelAgent`
- [x] Add `before_agent_callback` / `after_agent_callback` with `CallbackContext`
- [x] Run agents programmatically with `Runner` + `InMemorySessionService` + `run_async`

### Level 2 — Core Fluency (Recommended Next)
- [ ] Run AEGIS using `adk web` and `adk run` to inspect events, state, and traces visually in the Dev UI
- [ ] Inject state variables directly into agent `instruction` strings using `{sentinel_assessment}` / `{incident?}` templating
- [ ] Practice state scopes (`app:`, `user:`, `temp:`) and understand when each persists or resets
- [ ] Add `before_model_callback` and `before_tool_callback` to enforce a deterministic guardrail in Python (e.g., blocking `record_incident_action` if no incident exists or logging all tool arguments)
- [ ] Build a `LoopAgent` with `exit_loop` (e.g., a Critic agent that checks `RescuePlan` against SENTINEL's verified facts and loops up to 2 times if unsupported claims appear)
- [ ] Experiment with LLM-driven routing (`Agent` with `sub_agents` and `transfer_to_agent`) vs `AgentTool`

### Level 3 — Intermediate Capabilities
- [ ] Switch `InMemorySessionService` to `DatabaseSessionService` (SQLite) and resume an existing session across separate script runs
- [ ] Implement a Human-in-the-Loop confirmation step (`tool_confirmation` / `LongRunningFunctionTool`) before an operational action is approved
- [ ] Connect an external tool server using `MCPToolset`
- [ ] Save and load a generated report file (e.g., Markdown/JSON incident brief) using `BaseArtifactService` and `load_artifacts`
- [ ] Write a custom `BaseAgent` subclass (`_run_async_impl`) for deterministic control flow
- [ ] Try `BuiltInPlanner` (thinking config) or `PlanReActPlanner` on a reasoning-heavy task

### Level 4 — Production & Engineering Rigor
- [ ] Create an evaluation dataset and run `adk eval` / `AgentEvaluator` to test SENTINEL's tool call order and assessment quality automatically
- [ ] Add a `BasePlugin` wrapped inside an `App` (`google.adk.apps.app.App`) for centralized logging/metrics across all agents
- [ ] Use `BaseMemoryService` (`load_memory` / `preload_memory`) so agents recall prior historical incidents across sessions
- [ ] Inspect OpenTelemetry traces (`adk telemetry`) and configure `RunConfig` (`max_llm_calls`, streaming)
- [ ] Serve your agent with `adk api_server` and test calling it over HTTP
- [ ] Explore `Workflow` (`google.adk.workflow`) and Agent-to-Agent (`google.adk.a2a` + `adk generate_agent_card`)

---

## Suggested Hands-On Mini-Exercises Using AEGIS

If you want to learn by extending this exact project instead of starting from scratch, try these 4 upgrades in order:

1. **Exercise 1 (Callbacks + Guardrails):** Add a `before_tool_callback` on `rescue` that prints every tool call and rejects `record_incident_action` if `agent_name != "rescue"`.
2. **Exercise 2 (Instruction Templating):** Pass `{sentinel_assessment}` directly in `RELAY`'s `instruction` and compare that against calling `get_sentinel_assessment()`.
3. **Exercise 3 (`LoopAgent` Quality Gate):** Add a `verifier` agent after `response_analysis` inside a `LoopAgent(max_iterations=2)` that checks whether `rescue_plan` or `supplynet_resource_plan` contradicts `sentinel_assessment`, calling `exit_loop` when valid.
4. **Exercise 4 (`adk eval`):** Create a small eval set with 2–3 emergency reports (including conflicting claims and missing info) and run `adk eval` to verify SENTINEL always calls `initialize_incident` → `update_incident_status` → `record_incident_action`.
