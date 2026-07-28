import asyncio
import os
import logging
import json
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

# Configure logging to see the JSON logs
logging.basicConfig(level=logging.INFO, format='%(message)s')

# Import the root agent
# We need to add current directory to path if needed, or assume running from root
import sys
sys.path.append(os.path.abspath('.'))
from app.agent import root_agent, STATE_PLOT_DRAFT, STATE_CRITICISM

async def main():
    # 1. Initialize the session service
    session_service = InMemorySessionService()
    app_name = "plot_agent_test"
    user_id = "test_user"

    # 2. Create the Runner
    runner = Runner(
        agent=root_agent,
        app_name=app_name,
        session_service=session_service
    )

    # 3. Create a session
    session = await session_service.create_session(app_name=app_name, user_id=user_id)
    session_id = session.id
    print(f"Session created: {session_id}")

    # Helper function to send message and print response
    async def send_message(text):
        print(f"\n--- User: {text} ---")
        content = genai_types.Content(role="user", parts=[genai_types.Part.from_text(text=text)])
        
        # We need to iterate over events from runner.run_async
        async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
            if event.content:
                print(f"Agent ({event.author}): {event.content.parts[0].text}")
            if event.actions and event.actions.state_delta:
                print(f"State Delta: {event.actions.state_delta}")
            # Check for tool calls
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.function_call:
                        print(f"Tool Call: {part.function_call.name} with args {part.function_call.args}")

    # Simulate conversation
    await send_message("Hi, I want to create a story.")
    await asyncio.sleep(10)
    
    # Simulate user choosing NEW story
    await send_message("I want to write a NEW story.")
    await asyncio.sleep(10)
    
    # Simulate user providing requirements
    await send_message("I want a 1000 word story, 5 chapters, using the Hero's Journey framework. It should be about a lost robot finding a dog.")
    await asyncio.sleep(10)

    # At this point, the pipeline should run: Gen -> Loop -> Approval
    # We can check the state to verify
    updated_session = await session_service.get_session(app_name=app_name, user_id=user_id, session_id=session_id)
    state = updated_session.state
    print("\n--- Final State ---")
    print(f"Plot Draft Length: {len(state.get(STATE_PLOT_DRAFT, ''))}")
    print(f"Criticism: {state.get(STATE_CRITICISM)}")
    
    # Simulate approval
    await send_message("I approve this plot. Please save it as 'The Lost Robot'.")


if __name__ == "__main__":
    # Ensure GEMINI_API_KEY is set
    if "GEMINI_API_KEY" not in os.environ:
        print("ERROR: GEMINI_API_KEY environment variable not set.")
        sys.exit(1)
    
    asyncio.run(main())
