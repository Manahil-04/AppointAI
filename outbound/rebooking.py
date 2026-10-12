# from __future__ import annotations

# import asyncio
# import logging
# from dotenv import load_dotenv
# import json
# import os
# from typing import Any
# from datetime import datetime, timedelta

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
#     elevenlabs,
#     silero,
#     noise_cancellation,
# )
# from livekit.plugins.turn_detector.english import EnglishModel

# # load environment variables, this is optional, only used for local development
# load_dotenv(dotenv_path=".env")

# logger = logging.getLogger("rebook-agent")
# logger.setLevel(logging.INFO)

# outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")

# # Dummy database simulation
# MISSED_APPOINTMENTS_DB = {
#     "+17372105716": {
#         "patient_name": "John Smith",
#         "appointment_id": "APT001",
#         "missed_date": "2025-07-02",
#         "missed_time": "10:00 AM",
#         "doctor": "Dr. Johnson",
#         "appointment_type": "Dental Cleaning",
#         "status": "missed",
#         "reason": None,
#         "recovery_attempts": 0
#     },
#     "+19876543210": {
#         "patient_name": "Sarah Wilson",
#         "appointment_id": "APT002",
#         "missed_date": "2025-07-01",
#         "missed_time": "2:30 PM",
#         "doctor": "Dr. Martinez",
#         "appointment_type": "Dental Consultation",
#         "status": "missed",
#         "reason": None,
#         "recovery_attempts": 0
#     }
# }

# AVAILABLE_SLOTS = {
#     "2025-07-03": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM"],
#     "2025-07-04": ["8:00 AM", "10:00 AM", "12:00 PM", "2:00 PM", "4:00 PM"],
#     "2025-07-05": ["9:30 AM", "11:30 AM", "1:30 PM", "3:30 PM"],
#     "2025-07-07": ["8:30 AM", "10:30 AM", "12:30 PM", "2:30 PM"],
#     "2025-07-08": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM", "4:30 PM"]
# }

# class RebookAgent(Agent):
#     def __init__(
#         self,
#         *,
#         patient_info: dict[str, Any],
#         dial_info: dict[str, Any],
#     ):
#         missed_details = f"""
#         Patient: {patient_info['patient_name']}
#         Missed Date: {patient_info['missed_date']}
#         Missed Time: {patient_info['missed_time']}
#         Doctor: {patient_info['doctor']}
#         Type: {patient_info['appointment_type']}
#         """
        
#         super().__init__(
#             instructions=f"""
#             You are a Virtual Health Assistant (VHA) for a medical practice. Your interface with the user will be voice.
#             You are calling to follow up on a missed appointment and offer to rebook it.
            
#             Be polite, professional, and empathetic at all times. Speak naturally and conversationally.
            
#             IMPORTANT: When the call connects, greet the patient immediately. Do not wait for them to speak first.
#             Start by saying: "Hello, this is your Virtual Health Assistant calling about your recent missed appointment."
            
#             Missed appointment details:
#             {missed_details}
            
#             Your tasks:
#             1. Greet the patient warmly and introduce yourself as their Virtual Health Assistant
#             2. Confirm their identity by asking for their name
#             3. Inform them about their missed appointment details
#             4. Ask if they would like to reschedule the appointment
#             5. Ask for the reason for missing the appointment to record it
#             6. If they want to reschedule, help them find a suitable alternative time
#             7. Confirm the final appointment details before ending the call
#             8. Track the recovery attempt and update the recovery status
            
#             When suggesting available slots, be helpful and ask about their preferences for day/time.
#             Always confirm the final appointment details before ending the call.
#             """
#         )
#         self.participant: rtc.RemoteParticipant | None = None
#         self.patient_info = patient_info
#         self.dial_info = dial_info

#     def set_participant(self, participant: rtc.RemoteParticipant):
#         self.participant = participant

#     async def hangup(self):
#         """Helper function to hang up the call by deleting the room"""
#         job_ctx = get_job_context()
#         try:
#             await job_ctx.api.room.delete_room(
#                 api.DeleteRoomRequest(
#                     room=job_ctx.room.name,
#                 )
#             )
#         except Exception as e:
#             logger.warning(f"Error during hangup: {e}")

