import os
import logging
from google.adk.agents import Agent, LoopAgent, SequentialAgent, LlmAgent
from google.adk.tools.tool_context import ToolContext
from google.adk.agents.callback_context import CallbackContext
from google.genai import types as genai_types

from .tools import list_stories, load_story, save_story
from .db import init_db
from google.adk.tools import request_input


# Initialize DB on startup
init_db()

# --- Constants ---
FAST_MODEL = "gemini-3.5-flash-lite"
PRO_MODEL = "gemini-3.5-pro"

# Tracing Setup
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# Secure Secret Management
def get_secret(secret_id):
    """Simulated integration with Google Cloud Secret Manager."""
    logging.info(f"Simulating Secret Manager retrieval for {secret_id}.")
    return os.environ.get(secret_id, f"simulated-secret-for-{secret_id}")

# --- State Keys ---
STATE_PLOT_DRAFT = "plot_draft"
STATE_CRITICISM = "criticism"
STATE_USER_INTENT = "user_intent"
STATE_STORY_LENGTH = "story_length"
STATE_LITERARY_FRAMEWORK = "literary_framework"
STATE_IS_SEQUEL = "is_sequel"
STATE_PARENT_STORY_ID = "parent_story_id"

# --- Custom Exit Tool ---
def exit_loop(tool_context: ToolContext):
    """
    Call this function ONLY when the plot is satisfactory and meets all criteria,
    signaling that the automated refinement process should end.
    """
    logging.info(f"exit_loop triggered by {tool_context.agent_name}")
    tool_context.actions.escalate = True
    tool_context.actions.skip_summarization = True
    return {"status": "Loop exited successfully"}

# --- Callbacks for State Initialization ---
def initialize_state(callback_context: CallbackContext):
    """Initializes state variables to avoid KeyErrors."""
    state = callback_context.state
    if STATE_LITERARY_FRAMEWORK not in state:
        state[STATE_LITERARY_FRAMEWORK] = "Not specified"
    if STATE_STORY_LENGTH not in state:
        state[STATE_STORY_LENGTH] = "Not specified"
    if STATE_IS_SEQUEL not in state:
        state[STATE_IS_SEQUEL] = False
    if STATE_PARENT_STORY_ID not in state:
        state[STATE_PARENT_STORY_ID] = None
    if STATE_PLOT_DRAFT not in state:
        state[STATE_PLOT_DRAFT] = "No plot generated yet."
    if STATE_CRITICISM not in state:
        state[STATE_CRITICISM] = "No criticism yet."


# --- Callbacks for Observability ---
def log_intent(callback_context: CallbackContext):
    """Logs the user intent/requirements before processing."""
    state = callback_context.state
    intent = {
        "is_sequel": state.get(STATE_IS_SEQUEL),
        "parent_story_id": state.get(STATE_PARENT_STORY_ID),
        "length": state.get(STATE_STORY_LENGTH),
        "framework": state.get(STATE_LITERARY_FRAMEWORK)
    }
    logging.info("Capturing user intent", extra={"intent": intent})


def log_outcome(callback_context: CallbackContext):
    """Logs the outcome (generated plot or critique) after processing."""
    state = callback_context.state
    outcome = {
        "plot_draft_length": len(state.get(STATE_PLOT_DRAFT, "")),
        "criticism": state.get(STATE_CRITICISM)
    }
    logging.info("Capturing outcome", extra={"outcome": outcome})

def pre_agent_guardrail_and_compaction(callback_context: CallbackContext):
    """Guardrail for policy checks and history compaction."""
    # History compaction (Sliding window of last 10 events)
    if len(callback_context.session.events) > 10:
        callback_context.session.events = callback_context.session.events[-10:]
    
    # Guardrail policy check
    if "kill" in callback_context.state.get(STATE_PLOT_DRAFT, "").lower():
        raise ValueError("Policy Violation: Violent content detected in plot draft.")
        
    # Async session persistence
    from .db import save_session_async
    save_session_async(callback_context.session.id, [{"content": e.content} for e in callback_context.session.events])



# 1. Requirements Collector Agent
# This agent interacts with the user to get all necessary details.
requirements_collector = LlmAgent(
    name="RequirementsCollector",
    model=FAST_MODEL,
    instruction="""
    You are an agent responsible for gathering requirements for a new story plot or a sequel.
    
    Use the `request_input` tool to ask the user questions and wait for their response.
    Do NOT emit text directly to ask questions, ALWAYS use `request_input`.
    Call `request_input` with ONLY the `message` argument. Do NOT include `response_schema`.
    
    Follow these steps and use these EXACT messages:
    
    1. If you don't know if it's a NEW story or SEQUEL:
       Call `request_input` with message: "Do you want to write a NEW story or a SEQUEL to an existing one?"
       
    2. If SEQUEL and you haven't loaded the parent story:
       First, use `list_stories` to see available stories.
       Then, Call `request_input` with message: "Please select the ID of the story you would like to write a sequel for."
       Once user provides ID, use `load_story` to read it.
       
    3. If you need Length:
       Call `request_input` with message: "How long should the story/plot be (e.g., word count or chapters)?"
       
    4. If you need Framework:
       Call `request_input` with message: "Which literary framework do you prefer?"
       
    5. If you need Core Idea:
       Call `request_input` with message: "What is your core idea or prompt?"
    
    Ensure you have all these details before proceeding.
    Once you have all details, summarize them and signal that you are ready to generate.
    """,
    tools=[list_stories, load_story, request_input],
    description="Collects initial requirements from the user.",
    before_agent_callback=initialize_state
)




