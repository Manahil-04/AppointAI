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
#     noise_cancellation,  # noqa: F401
# )
# from livekit.plugins.turn_detector.english import EnglishModel

# # load environment variables, this is optional, only used for local development
# load_dotenv(dotenv_path=".env")
# # Debug prints to verify environment variables
# print("LIVEKIT_API_KEY:", os.getenv("LIVEKIT_API_KEY"))
# print("LIVEKIT_API_SECRET:", os.getenv("LIVEKIT_API_SECRET"))
# print("LIVEKIT_URL:", os.getenv("LIVEKIT_URL"))
# print("SIP_OUTBOUND_TRUNK_ID:", os.getenv("SIP_OUTBOUND_TRUNK_ID"))

# logger = logging.getLogger("confirm-agent")
# logger.setLevel(logging.INFO)

# outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")

# # Dummy database simulation
# APPOINTMENTS_DB = {
#     "+17372105716": {
#         "patient_name": "John Smith",
#         "appointment_id": "APT001",
#         "scheduled_date": "2025-07-03",
#         "scheduled_time": "10:00 AM",
#         "doctor": "Dr. Johnson",
#         "appointment_type": "Dental Cleaning",
#         "status": "scheduled"
#     },
#     "+19876543210": {
#         "patient_name": "Sarah Wilson",
#         "appointment_id": "APT002", 
#         "scheduled_date": "2025-07-05",
#         "scheduled_time": "2:30 PM",
#         "doctor": "Dr. Martinez",
#         "appointment_type": "Dental Consultation",
#         "status": "scheduled"
#     }
# }

# AVAILABLE_SLOTS = {
#     "2025-07-03": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM"],
#     "2025-07-04": ["8:00 AM", "10:00 AM", "12:00 PM", "2:00 PM", "4:00 PM"],
#     "2025-07-05": ["9:30 AM", "11:30 AM", "1:30 PM", "3:30 PM"],
#     "2025-07-07": ["8:30 AM", "10:30 AM", "12:30 PM", "2:30 PM"],
#     "2025-07-08": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM", "4:30 PM"]
# }

# class ConfirmAgent(Agent):
#     def __init__(
#         self,
#         *,
#         patient_info: dict[str, Any],
#         dial_info: dict[str, Any],
#     ):
#         appointment_details = f"""
#         Patient: {patient_info['patient_name']}
#         Appointment Date: {patient_info['scheduled_date']}
#         Appointment Time: {patient_info['scheduled_time']}
#         Doctor: {patient_info['doctor']}
#         Type: {patient_info['appointment_type']}
#         """
        
#         super().__init__(
#             instructions=f"""
#             You are a Virtual Health Assistant (VHA) for a medical practice. Your interface with the user will be voice.
#             You are calling to confirm an upcoming appointment. Your goal is to either confirm the appointment or help reschedule it.
            
#             Be polite, professional, and empathetic at all times. Speak naturally and conversationally.
            
#             IMPORTANT: When the call connects, greet the patient immediately. Do not wait for them to speak first.
#             Start by saying: "Hello, this is your Virtual Health Assistant calling about your upcoming appointment."
            
#             Current appointment details:
#             {appointment_details}
            
#             Your tasks:
#             1. Greet the patient warmly and introduce yourself as their Virtual Health Assistant
#             2. Confirm their identity by asking for their name
#             3. Remind them of their upcoming appointment details
#             4. Ask if they can confirm this appointment or need to reschedule
#             5. If they want to reschedule, help them find a suitable alternative time
#             6. If they want to cancel, acknowledge and offer to reschedule for a future date
#             7. If they request to speak to a human, confirm and transfer the call
            
#             When suggesting available slots, be helpful and ask about their preferences for day/time.
#             Always confirm the final appointment details before ending the call.
#             """
#         )
#         # keep reference to the participant for transfers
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
#     async def transfer_call(self, ctx: RunContext):
#         """Transfer the call to a human agent, called after confirming with the user"""
#         transfer_to = self.dial_info["transfer_to"]
#         if not transfer_to:
#             return "cannot transfer call"

#         logger.info(f"transferring call to {transfer_to}")

#         # let the message play fully before transferring
#         await ctx.session.generate_reply(
#             instructions="let the user know you'll be transferring them to a human representative"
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
#     async def confirm_appointment(
#         self,
#         ctx: RunContext,
#     ):
#         """Called when the patient confirms their existing appointment"""
#         logger.info(f"confirming existing appointment for {self.participant.identity}")
        
#         # Update appointment status in dummy database
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in APPOINTMENTS_DB:
#             APPOINTMENTS_DB[phone_number]["status"] = "confirmed"
        
#         await asyncio.sleep(1)  # Simulate database update
#         return {
#             "status": "confirmed",
#             "message": "Your appointment has been confirmed successfully"
#         }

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
        
#         # Check if the slot is available
#         available_slots = AVAILABLE_SLOTS.get(new_date, [])
#         if new_time not in available_slots:
#             return {
#                 "status": "failed",
#                 "message": f"Sorry, {new_time} on {new_date} is not available. Please choose from available times."
#             }
        