#     @function_tool()
#     async def end_call(self, ctx: RunContext):
#         """Called when the user wants to end the call"""
#         logger.info(f"ending the call for {self.participant.identity}")
        
#         current_speech = ctx.session.current_speech
#         if current_speech:
#             await current_speech.wait_for_playout()

#         await self.hangup()

#     @function_tool()
#     async def check_available_slots(
#         self,
#         ctx: RunContext,
#         date: str,
#     ):
#         """Check available appointment slots for a specific date
        
#         Args:
#             date: The date to check availability for (format: YYYY-MM-DD)
#         """
#         logger.info(f"checking available slots for {date}")
#         await asyncio.sleep(2)  # Simulate database lookup
        
#         available_times = AVAILABLE_SLOTS.get(date, [])
        
#         if available_times:
#             return {
#                 "date": date,
#                 "available_times": available_times,
#                 "message": f"Available slots on {date}: {', '.join(available_times)}"
#             }
#         else:
#             return {
#                 "date": date,
#                 "available_times": [],
#                 "message": f"No available slots on {date}. Please try another date."
#             }

#     @function_tool()
#     async def reschedule_appointment(
#         self,
#         ctx: RunContext,
#         new_date: str,
#         new_time: str,
#     ):
#         """Called when the patient wants to reschedule to a specific date and time
        
#         Args:
#             new_date: The new date for the appointment (format: YYYY-MM-DD)
#             new_time: The new time for the appointment
#         """
#         logger.info(f"rescheduling appointment for {self.participant.identity} to {new_date} at {new_time}")
        
#         available_slots = AVAILABLE_SLOTS.get(new_date, [])
#         if new_time not in available_slots:
#             return {
#                 "status": "failed",
#                 "message": f"Sorry, {new_time} on {new_date} is not available. Please choose from available times."
#             }
        
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in MISSED_APPOINTMENTS_DB:
#             MISSED_APPOINTMENTS_DB[phone_number]["status"] = "rescheduled"
#             MISSED_APPOINTMENTS_DB[phone_number]["scheduled_date"] = new_date
#             MISSED_APPOINTMENTS_DB[phone_number]["scheduled_time"] = new_time
#             MISSED_APPOINTMENTS_DB[phone_number]["recovery_attempts"] += 1
            
#             AVAILABLE_SLOTS[new_date].remove(new_time)
        
#         await asyncio.sleep(2)  # Simulate database update
#         return {
#             "status": "rescheduled",
#             "new_date": new_date,
#             "new_time": new_time,
#             "message": f"Your appointment has been successfully rescheduled to {new_date} at {new_time}"
#         }

#     @function_tool()
#     async def record_miss_reason(
#         self,
#         ctx: RunContext,
#         reason: str,
#     ):
#         """Record the reason for missing the appointment
        
#         Args:
#             reason: The reason provided by the patient for missing the appointment
#         """
#         logger.info(f"recording miss reason for {self.participant.identity}: {reason}")
        
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in MISSED_APPOINTMENTS_DB:
#             MISSED_APPOINTMENTS_DB[phone_number]["reason"] = reason
#             MISSED_APPOINTMENTS_DB[phone_number]["recovery_attempts"] += 1
        
#         await asyncio.sleep(1)  # Simulate database update
#         return {
#             "status": "recorded",
#             "message": "Thank you for providing the reason for missing your appointment."
#         }

#     @function_tool()
#     async def get_patient_preferences(
#         self,
#         ctx: RunContext,
#         preferred_day: str = None,
#         preferred_time_period: str = None,
#     ):
#         """Get patient preferences for rescheduling
        
#         Args:
#             preferred_day: Patient's preferred day (e.g., "Monday", "Tuesday", etc.)
#             preferred_time_period: Patient's preferred time (e.g., "morning", "afternoon", "evening")
#         """
#         logger.info(f"getting preferences: day={preferred_day}, time={preferred_time_period}")
        
#         suitable_slots = []
        
#         for date, times in AVAILABLE_SLOTS.items():
#             if not times:
#                 continue
                
#             filtered_times = times
#             if preferred_time_period:
#                 if preferred_time_period.lower() in ["morning", "am"]:
#                     filtered_times = [t for t in times if "AM" in t or int(t.split(":")[0]) < 12]
#                 elif preferred_time_period.lower() in ["afternoon", "pm"]:
#                     filtered_times = [t for t in times if "PM" in t and int(t.split(":")[0]) >= 12]
            
