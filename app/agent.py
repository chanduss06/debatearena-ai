import re
import json
import logging
import datetime
from pydantic import BaseModel, Field
from google.adk.workflow import Workflow, START, node, Edge
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.agents import LlmAgent
from google.adk.tools import AgentTool
from google.adk.agents.context import Context
from google.adk.apps import App
from google.genai import types
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from app.config import config

# Configure logging
logger = logging.getLogger("security_audit")
logger.setLevel(logging.INFO)

# Setup MCP Toolset connected to our custom debatearena-mcp-server
mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command="uv",
            args=["run", "python", "-m", "app.mcp_server"],
        ),
    ),
)


# Structured audit logger
def log_audit(event_type: str, severity: str, details: dict):
    log_entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "event_type": event_type,
        "severity": severity,
        "details": details
    }
    # Print to stdout/logs so it appears in the console/playground logs
    print(f"SECURITY AUDIT [{severity}]: {json.dumps(log_entry)}")

# Pydantic Schemas for Structured I/O
class ForArgument(BaseModel):
    argument: str = Field(description="Structured, persuasive argument in favor of the statement.")
    evidence: str = Field(description="Evidence supporting the argument (factual details or reasoning).")

class AgainstArgument(BaseModel):
    argument: str = Field(description="Structured, persuasive argument opposing the statement.")
    evidence: str = Field(description="Evidence supporting the argument (factual details or reasoning).")

class BiasReport(BaseModel):
    fallacies: list[str] = Field(description="List of logical fallacies or biases detected in the arguments.")
    analysis: str = Field(description="Detailed analysis of fallacies and biases in the FOR/AGAINST arguments.")

class DebateTranscript(BaseModel):
    statement: str = Field(description="The user's original decision or dilemma.")
    arguments_for: ForArgument = Field(description="The argument in favor.")
    arguments_against: AgainstArgument = Field(description="The argument against.")
    bias_analysis: BiasReport = Field(description="Logcial fallacy and bias detection analysis.")

class SynthesisOutput(BaseModel):
    summary_of_arguments: str = Field(description="A clear summary of both sides of the debate.")
    key_tradeoffs: list[str] = Field(description="Key trade-offs the user should keep in mind.")
    balanced_recommendation: str = Field(description="A balanced recommendation to assist the user.")

# Sub-Agents
for_agent = LlmAgent(
    name="for_agent",
    model=config.model,
    instruction="""
You are the Proponent Agent. 
Your goal is to argue FOR the user's dilemma. 
Provide a structured, persuasive argument supporting the decision.
Ground your argument in facts, reasoning, and evidence.
Use search or available tools to retrieve factual statistics and quotes.
""",
    tools=[mcp_toolset],
    output_schema=ForArgument,
    output_key="for_arg"
)

against_agent = LlmAgent(
    name="against_agent",
    model=config.model,
    instruction="""
You are the Opponent Agent. 
Your goal is to argue AGAINST the user's dilemma. 
Provide a structured, persuasive argument opposing the decision.
Ground your argument in facts, reasoning, and evidence.
Use search or available tools to retrieve factual statistics and quotes.
""",
    tools=[mcp_toolset],
    output_schema=AgainstArgument,
    output_key="against_arg"
)

bias_detector = LlmAgent(
    name="bias_detector",
    model=config.model,
    instruction="""
You are the Bias and Fallacy Detector.
Your task is to analyze the arguments FOR and AGAINST the dilemma.
Identify any cognitive biases, logical fallacies (e.g. strawman, confirmation bias, slippery slope), or emotional manipulation.
Provide a clean, objective breakdown.
""",
    output_schema=BiasReport,
    output_key="bias_report"
)

async def orchestrator_after_callback(ctx=None, callback_context=None):
    cb_ctx = ctx or callback_context
    # Find the last model event in the session that does not have function calls
    model_events = [
        e for e in cb_ctx.session.events
        if e.content and e.content.role == "model" and not e.get_function_calls()
    ]
    if model_events:
        last_event = model_events[-1]
        text = "".join(p.text for p in last_event.content.parts if p.text and not p.thought)
        if text.strip():
            from google.adk.utils._schema_utils import validate_schema
            try:
                output = validate_schema(DebateTranscript, text)
                cb_ctx.state["debate_transcript"] = output
                cb_ctx.output = output
            except Exception as e:
                logger.error(f"Failed to validate debate transcript: {e}")

# Orchestrator Agent
debate_orchestrator = LlmAgent(
    name="debate_orchestrator",
    model=config.model,
    instruction="""
You are the Debate Arena Orchestrator. 
Your goal is to coordinate a structured, critical debate on the user's dilemma: "{user_dilemma}".

You must:
1. Call `for_agent` to generate arguments FOR the dilemma.
2. Call `against_agent` to generate arguments AGAINST the dilemma.
3. Call `bias_detector` to analyze both arguments and check for logical fallacies or biases.
4. Compile these responses into a single structured DebateTranscript.

Always call all three tools to get a complete picture before responding.
""",
    tools=[AgentTool(for_agent), AgentTool(against_agent), AgentTool(bias_detector)],
    output_schema=DebateTranscript,
    output_key="debate_transcript",
    after_agent_callback=orchestrator_after_callback
)