#         # Update appointment in dummy database
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in APPOINTMENTS_DB:
#             APPOINTMENTS_DB[phone_number]["scheduled_date"] = new_date
#             APPOINTMENTS_DB[phone_number]["scheduled_time"] = new_time
#             APPOINTMENTS_DB[phone_number]["status"] = "rescheduled"
            
#             # Remove the slot from available slots
#             AVAILABLE_SLOTS[new_date].remove(new_time)
        
#         await asyncio.sleep(2)  # Simulate database update
#         return {
#             "status": "rescheduled",
#             "new_date": new_date,
#             "new_time": new_time,
#             "message": f"Your appointment has been successfully rescheduled to {new_date} at {new_time}"
#         }

#     @function_tool()
#     async def cancel_appointment(
#         self,
#         ctx: RunContext,
#     ):
#         """Called when the patient wants to cancel their appointment"""
#         logger.info(f"canceling appointment for {self.participant.identity}")
        
#         # Update appointment status in dummy database
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in APPOINTMENTS_DB:
#             APPOINTMENTS_DB[phone_number]["status"] = "cancelled"
        
#         await asyncio.sleep(1)  # Simulate database update
#         return {
#             "status": "cancelled",
#             "message": "Your appointment has been cancelled. Would you like to schedule a new appointment?"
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
        
#         # Find suitable slots based on preferences
#         suitable_slots = []
        
#         for date, times in AVAILABLE_SLOTS.items():
#             if not times:  # Skip if no available times
#                 continue
                
#             # Filter by time preference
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

#     # when dispatching the agent, we'll pass it the appropriate info to dial the user
#     dial_info = json.loads(ctx.job.metadata)
#     participant_identity = phone_number = dial_info["phone_number"]

#     # look up the patient's appointment details from dummy database
#     patient_info = APPOINTMENTS_DB.get(phone_number)
#     if not patient_info:
#         logger.error(f"No appointment found for {phone_number}")
#         ctx.shutdown()
#         return

#     agent = ConfirmAgent(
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
#             agent_name="confirm-agent",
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
    noise_cancellation,  # noqa: F401
)
from livekit.plugins.turn_detector.english import EnglishModel

# load environment variables, this is optional, only used for local development
load_dotenv(dotenv_path=".env")
# Debug prints to verify environment variables
print("LIVEKIT_API_KEY:", os.getenv("LIVEKIT_API_KEY"))
print("LIVEKIT_API_SECRET:", os.getenv("LIVEKIT_API_SECRET"))
print("LIVEKIT_URL:", os.getenv("LIVEKIT_URL"))
print("SIP_OUTBOUND_TRUNK_ID:", os.getenv("SIP_OUTBOUND_TRUNK_ID"))

logger = logging.getLogger("confirm-agent")
logger.setLevel(logging.INFO)

outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")

# Dummy database simulation
APPOINTMENTS_DB = {
    "+17372105716": {
        "patient_name": "John Smith",
        "appointment_id": "APT001",
        "scheduled_date": "2025-07-03",
        "scheduled_time": "10:00 AM",
        "doctor": "Dr. Johnson",
        "appointment_type": "Dental Cleaning",
        "status": "scheduled"
    },
    "+19876543210": {
        "patient_name": "Sarah Wilson",
        "appointment_id": "APT002", 
        "scheduled_date": "2025-07-05",
        "scheduled_time": "2:30 PM",
        "doctor": "Dr. Martinez",
        "appointment_type": "Dental Consultation",
        "status": "scheduled"
    }
}

AVAILABLE_SLOTS = {
    "2025-07-03": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM"],
    "2025-07-04": ["8:00 AM", "10:00 AM", "12:00 PM", "2:00 PM", "4:00 PM"],
    "2025-07-05": ["9:30 AM", "11:30 AM", "1:30 PM", "3:30 PM"],
    "2025-07-07": ["8:30 AM", "10:30 AM", "12:30 PM", "2:30 PM"],
    "2025-07-08": ["9:00 AM", "11:00 AM", "1:00 PM", "3:00 PM", "4:30 PM"]
}