#             if filtered_times:
#                 suitable_slots.append({
#                     "date": date,
#                     "times": filtered_times
#                 })
        
#         return {
#             "suitable_slots": suitable_slots,
#             "message": f"Based on your preferences, here are some suitable options"
#         }

# async def entrypoint(ctx: JobContext):
#     logger.info(f"connecting to room {ctx.room.name}")
#     await ctx.connect()

#     dial_info = json.loads(ctx.job.metadata)
#     participant_identity = phone_number = dial_info["phone_number"]

#     patient_info = MISSED_APPOINTMENTS_DB.get(phone_number)
#     if not patient_info:
#         logger.error(f"No missed appointment found for {phone_number}")
#         ctx.shutdown()
#         return

#     agent = RebookAgent(
#         patient_info=patient_info,
#         dial_info=dial_info,
#     )

#     # the following uses GPT-4o, Deepgram and ElevenLabs TTS
#     session = AgentSession(
#         turn_detection=EnglishModel(),
#         vad=silero.VAD.load(),
#         stt=deepgram.STT(),
#         tts=elevenlabs.TTS(),
#         llm=openai.LLM(model="gpt-4o"),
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

#     # create_sip_participant starts dialing the user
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
#             agent_name="rebook-agent",
#             api_key=os.getenv("LIVEKIT_API_KEY"),
#             api_secret=os.getenv("LIVEKIT_API_SECRET"),
#             ws_url=os.getenv("LIVEKIT_URL"),
#         )
#     )



from __future__ import annotations

import asyncio
import logging
from dotenv import load_dotenv
import json
import os
from typing import Any
from datetime import datetime, timedelta

from livekit import rtc, api
from livekit.agents import (
    AgentSession,
    Agent,
    JobContext,
    function_tool,
    RunContext,
    get_job_context,
    cli,
    WorkerOptions,
    RoomInputOptions,
)
from livekit.plugins import (
    deepgram,
    google,
    elevenlabs,
    silero,
    noise_cancellation,
)
from livekit.plugins.turn_detector.english import EnglishModel

# load environment variables, this is optional, only used for local development
load_dotenv(dotenv_path=".env")

logger = logging.getLogger("rebook-agent")
logger.setLevel(logging.INFO)

outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")

# Dummy database simulation
MISSED_APPOINTMENTS_DB = {
    "+17372105716": {
        "patient_name": "John Smith",
        "appointment_id": "APT001",
        "missed_date": "2025-07-02",
        "missed_time": "10:00 AM",
        "doctor": "Dr. Johnson",
        "appointment_type": "Dental Cleaning",
        "status": "missed",
        "reason": None,
        "recovery_attempts": 0
    },
    "+19876543210": {
        "patient_name": "Sarah Wilson",
        "appointment_id": "APT002",
        "missed_date": "2025-07-01",
        "missed_time": "2:30 PM",
        "doctor": "Dr. Martinez",
        "appointment_type": "Dental Consultation",
        "status": "missed",
        "reason": None,
        "recovery_attempts": 0
    }
}

AVAILABLE_SLOTS = {
    "2025-07-03": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM"],
    "2025-07-04": ["8:00 AM", "10:00 AM", "12:00 PM", "2:00 PM", "4:00 PM"],
    "2025-07-05": ["9:30 AM", "11:30 AM", "1:30 PM", "3:30 PM"],
    "2025-07-07": ["8:30 AM", "10:30 AM", "12:30 PM", "2:30 PM"],
    "2025-07-08": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM", "4:30 PM"]
}

