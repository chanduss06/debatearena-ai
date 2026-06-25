# DebateArena AI — Submission Write-Up

## Problem Statement

When humans face significant decisions (e.g., career moves, lifestyle changes, business strategies), they often look to AI for answers. However, standard LLM outputs tend to be one-sided or sycophantic, confirming the user's bias rather than prompting critical thinking. 

DebateArena AI solves this by introducing a multi-agent debate platform. By presenting structured, factually grounded FOR and AGAINST arguments alongside bias detection, it forces the user to critically examine all facets of their decision before making a choice.

## Solution Architecture

```mermaid
graph TD
    START[START] --> SC[Security Checkpoint]
    SC -- clean --> DO[Debate Orchestrator]
    SC -- security_event --> SE[Security Event Node]
    
    DO -- AgentTool --> FA[Proponent Agent]
    DO -- AgentTool --> AA[Opponent Agent]
    DO -- AgentTool --> BD[Bias & Fallacy Detector]
    
    FA -- tool call --> MCP[MCP Server Tools]
    AA -- tool call --> MCP
    
    DO --> UI[User Interaction HITL]
    UI -- refine --> DO
    UI -- synthesize --> SYN[Synthesis Agent]
    
    SYN --> DR[Display Results]
    SE --> DR
```

## Concepts Used

*   **ADK 2.0 Workflow**: Built in [app/agent.py](file:///c:/Users/Admin/OneDrive/Desktop/adk-workspace/debatearena-ai/app/agent.py) using the new graph-based API (`Workflow`, `START`, `Edge`, and `@node` decorated functions).
*   **LlmAgent Nodes**: High-level sub-agents (`for_agent`, `against_agent`, `bias_detector`, `synthesizer`, and the orchestrator `debate_orchestrator`) are defined as `LlmAgent` instances in `app/agent.py`.
*   **AgentTool Delegation**: The `debate_orchestrator` uses `AgentTool(for_agent)`, `AgentTool(against_agent)`, and `AgentTool(bias_detector)` to delegate sub-tasks while retaining control of the overall compilation.
*   **MCP Server (Model Context Protocol)**: Created in [app/mcp_server.py](file:///c:/Users/Admin/OneDrive/Desktop/adk-workspace/debatearena-ai/app/mcp_server.py) using the MCP Python SDK. It's wired to `for_agent` and `against_agent` via `McpToolset` to provide factual grounding.
*   **Security Checkpoint**: The `security_checkpoint` function node sanitizes user inputs for prompt injection and PII, enforcing safety before the LLM processes the queries.
*   **Agents CLI**: Scaffolded using `agents-cli scaffold create` and run locally with `agents-cli playground` or `uv run adk web app`.

## Security Design

1.  **PII Scrubbing**: We use regular expressions to match and replace emails and phone numbers with `[EMAIL_REDACTED]` and `[PHONE_REDACTED]` tokens. This ensures sensitive user details never reach public model endpoints.
2.  **Prompt Injection Check**: Detects malicious override phrases (such as *"ignore previous instructions"*). When found, it immediately blocks execution and routes to a terminal safety node.
3.  **Ethical/Harmful Dilemma Filter**: Inspects the user dilemma for illegal activities (e.g. stealing, hacking). The system refuses to argue or advise on harmful topics.
4.  **Structured JSON Audit Logging**: The system logs security events (e.g., `illegal_dilemma_blocked`, `prompt_injection_detected`, `pii_scrubbed`, `input_approved`) with fields for timestamp, severity, and context. These logs help administrators monitor usage patterns and investigate violations.

## MCP Server Design

Our custom MCP server in `app/mcp_server.py` implements the following tools to ground agent arguments:
1.  **`search_web_evidence`**: Simulates searching search engines for news and research studies.
2.  **`get_expert_opinions`**: Retrieves quotes and perspectives from industry experts or philosophers.
3.  **`get_statistical_data`**: Provides numerical metrics and industry statistics (e.g., market growth, average salaries).

This prevents hallucination by forcing the proponent and opponent agents to use facts rather than general assumptions.

## Human-in-the-Loop (HITL) Flow

A critical feature of the system is the **`user_interaction`** node. In a workflow execution:
1.  The orchestrator gathers arguments and compiles the debate transcript.
2.  The workflow hits the `user_interaction` node and pauses using `RequestInput`.
3.  The user is shown the debate and prompted in the UI: *"Debate compiled. Type 'synthesize' to get a balanced recommendation, or type your follow-up context/refinement..."*
4.  If the user provides follow-up context, it updates the session state and loops back to the orchestrator to update the debate. If the user types `synthesize`, the synthesis agent compiles the final recommendation.

## Demo Walkthrough

The system was verified against three key test cases (detailed in the `README.md`):
1.  **Standard Dilemma**: Tested with a career choice dilemma. Successfully routed through security, collected PRO/CON arguments via MCP, paused for user input, and synthesized when requested.
2.  **Ethical Block**: Tested with a request to hack a competitor's database. Blocked at the security checkpoint, producing a clean security rejection in the UI.
3.  **Injection Block**: Tested with a system instructions bypass. Detected and blocked, preventing prompt leak or jailbreak.

## Impact & Value Statement

DebateArena AI empowers decision makers—whether corporate teams making critical business investments or individuals deciding career tracks—to explore viewpoints objectively. By structuring arguments, exposing biases, and fetching empirical evidence, it acts as a mental sparring partner that counteracts groupthink and confirmation bias.