class ConfirmAgent(Agent):
    def __init__(
        self,
        *,
        patient_info: dict[str, Any],
        dial_info: dict[str, Any],
    ):
        appointment_details = f"""
        Patient: {patient_info['patient_name']}
        Appointment Date: {patient_info['scheduled_date']}
        Appointment Time: {patient_info['scheduled_time']}
        Doctor: {patient_info['doctor']}
        Type: {patient_info['appointment_type']}
        """
        
        super().__init__(
            instructions=f"""
            You are a Virtual Health Assistant (VHA) for a medical practice. Your interface with the user will be voice.
            You are calling to confirm an upcoming appointment. Your goal is to either confirm the appointment or help reschedule it.
            
            Be polite, professional, and empathetic at all times. Speak naturally and conversationally.
            
            Current appointment details:
            {appointment_details}
            
            Your tasks:
            1. After greeting and confirming identity, remind them of their upcoming appointment details
            2. Ask if they can confirm this appointment or need to reschedule
            3. If they want to reschedule, help them find a suitable alternative time
            4. If they want to cancel, acknowledge and offer to reschedule for a future date
            5. If they request to speak to a human, confirm and transfer the call
            
            When suggesting available slots, be helpful and ask about their preferences for day/time.
            Always confirm the final appointment details before ending the call.
            """
        )
        # keep reference to the participant for transfers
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
    async def transfer_call(self, ctx: RunContext):
        """Transfer the call to a human agent, called after confirming with the user"""
        transfer_to = self.dial_info["transfer_to"]
        if not transfer_to:
            return "cannot transfer call"

        logger.info(f"transferring call to {transfer_to}")

        # let the message play fully before transferring
        await ctx.session.generate_reply(
            instructions="let the user know you'll be transferring them to a human representative"
        )

        job_ctx = get_job_context()
        try:
            await job_ctx.api.sip.transfer_sip_participant(
                api.TransferSIPParticipantRequest(
                    room_name=job_ctx.room.name,
                    participant_identity=self.participant.identity,
                    transfer_to=f"tel:{transfer_to}",
                )
            )
            logger.info(f"transferred call to {transfer_to}")
        except Exception as e:
            logger.error(f"error transferring call: {e}")
            await ctx.session.generate_reply(
                instructions="there was an error transferring the call."
            )
            await self.hangup()

    @function_tool()
    async def end_call(self, ctx: RunContext):
        """Called when the user wants to end the call"""
        logger.info(f"ending the call for {self.participant.identity}")

        # let the agent finish speaking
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
    async def confirm_appointment(
        self,
        ctx: RunContext,
    ):
        """Called when the patient confirms their existing appointment"""
        logger.info(f"confirming existing appointment for {self.participant.identity}")
        
        # Update appointment status in dummy database
        phone_number = self.dial_info["phone_number"]
        if phone_number in APPOINTMENTS_DB:
            APPOINTMENTS_DB[phone_number]["status"] = "confirmed"
        
        await asyncio.sleep(1)  # Simulate database update
        return {
            "status": "confirmed",
            "message": "Your appointment has been confirmed successfully"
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
        
        # Check if the slot is available
        available_slots = AVAILABLE_SLOTS.get(new_date, [])
        if new_time not in available_slots:
            return {
                "status": "failed",
                "message": f"Sorry, {new_time} on {new_date} is not available. Please choose from available times."
            }
        
        # Update appointment in dummy database
        phone_number = self.dial_info["phone_number"]
        if phone_number in APPOINTMENTS_DB:
            APPOINTMENTS_DB[phone_number]["scheduled_date"] = new_date
            APPOINTMENTS_DB[phone_number]["scheduled_time"] = new_time
            APPOINTMENTS_DB[phone_number]["status"] = "rescheduled"
            
            # Remove the slot from available slots
            AVAILABLE_SLOTS[new_date].remove(new_time)
        
        await asyncio.sleep(2)  # Simulate database update
        return {
            "status": "rescheduled",
            "new_date": new_date,
            "new_time": new_time,
            "message": f"Your appointment has been successfully rescheduled to {new_date} at {new_time}"
        }

    @function_tool()
    async def cancel_appointment(
        self,
        ctx: RunContext,
    ):
        """Called when the patient wants to cancel their appointment"""
        logger.info(f"canceling appointment for {self.participant.identity}")
        
        # Update appointment status in dummy database
        phone_number = self.dial_info["phone_number"]
        if phone_number in APPOINTMENTS_DB:
            APPOINTMENTS_DB[phone_number]["status"] = "cancelled"
        
        await asyncio.sleep(1)  # Simulate database update
        return {
            "status": "cancelled",
            "message": "Your appointment has been cancelled. Would you like to schedule a new appointment?"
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
        
        # Find suitable slots based on preferences
        suitable_slots = []
        
        for date, times in AVAILABLE_SLOTS.items():
            if not times:  # Skip if no available times
                continue
                
            # Filter by time preference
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

    # when dispatching the agent, we'll pass it the appropriate info to dial the user
    dial_info = json.loads(ctx.job.metadata)
    participant_identity = phone_number = dial_info["phone_number"]

    # look up the patient's appointment details from dummy database
    patient_info = APPOINTMENTS_DB.get(phone_number)
    if not patient_info:
        logger.error(f"No appointment found for {phone_number}")
        ctx.shutdown()
        return

    agent = ConfirmAgent(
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
            instructions="Greet the patient immediately. Start by saying: 'Hello, this is your Virtual Health Assistant calling about your upcoming appointment.' Then confirm their identity by asking for their name.",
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
            agent_name="confirm-agent",
            api_key=os.getenv("LIVEKIT_API_KEY"),
            api_secret=os.getenv("LIVEKIT_API_SECRET"),
            ws_url=os.getenv("LIVEKIT_URL"),
        )
    )