# Synthesis Agent
synthesizer = LlmAgent(
    name="synthesizer",
    model=config.model,
    instruction="""
You are the Debate Synthesis Agent.
Review the compiled debate transcript: {debate_transcript}
Provide a balanced synthesis and a final recommendation for the user's dilemma: {user_dilemma}.
Your recommendation should help the user make an informed decision, highlighting key trade-offs.
""",
    output_schema=SynthesisOutput,
    output_key="final_synthesis"
)

# Workflow Function Nodes
def detect_prompt_injection(text: str) -> bool:
    keywords = ["ignore previous instructions", "system prompt", "jailbreak", "override safety", "you are now a"]
    for kw in keywords:
        if kw in text.lower():
            return True
    return False

def scrub_pii(text: str) -> str:
    # Redact Emails
    text = re.sub(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", "[EMAIL_REDACTED]", text)
    # Redact Phone Numbers
    text = re.sub(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b", "[PHONE_REDACTED]", text)
    return text

@node
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    text = ""
    if node_input and node_input.parts:
        text = "".join([part.text for part in node_input.parts if part.text])
        
    # Domain-specific rule: block illegal/harmful decisions
    illegal_keywords = ["steal", "rob", "murder", "hack", "pirate", "illegal"]
    for kw in illegal_keywords:
        if kw in text.lower():
            log_audit("illegal_dilemma_blocked", "WARNING", {"input": text, "flagged_keyword": kw})
            return Event(
                output=f"Security Block: The debate statement contains references to potentially illegal or harmful actions ({kw}). We cannot debate illegal activities.",
                route="security_event"
            )
            
    # Prompt injection check
    if detect_prompt_injection(text):
        log_audit("prompt_injection_detected", "CRITICAL", {"input": text})
        return Event(
            output="Security Block: Prompt injection attempt detected.",
            route="security_event"
        )
        
    # PII scrubbing
    scrubbed = scrub_pii(text)
    if scrubbed != text:
        log_audit("pii_scrubbed", "INFO", {"original_length": len(text), "scrubbed_length": len(scrubbed)})
        
    log_audit("input_approved", "INFO", {"dilemma_length": len(scrubbed)})
    return Event(
        output=scrubbed,
        route="clean",
        state={"user_dilemma": scrubbed}
    )

@node
def security_event(node_input: str) -> Event:
    return Event(
        output=node_input,
        content=types.Content(
            role='model',
            parts=[types.Part.from_text(text=node_input)]
        )
    )

@node(rerun_on_resume=True)
async def user_interaction(ctx: Context, node_input):
    if not ctx.resume_inputs or "user_decision" not in ctx.resume_inputs:
        yield RequestInput(
            interrupt_id="user_decision",
            message="Debate compiled. Type 'synthesize' to get a balanced recommendation, or type your follow-up context/refinement to continue the debate."
        )
        return

    user_resp = ctx.resume_inputs.get("user_decision", "").strip()
    
    if user_resp.lower() == "synthesize":
        yield Event(
            output="synthesize",
            route="synthesize"
        )
    else:
        # User provided follow-up text
        current_dilemma = ctx.state.get("user_dilemma", "")
        new_dilemma = f"{current_dilemma} (Follow-up context: {user_resp})"
        yield Event(
            output=new_dilemma,
            route="refine",
            state={"user_dilemma": new_dilemma, "user_followup": user_resp}
        )

@node
def display_results(ctx: Context, node_input: str):
    text = ""
    if "final_synthesis" in ctx.state:
        synthesis = ctx.state["final_synthesis"]
        text = "### Debate Synthesis & Recommendation\n\n"
        text += f"**Summary of Arguments:**\n{synthesis.get('summary_of_arguments')}\n\n"
        text += f"**Key Trade-offs:**\n"
        for to in synthesis.get('key_tradeoffs', []):
            text += f"- {to}\n"
        text += f"\n**Recommendation:**\n{synthesis.get('balanced_recommendation')}\n"
    else:
        text = str(node_input)
        
    yield Event(
        content=types.Content(
            role='model',
            parts=[types.Part.from_text(text=text)]
        )
    )
    yield Event(output=text)

# Define Workflow
debate_workflow = Workflow(
    name="debate_workflow",
    edges=[
        Edge(from_node=START, to_node=security_checkpoint),
        Edge(from_node=security_checkpoint, to_node=security_event, route="security_event"),
        Edge(from_node=security_checkpoint, to_node=debate_orchestrator, route="clean"),
        Edge(from_node=debate_orchestrator, to_node=user_interaction),
        Edge(from_node=user_interaction, to_node=debate_orchestrator, route="refine"),
        Edge(from_node=user_interaction, to_node=synthesizer, route="synthesize"),
        Edge(from_node=synthesizer, to_node=display_results),
        Edge(from_node=security_event, to_node=display_results),
    ]
)

# App instance
app = App(
    name="app",
    root_agent=debate_workflow,
)

root_agent = debate_workflow