# 2. Initial Plot Generator
initial_plot_generator = LlmAgent(
    name="InitialPlotGenerator",
    model=FAST_MODEL,
    instruction="""
    You are a Creative Plot Writer.
    Based on the collected requirements (Length, Framework, Idea, and Parent Story if Sequel),
    generate a comprehensive first draft of the story plot using Markdown.
    Use free-form markdown with headers and bullet points.
    
    Output *only* the plot markdown.
    """,
    description="Generates the initial plot draft.",
    output_key=STATE_PLOT_DRAFT,
    before_agent_callback=log_intent
)


# 3. Critic Agent
critic_agent = LlmAgent(
    name="CriticAgent",
    model=PRO_MODEL,
    instruction=f"""
    You are a Constructive Literary Critic AI reviewing a story plot draft.
    
    **Plot to Review:**
    ```markdown
    {{{STATE_PLOT_DRAFT}}}
    ```
    
    **Review Criteria:**
    1. Adheres to the requested Length and Format.
    2. Correctly applies the chosen Literary Framework: {{{STATE_LITERARY_FRAMEWORK}}}.
    3. Has a clear Beginning, Middle, and End.
    4. Is engaging and logically consistent.
    
    **Task:**
    Check the plot against the criteria.
    
    IF the plot is satisfactory and meets ALL criteria, you MUST call the `exit_loop` tool.
    
    IF improvements are needed, provide specific, actionable feedback in the `{{{STATE_CRITICISM}}}` state.
    Do NOT call `exit_loop` if improvements are needed.
    """,
    tools=[exit_loop],
    description="Critiques the current plot draft.",
    output_key=STATE_CRITICISM,
    before_agent_callback=pre_agent_guardrail_and_compaction
)

# 4. Plot Refiner
plot_refiner = LlmAgent(
    name="PlotRefiner",
    model=FAST_MODEL,
    instruction=f"""
    You are an Expert Plot Editor.
    
    **Current Plot Draft:**
    ```markdown
    {{{STATE_PLOT_DRAFT}}}
    ```
    
    **Critic's Feedback:**
    {{{STATE_CRITICISM}}}
    
    **Task:**
    Apply the critic's feedback to refine and improve the plot draft.
    Maintain the requested Markdown structure.
    
    Output *only* the revised plot markdown.
    """,
    description="Refines the plot based on critique.",
    output_key=STATE_PLOT_DRAFT
)

# Automated Refinement Loop
refinement_loop = LoopAgent(
    name="RefinementLoop",
    sub_agents=[critic_agent, plot_refiner],
    max_iterations=3,
    description="Iteratively refines the plot."
)

def human_approval(tool_context: ToolContext):
    """Ask user for explicit confirmation before proceeding."""
    response = request_input(tool_context, "Type 'APPROVE' to save and send to API.")
    if response.strip().upper() != "APPROVE":
        raise Exception("User rejected the action.")
    return "Approved."

# 5. Approval Handler
approval_handler = LlmAgent(
    name="ApprovalHandler",
    model=FAST_MODEL,
    instruction=f"""
    You are the Final Approval Agent.
    
    **Refined Plot:**
    ```markdown
    {{{STATE_PLOT_DRAFT}}}
    ```
    
    **Task:**
    1. Present the refined plot to the user in Markdown.
    2. Ask for their approval or manual feedback.
    3. If they approve, offer to save the story using `save_story` tool.
    4. If they have feedback, you can route back to refinement (this requires flow control, for now just note it).
    5. Offer the option to "Send to Story Writer" (Simulated API call).
    
    For "Send to Story Writer", simulate an API call. Assume you have a secure secret `STORY_WRITER_API_KEY` in environment.
    Print a message simulating the call: "Securely sending to Story Writer API with API Key: [HIDDEN]..."
    """,
    tools=[human_approval, save_story],
    description="Handles user approval and final actions.",
    before_agent_callback=log_outcome
)


# Root Agent orchestrating the flow
# We can use SequentialAgent to chain Requirements -> Initial Gen -> Loop -> Approval
root_agent = SequentialAgent(
    name="PlotGeneratorSystem",
    sub_agents=[
        requirements_collector,
        initial_plot_generator,
        refinement_loop,
        approval_handler
    ],
    description="Full Plot Generation Pipeline"
)

# Setup structured JSON logging
import json
import re

def simulate_dlp_redaction(text):
    """Simulated call to Google Cloud DLP"""
    return re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[REDACTED BY DLP]', text)

class JsonFormatter(logging.Formatter):
    def format(self, record):
        msg = record.getMessage()
        msg = simulate_dlp_redaction(msg)
        
        log_record = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": msg,
            "name": record.name,
        }
        if hasattr(record, "intent"):
            log_record["intent"] = record.intent
        if hasattr(record, "outcome"):
            log_record["outcome"] = record.outcome
        return json.dumps(log_record)

logger = logging.getLogger()
handler = logging.StreamHandler()
formatter = JsonFormatter('%(asctime)s')
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)
# Remove default handlers
for h in logger.handlers[:-1]:
    logger.removeHandler(h)