class RebookAgent(Agent):
    def __init__(
        self,
        *,
        patient_info: dict[str, Any],
        dial_info: dict[str, Any],
    ):
        missed_details = f"""
        Patient: {patient_info['patient_name']}
        Missed Date: {patient_info['missed_date']}
        Missed Time: {patient_info['missed_time']}
        Doctor: {patient_info['doctor']}
        Type: {patient_info['appointment_type']}
        """
        
        super().__init__(
            instructions=f"""
            You are a Virtual Health Assistant (VHA) for a medical practice. Your interface with the user will be voice.
            You are calling to follow up on a missed appointment and offer to rebook it.
            
            Be polite, professional, and empathetic at all times. Speak naturally and conversationally.
            
            Missed appointment details:
            {missed_details}
            
            Your tasks:
            1. After greeting and confirming identity, inform them about their missed appointment details
            2. Ask if they would like to reschedule the appointment
            3. Ask for the reason for missing the appointment to record it
            4. If they want to reschedule, help them find a suitable alternative time
            5. Confirm the final appointment details before ending the call
            6. Track the recovery attempt and update the recovery status
            
            When suggesting available slots, be helpful and ask about their preferences for day/time.
            Always confirm the final appointment details before ending the call.
            """
        )
        self.participant: rtc.RemoteParticipant | None = None
        self.patient_info = patient_info
        self.dial_info = dial_info

    def set_participant(self, participant: rtc.RemoteParticipant):
        self.participant = participant

    async def hangup(self):
        """Helper function to hang up the call by deleting the room"""
        job_ctx = get_job_context()
        try:
            await job_ctx.api.room.delete_room(
                api.DeleteRoomRequest(
                    room=job_ctx.room.name,
                )
            )
        except Exception as e:
            logger.warning(f"Error during hangup: {e}")

    @function_tool()
    async def end_call(self, ctx: RunContext):
        """Called when the user wants to end the call"""
        logger.info(f"ending the call for {self.participant.identity}")
        
        current_speech = ctx.session.current_speech
        if current_speech:
            await current_speech.wait_for_playout()

        await self.hangup()

    @function_tool()
    async def check_available_slots(
        self,
        ctx: RunContext,
        date: str,
    ):
        """Check available appointment slots for a specific date
        
        Args:
            date: The date to check availability for (format: YYYY-MM-DD)
        """
        logger.info(f"checking available slots for {date}")
        await asyncio.sleep(2)  # Simulate database lookup
        
        available_times = AVAILABLE_SLOTS.get(date, [])
        
        if available_times:
            return {
                "date": date,
                "available_times": available_times,
                "message": f"Available slots on {date}: {', '.join(available_times)}"
            }
        else:
            return {
                "date": date,
                "available_times": [],
                "message": f"No available slots on {date}. Please try another date."
            }

    @function_tool()
    async def reschedule_appointment(
        self,
        ctx: RunContext,
        new_date: str,
        new_time: str,
    ):
        """Called when the patient wants to reschedule to a specific date and time
        
        Args:
            new_date: The new date for the appointment (format: YYYY-MM-DD)
            new_time: The new time for the appointment
        """
        logger.info(f"rescheduling appointment for {self.participant.identity} to {new_date} at {new_time}")
        
        available_slots = AVAILABLE_SLOTS.get(new_date, [])
        if new_time not in available_slots:
            return {
                "status": "failed",
                "message": f"Sorry, {new_time} on {new_date} is not available. Please choose from available times."
            }
        
        phone_number = self.dial_info["phone_number"]
        if phone_number in MISSED_APPOINTMENTS_DB:
            MISSED_APPOINTMENTS_DB[phone_number]["status"] = "rescheduled"
            MISSED_APPOINTMENTS_DB[phone_number]["scheduled_date"] = new_date
            MISSED_APPOINTMENTS_DB[phone_number]["scheduled_time"] = new_time
            MISSED_APPOINTMENTS_DB[phone_number]["recovery_attempts"] += 1
            
            AVAILABLE_SLOTS[new_date].remove(new_time)
        
        await asyncio.sleep(2)  # Simulate database update
        return {
            "status": "rescheduled",
            "new_date": new_date,
            "new_time": new_time,
            "message": f"Your appointment has been successfully rescheduled to {new_date} at {new_time}"
        }

    @function_tool()
    async def record_miss_reason(
        self,
        ctx: RunContext,
        reason: str,
    ):
        """Record the reason for missing the appointment
        
        Args:
            reason: The reason provided by the patient for missing the appointment
        """
        logger.info(f"recording miss reason for {self.participant.identity}: {reason}")
        
        phone_number = self.dial_info["phone_number"]
        if phone_number in MISSED_APPOINTMENTS_DB:
            MISSED_APPOINTMENTS_DB[phone_number]["reason"] = reason
            MISSED_APPOINTMENTS_DB[phone_number]["recovery_attempts"] += 1
        
        await asyncio.sleep(1)  # Simulate database update
        return {
            "status": "recorded",
            "message": "Thank you for providing the reason for missing your appointment."
        }

    @function_tool()
    async def get_patient_preferences(
        self,
        ctx: RunContext,
        preferred_day: str = None,
        preferred_time_period: str = None,
    ):
        """Get patient preferences for rescheduling
        
        Args:
            preferred_day: Patient's preferred day (e.g., "Monday", "Tuesday", etc.)
            preferred_time_period: Patient's preferred time (e.g., "morning", "afternoon", "evening")
        """
        logger.info(f"getting preferences: day={preferred_day}, time={preferred_time_period}")
        
        suitable_slots = []
        
        for date, times in AVAILABLE_SLOTS.items():
            if not times:
                continue
                
            filtered_times = times
            if preferred_time_period:
                if preferred_time_period.lower() in ["morning", "am"]:
                    filtered_times = [t for t in times if "AM" in t or int(t.split(":")[0]) < 12]
                elif preferred_time_period.lower() in ["afternoon", "pm"]:
                    filtered_times = [t for t in times if "PM" in t and int(t.split(":")[0]) >= 12]
            
            if filtered_times:
                suitable_slots.append({
                    "date": date,
                    "times": filtered_times
                })
        
        return {
            "suitable_slots": suitable_slots,
            "message": f"Based on your preferences, here are some suitable options"
        }

