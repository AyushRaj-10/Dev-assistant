import asyncio
import importlib.util
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

PROJECT_ROOT = Path(__file__).resolve().parent
PARENT_DIR = PROJECT_ROOT.parent
if str(PARENT_DIR) not in sys.path:
    sys.path.insert(0, str(PARENT_DIR))

try:
    import aegis  # noqa: F401
except ModuleNotFoundError:
    spec = importlib.util.spec_from_file_location(
        "aegis",
        PROJECT_ROOT / "__init__.py",
        submodule_search_locations=[str(PROJECT_ROOT)],
    )
    if spec is not None and spec.loader is not None:
        module = importlib.util.module_from_spec(spec)
        sys.modules["aegis"] = module
        spec.loader.exec_module(module)

load_dotenv(PROJECT_ROOT / ".env")

from aegis.agent import root_agent  # noqa: E402


APP_NAME = "aegis"
USER_ID = "operator_001"


async def main():

    # 1. Create session service
    session_service = InMemorySessionService()

    # 2. Create a session
    session = await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID
    )

    print(f"Session created: {session.id}")

    # 3. Create Runner
    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service
    )

    # 4. Prepare emergency report
    emergency_report = """
    An emergency report has been received.

    Incident ID: INC-001
    Location: Sector 12, North District.

    Report 1:
    A local resident reports that a building
    has collapsed following an explosion.

    Report 2:
    A nearby shopkeeper reports seeing smoke
    but does not confirm a building collapse.

    Report 3:
    An emergency caller claims that approximately
    20 people may be trapped inside.

    No official emergency team has verified
    these reports yet.
    """

    # 5. Convert report into ADK message
    message = types.Content(
        role="user",
        parts=[
            types.Part(text=emergency_report)
        ]
    )

    # 6. Execute AEGIS coordinator (SENTINEL -> RELAY, SUPPLYNET, RESCUE)
    print("\nExecuting AEGIS coordinator (SENTINEL -> RELAY, SUPPLYNET, RESCUE)...\n")

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session.id,
        new_message=message
    ):

        # Print final response from each agent
        if event.is_final_response():
            agent_label = (event.author or "agent").upper()
            print(f"\n========== {agent_label} REPORT ==========\n")

            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        print(part.text)

            print(f"\n{'=' * (len(agent_label) + 29)}\n")

    # 7. Retrieve the updated session
    updated_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session.id
    )

    # 8. Inspect session state
    print("\n========== SESSION STATE ==========\n")

    print("State keys:", list(updated_session.state.keys()))

    print("\nIncident information:")
    print(updated_session.state.get("incident"))

    print("\nSENTINEL assessment:")
    print(updated_session.state.get("sentinel_assessment"))

    print("\nRELAY communication plan:")
    print(updated_session.state.get("relay_communication_plan"))

    print("\nSUPPLYNET resource plan:")
    print(updated_session.state.get("supplynet_resource_plan"))

    print("\nRESCUE plan:")
    print(updated_session.state.get("rescue_plan"))

    print("\n===================================\n")


if __name__ == "__main__":
    asyncio.run(main())
