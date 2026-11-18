import asyncio
import json
import os
from dotenv import load_dotenv
from livekit import api

# Load environment variables
env_path = os.path.join(os.path.dirname(__file__), ".env")
if not os.path.exists(env_path):
    raise FileNotFoundError(f".env file not found at {env_path}")
load_dotenv(dotenv_path=env_path)

async def dispatch_confirm_job():
    # Initialize LiveKit API client
    livekit_api = api.LiveKitAPI(
        url=os.getenv("LIVEKIT_URL"),
        api_key=os.getenv("LIVEKIT_API_KEY"),
        api_secret=os.getenv("LIVEKIT_API_SECRET")
    )
    try:
        # Dispatch a job to the confirm-agent
        dispatch = await livekit_api.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name="confirm-agent",
                room="confirm-call-room",
                metadata=json.dumps({
                    "phone_number": "+17372105716",  # Replace with target number (should match dummy DB)
                    "transfer_to": "+17542875087"     # Replace with valid transfer number
                })
            )
        )
        print("Confirm agent job dispatched successfully:", dispatch)
        
        # Optionally, list dispatches to verify
        dispatches = await livekit_api.agent_dispatch.list_dispatch(room_name="confirm-call-room")
        print(f"There are {len(dispatches)} dispatches in confirm-call-room")
    except Exception as e:
        print(f"Error dispatching confirm job: {e}")
    finally:
        await livekit_api.aclose()

if __name__ == "__main__":
    asyncio.run(dispatch_confirm_job())