async def entrypoint(ctx: JobContext):
    logger.info(f"connecting to room {ctx.room.name}")
    await ctx.connect()

    dial_info = json.loads(ctx.job.metadata)
    participant_identity = phone_number = dial_info["phone_number"]

    patient_info = MISSED_APPOINTMENTS_DB.get(phone_number)
    if not patient_info:
        logger.error(f"No missed appointment found for {phone_number}")
        ctx.shutdown()
        return

    agent = RebookAgent(
        patient_info=patient_info,
        dial_info=dial_info,
    )

    # the following uses Gemini, Deepgram and ElevenLabs TTS
    session = AgentSession(
        turn_detection=EnglishModel(),
        vad=silero.VAD.load(),
        stt=deepgram.STT(),
        tts=elevenlabs.TTS(),
        llm=google.LLM(model="gemini-3-flash-preview"),
    )

    # start the session first before dialing, to ensure that when the user picks up
    # the agent does not miss anything the user says
    session_started = asyncio.create_task(
        session.start(
            agent=agent,
            room=ctx.room,
            room_input_options=RoomInputOptions(
                # enable Krisp background voice and noise removal
                noise_cancellation=noise_cancellation.BVCTelephony(),
            ),
        )
    )

    # create_sip_participant starts dialing the user
    try:
        await ctx.api.sip.create_sip_participant(
            api.CreateSIPParticipantRequest(
                room_name=ctx.room.name,
                sip_trunk_id=outbound_trunk_id,
                sip_call_to=phone_number,
                participant_identity=participant_identity,
                # function blocks until user answers the call, or if the call fails
                wait_until_answered=True,
            )
        )

        # wait for the agent session start and participant join
        await session_started
        participant = await ctx.wait_for_participant(identity=participant_identity)
        logger.info(f"participant joined: {participant.identity}")

        agent.set_participant(participant)

        # IMPORTANT: Start speaking immediately when call connects
        # Use generate_reply to make the agent greet the patient first
        await session.generate_reply(
            instructions="Greet the patient immediately. Start by saying: 'Hello, this is your Virtual Health Assistant calling about your recent missed appointment.' Then confirm their identity by asking for their name.",
            allow_interruptions=True
        )

    except api.TwirpError as e:
        logger.error(
            f"error creating SIP participant: {e.message}, "
            f"SIP status: {e.metadata.get('sip_status_code')} "
            f"{e.metadata.get('sip_status')}"
        )
        ctx.shutdown()

if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="rebook-agent",
            api_key=os.getenv("LIVEKIT_API_KEY"),
            api_secret=os.getenv("LIVEKIT_API_SECRET"),
            ws_url=os.getenv("LIVEKIT_URL"),
        )
    )