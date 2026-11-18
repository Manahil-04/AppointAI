import asyncio
import logging
import os
from dotenv import load_dotenv
from livekit import api
from livekit.protocol.sip import CreateSIPParticipantRequest

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('call_log.txt'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

async def make_outbound_call(phone_number: str):
    livekit_api = None
    try:
        # Verify required environment variables
        required_envs = ['LIVEKIT_URL', 'LIVEKIT_API_KEY', 'LIVEKIT_API_SECRET', 'SIP_OUTBOUND_TRUNK_ID', 'TWILIO_PHONE_NUMBER']
        for env in required_envs:
            if not os.getenv(env):
                raise ValueError(f"Missing environment variable: {env}")

        livekit_api = api.LiveKitAPI(
            url=os.getenv('LIVEKIT_URL'),
            api_key=os.getenv('LIVEKIT_API_KEY'),
            api_secret=os.getenv('LIVEKIT_API_SECRET')
        )

        request = CreateSIPParticipantRequest(
            sip_trunk_id=os.getenv('SIP_OUTBOUND_TRUNK_ID'),
            sip_call_to=phone_number,
            sip_number=os.getenv('TWILIO_PHONE_NUMBER'),
            room_name="outbound-call-room",
            participant_identity="sip-caller",
            participant_name="AI Caller",
            play_dialtone=True,
            wait_until_answered=True
        )   

        logger.info(f"Initiating call to {phone_number} from {os.getenv('TWILIO_PHONE_NUMBER')}")
        participant = await livekit_api.sip.create_sip_participant(request)
        logger.info(f"Call connected successfully: {participant}")

    except Exception as e:
        logger.error(f"Error making call to {phone_number}: {str(e)}")
        raise
    finally:
        if livekit_api:
            await livekit_api.aclose()

if __name__ == "__main__":
    # Replace with a real, reachable number in +E.164 format
    target_number = "+17372105716"  # Example: Replace with real number
    asyncio.run(make_outbound_call(target_number))






# #AI INTEGRATED AGENT

# # import asyncio
# # import logging
# # import os
# # from dotenv import load_dotenv
# # from livekit import api, agents, rtc
# # from livekit.protocol.sip import CreateSIPParticipantRequest
# # from livekit.agents import Agent, AgentSession, RoomInputOptions
# # from livekit.plugins import openai, cartesia, deepgram, noise_cancellation, silero
# # from livekit.plugins.turn_detector.multilingual import MultilingualModel
# # from livekit import AccessToken

# # # Load environment variables
# # load_dotenv()

# # # Configure logging
# # logging.basicConfig(
# #     level=logging.INFO,
# #     format='%(asctime)s - %(levelname)s - %(message)s',
# #     handlers=[
# #         logging.FileHandler('vha_log.txt'),
# #         logging.StreamHandler()
# #     ]
# # )
# # logger = logging.getLogger(__name__)

# # # Mock appointment data for testing
# # MOCK_APPOINTMENTS = {
# #     "user_id": "john_doe",
# #     "pending": [
# #         {"id": 1, "date": "2025-07-01", "time": "10:00 AM", "type": "Check-up", "doctor": "Dr. Smith"},
# #         {"id": 2, "date": "2025-07-15", "time": "2:00 PM", "type": "Follow-up", "doctor": "Dr. Jones"}
# #     ],
# #     "missed": [
# #         {"id": 3, "date": "2025-06-20", "time": "11:00 AM", "type": "Consultation", "doctor": "Dr. Lee"}
# #     ]
# # }

# # # VHA conversation prompt
# # VHA_PROMPT = """
# # You are a Virtual Health Assistant (VHA) for a healthcare provider. Your role is to:
# # 1. Greet the user politely and confirm their identity (e.g., "Hello, this is your Virtual Health Assistant. May I speak with John Doe?").
# # 2. Inform about pending appointments (e.g., "You have a check-up scheduled with Dr. Smith on July 1st at 10:00 AM. Would you like to confirm or reschedule?").
# # 3. Mention any missed appointments and offer to reschedule (e.g., "You missed a consultation with Dr. Lee on June 20th. Would you like to reschedule?").
# # 4. Allow scheduling new appointments (e.g., "Would you like to schedule a new appointment? Please specify a date and time.").
# # 5. Confirm all details before ending the call (e.g., "I’ve confirmed your appointment with Dr. Smith on July 1st at 10:00 AM. Anything else I can help with?").
# # 6. Handle responses like confirm, reschedule, decline, or requests for details. Be polite, clear, and concise.
# # 7. If the user is unavailable or unclear, offer to call back or end politely.
# # Use the following appointment data:
# # Pending: Check-up with Dr. Smith on 2025-07-01 at 10:00 AM, Follow-up with Dr. Jones on 2025-07-15 at 2:00 PM.
# # Missed: Consultation with Dr. Lee on 2025-06-20 at 11:00 AM.
# # """

# # class VHAAgent(Agent):
# #     def __init__(self):
# #         super().__init__(instructions=VHA_PROMPT)

# # async def make_vha_outbound_call(phone_number: str):
# #     livekit_api = None
# #     room = None
# #     try:
# #         # Verify required environment variables
# #         required_envs = [
# #             'LIVEKIT_URL', 'LIVEKIT_API_KEY', 'LIVEKIT_API_SECRET',
# #             'SIP_OUTBOUND_TRUNK_ID', 'TWILIO_PHONE_NUMBER',
# #             'OPENAI_API_KEY', 'CARTESIA_API_KEY', 'DEEPGRAM_API_KEY'
# #         ]
# #         for env in required_envs:
# #             if not os.getenv(env):
# #                 raise ValueError(f"Missing environment variable: {env}")

# #         # Initialize LiveKit API
# #         livekit_api = api.LiveKitAPI(
# #             url=os.getenv('LIVEKIT_URL'),
# #             api_key=os.getenv('LIVEKIT_API_KEY'),
# #             api_secret=os.getenv('LIVEKIT_API_SECRET')
# #         )

# #         # Create SIP participant
# #         request = CreateSIPParticipantRequest(
# #             sip_trunk_id=os.getenv('SIP_OUTBOUND_TRUNK_ID'),
# #             sip_call_to=phone_number,
# #             sip_number=os.getenv('TWILIO_PHONE_NUMBER'),
# #             room_name="vha-call-room",
# #             participant_identity="vha-caller",
# #             participant_name="Virtual Health Assistant",
# #             play_dialtone=True,
# #             wait_until_answered=True,
# #             krisp_enabled=True
# #         )

# #         logger.info(f"Initiating call to {phone_number} from {os.getenv('TWILIO_PHONE_NUMBER')}")
# #         participant = await livekit_api.sip.create_sip_participant(request)
# #         logger.info(f"Call connected: {participant}")

# #         # Generate room token
# #         token = AccessToken(
# #             api_key=os.getenv('LIVEKIT_API_KEY'),
# #             api_secret=os.getenv('LIVEKIT_API_SECRET'),
# #             identity="vha-agent",
# #             name="Virtual Health Assistant",
# #             ttl=3600,
# #             grant={
# #                 "room_join": True,
# #                 "room": "vha-call-room",
# #                 "can_publish": True,
# #                 "can_subscribe": True,
# #                 "can_update_own_metadata": True
# #             }
# #         ).to_jwt()

# #         # Connect to LiveKit room
# #         room = rtc.Room()
# #         await room.connect(
# #             url=os.getenv('LIVEKIT_URL'),
# #             token=token
# #         )
# #         logger.info("Connected to LiveKit room")

# #         # Initialize agent session
# #         session = AgentSession(
# #             stt=deepgram.STT(model="nova-2", language="multi"),
# #             llm=openai.LLM(model="gpt-4o-mini"),
# #             tts=cartesia.TTS(),
# #             vad=silero.VAD.load(),
# #             turn_detection=MultilingualModel(),
# #         )

# #         # Start agent with noise cancellation
# #         await session.start(
# #             room=room,
# #             agent=VHAAgent(),
# #             room_input_options=RoomInputOptions(
# #                 noise_cancellation=noise_cancellation.BVCTelephony(),
# #             ),
# #         )

# #         # Greet the caller
# #         logger.info("Greeting the caller")
# #         await session.generate_reply(
# #             instructions=f"{VHA_PROMPT}\nStart by greeting: 'Hello, this is your Virtual Health Assistant. May I speak with John Doe?'"
# #         )

# #         # Monitor call status
# #         async def monitor_call_status():
# #             async for event in room.events:
# #                 if event.participant_identity == "vha-caller":
# #                     call_status = event.participant_attributes.get("sip.callStatus")
# #                     logger.info(f"Call status update: {call_status}")
# #                     if call_status == "active":
# #                         logger.info("Call is active, VHA is engaging")
# #                     elif not call_status:  # Participant disconnected
# #                         logger.info("Call disconnected, ending session")
# #                         break

# #         # Run status monitor concurrently
# #         status_task = asyncio.create_task(monitor_call_status())

# #         # Keep agent active while room is connected
# #         while room.isconnected():
# #             await asyncio.sleep(1)

# #         # Cancel status task on exit
# #         status_task.cancel()

# #     except Exception as e:
# #         logger.error(f"Error in VHA call to {phone_number}: {str(e)}")
# #         raise
# #     finally:
# #         if room:
# #             await room.disconnect()
# #         if livekit_api:
# #             await livekit_api.aclose()

# # if __name__ == "__main__":
# #     target_number = "+17372105716"  # Replace with real number for actual calls
# #     asyncio.run(make_vha_outbound_call(target_number))





# # add these imports at the top of your file
# from livekit import api
# import json

# # ... any existing code / imports ...

# def entrypoint(ctx: agents.JobContext):
#     await ctx.connect()

#     # If a phone number was provided, then place an outbound call
#     # By having a condition like this, you can use the same agent for inbound/outbound telephony as well as web/mobile/etc.
#     dial_info = json.loads(ctx.job.metadata)
#     phone_number = dial_info["phone_number"]

#     # The participant's identity can be anything you want, but this example uses the phone number itself
#     sip_participant_identity = phone_number
#     if phone_number is not None:
#         # The outbound call will be placed after this method is executed
#         try:
#             await ctx.api.sip.create_sip_participant(api.CreateSIPParticipantRequest(
#                 # This ensures the participant joins the correct room
#                 room_name=ctx.room.name,

#                 # This is the outbound trunk ID to use (i.e. which phone number the call will come from)
#                 # You can get this from LiveKit CLI with `lk sip outbound list`
#                 sip_trunk_id='ST_xxxx',

#                 # The outbound phone number to dial and identity to use
#                 sip_call_to=phone_number,
#                 participant_identity=sip_participant_identity,

#                 # This will wait until the call is answered before returning
#                 wait_until_answered=True,
#             ))

#             print("call picked up successfully")
#         except api.TwirpError as e:
#             print(f"error creating SIP participant: {e.message}, "
#                   f"SIP status: {e.metadata.get('sip_status_code')} "
#                   f"{e.metadata.get('sip_status')}")
#             ctx.shutdown()
    
#     # .. create and start your AgentSession as normal ...

#     # Add this guard to ensure the agent only speaks first in an inbound scenario.
#     # When placing an outbound call, its more customary for the recipient to speak first
#     # The agent will automatically respond after the user's turn has ended.
#     if phone_number is None:
#         await session.generate_reply(
#             instructions="Greet the user and offer your assistance."
#         )

# from __future__ import annotations

# import asyncio
# import logging
# from dotenv import load_dotenv
# import json
# import os
# from typing import Any

# from livekit import rtc, api
# from livekit.agents import (
#     AgentSession,
#     Agent,
#     JobContext,
#     function_tool,
#     RunContext,
#     get_job_context,
#     cli,
#     WorkerOptions,
#     RoomInputOptions,
# )
# from livekit.plugins import (
#     deepgram,
#     openai,
#     cartesia,
#     silero,
#     noise_cancellation,  # noqa: F401
# )
# from livekit.plugins.turn_detector.english import EnglishModel


# # load environment variables, this is optional, only used for local development
# load_dotenv(dotenv_path=".env")
# logger = logging.getLogger("outbound-caller")
# logger.setLevel(logging.INFO)

# outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")


# class OutboundCaller(Agent):
#     def __init__(
#         self,
#         *,
#         name: str,
#         appointment_time: str,
#         dial_info: dict[str, Any],
#     ):
#         super().__init__(
#             instructions=f"""
#             You are a scheduling assistant for a dental practice. Your interface with user will be voice.
#             You will be on a call with a patient who has an upcoming appointment. Your goal is to confirm the appointment details.
#             As a customer service representative, you will be polite and professional at all times. Allow user to end the conversation.

#             When the user would like to be transferred to a human agent, first confirm with them. upon confirmation, use the transfer_call tool.
#             The customer's name is {name}. His appointment is on {appointment_time}.
#             """
#         )
#         # keep reference to the participant for transfers
#         self.participant: rtc.RemoteParticipant | None = None

#         self.dial_info = dial_info

#     def set_participant(self, participant: rtc.RemoteParticipant):
#         self.participant = participant

#     async def hangup(self):
#         """Helper function to hang up the call by deleting the room"""

#         job_ctx = get_job_context()
#         await job_ctx.api.room.delete_room(
#             api.DeleteRoomRequest(
#                 room=job_ctx.room.name,
#             )
#         )

#     @function_tool()
#     async def transfer_call(self, ctx: RunContext):
#         """Transfer the call to a human agent, called after confirming with the user"""

#         transfer_to = self.dial_info["transfer_to"]
#         if not transfer_to:
#             return "cannot transfer call"

#         logger.info(f"transferring call to {transfer_to}")

#         # let the message play fully before transferring
#         await ctx.session.generate_reply(
#             instructions="let the user know you'll be transferring them"
#         )

#         job_ctx = get_job_context()
#         try:
#             await job_ctx.api.sip.transfer_sip_participant(
#                 api.TransferSIPParticipantRequest(
#                     room_name=job_ctx.room.name,
#                     participant_identity=self.participant.identity,
#                     transfer_to=f"tel:{transfer_to}",
#                 )
#             )

#             logger.info(f"transferred call to {transfer_to}")
#         except Exception as e:
#             logger.error(f"error transferring call: {e}")
#             await ctx.session.generate_reply(
#                 instructions="there was an error transferring the call."
#             )
#             await self.hangup()

#     @function_tool()
#     async def end_call(self, ctx: RunContext):
#         """Called when the user wants to end the call"""
#         logger.info(f"ending the call for {self.participant.identity}")

#         # let the agent finish speaking
#         current_speech = ctx.session.current_speech
#         if current_speech:
#             await current_speech.wait_for_playout()

#         await self.hangup()

#     @function_tool()
#     async def look_up_availability(
#         self,
#         ctx: RunContext,
#         date: str,
#     ):
#         """Called when the user asks about alternative appointment availability

#         Args:
#             date: The date of the appointment to check availability for
#         """
#         logger.info(
#             f"looking up availability for {self.participant.identity} on {date}"
#         )
#         await asyncio.sleep(3)
#         return {
#             "available_times": ["1pm", "2pm", "3pm"],
#         }

#     @function_tool()
#     async def confirm_appointment(
#         self,
#         ctx: RunContext,
#         date: str,
#         time: str,
#     ):
#         """Called when the user confirms their appointment on a specific date.
#         Use this tool only when they are certain about the date and time.

#         Args:
#             date: The date of the appointment
#             time: The time of the appointment
#         """
#         logger.info(
#             f"confirming appointment for {self.participant.identity} on {date} at {time}"
#         )
#         return "reservation confirmed"

#     @function_tool()
#     async def detected_answering_machine(self, ctx: RunContext):
#         """Called when the call reaches voicemail. Use this tool AFTER you hear the voicemail greeting"""
#         logger.info(f"detected answering machine for {self.participant.identity}")
#         await self.hangup()


# async def entrypoint(ctx: JobContext):
#     logger.info(f"connecting to room {ctx.room.name}")
#     await ctx.connect()

#     # when dispatching the agent, we'll pass it the approriate info to dial the user
#     # dial_info is a dict with the following keys:
#     # - phone_number: the phone number to dial
#     # - transfer_to: the phone number to transfer the call to when requested
#     dial_info = json.loads(ctx.job.metadata)
#     participant_identity = phone_number = dial_info["phone_number"]

#     # look up the user's phone number and appointment details
#     agent = OutboundCaller(
#         name="Jayden",
#         appointment_time="next Tuesday at 3pm",
#         dial_info=dial_info,
#     )

#     # the following uses GPT-4o, Deepgram and Cartesia
#     session = AgentSession(
#         turn_detection=EnglishModel(),
#         vad=silero.VAD.load(),
#         stt=deepgram.STT(),
#         # you can also use OpenAI's TTS with openai.TTS()
#         tts=cartesia.TTS(),
#         llm=openai.LLM(model="gpt-4o"),
#         # you can also use a speech-to-speech model like OpenAI's Realtime API
#         # llm=openai.realtime.RealtimeModel()
#     )

#     # start the session first before dialing, to ensure that when the user picks up
#     # the agent does not miss anything the user says
#     session_started = asyncio.create_task(
#         session.start(
#             agent=agent,
#             room=ctx.room,
#             room_input_options=RoomInputOptions(
#                 # enable Krisp background voice and noise removal
#                 noise_cancellation=noise_cancellation.BVCTelephony(),
#             ),
#         )
#     )

#     # `create_sip_participant` starts dialing the user
#     try:
#         await ctx.api.sip.create_sip_participant(
#             api.CreateSIPParticipantRequest(
#                 room_name=ctx.room.name,
#                 sip_trunk_id=outbound_trunk_id,
#                 sip_call_to=phone_number,
#                 participant_identity=participant_identity,
#                 # function blocks until user answers the call, or if the call fails
#                 wait_until_answered=True,
#             )
#         )

#         # wait for the agent session start and participant join
#         await session_started
#         participant = await ctx.wait_for_participant(identity=participant_identity)
#         logger.info(f"participant joined: {participant.identity}")

#         agent.set_participant(participant)

#     except api.TwirpError as e:
#         logger.error(
#             f"error creating SIP participant: {e.message}, "
#             f"SIP status: {e.metadata.get('sip_status_code')} "
#             f"{e.metadata.get('sip_status')}"
#         )
#         ctx.shutdown()


# if __name__ == "__main__":
#     cli.run_app(
#         WorkerOptions(
#             entrypoint_fnc=entrypoint,
#             agent_name="outbound-caller",
#         )
#     )