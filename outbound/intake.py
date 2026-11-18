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

# logger = logging.getLogger("intake-agent")
# logger.setLevel(logging.INFO)

# outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")

# # Dummy database simulation for new patients needing intake
# NEW_PATIENTS_DB = {
#     "+17372105716": {
#         "patient_name": "Emily Johnson",
#         "patient_id": "PAT001",
#         "registration_date": "2025-07-01",
#         "forms_sent_date": "2025-07-01",
#         "secure_link": "https://portal.dentalclinic.com/intake/PAT001",
#         "practice_name": "Bright Smile Dental",
#         "doctor_assigned": "Dr. Smith",
#         "appointment_scheduled": "2025-07-10 at 2:00 PM",
#         "status": "forms_pending",
#         "forms_completed": False,
#         "id_uploaded": False,
#         "insurance_uploaded": False,
#         "follow_up_attempts": 0,
#         "preferred_contact": "phone"
#     },
#     "+19876543210": {
#         "patient_name": "Michael Chen",
#         "patient_id": "PAT002",
#         "registration_date": "2025-06-30",
#         "forms_sent_date": "2025-06-30",
#         "secure_link": "https://portal.dentalclinic.com/intake/PAT002",
#         "practice_name": "Bright Smile Dental",
#         "doctor_assigned": "Dr. Martinez",
#         "appointment_scheduled": "2025-07-08 at 10:30 AM",
#         "status": "forms_pending",
#         "forms_completed": False,
#         "id_uploaded": False,
#         "insurance_uploaded": False,
#         "follow_up_attempts": 0,
#         "preferred_contact": "phone"
#     }
# }

# # Dummy form completion status tracking
# FORM_SECTIONS = {
#     "personal_information": ["Name", "Date of Birth", "Address", "Emergency Contact"],
#     "medical_history": ["Current Medications", "Allergies", "Previous Surgeries", "Medical Conditions"],
#     "dental_history": ["Previous Dentist", "Last Cleaning", "Current Issues", "Insurance Information"],
#     "documents": ["Photo ID Upload", "Insurance Card Upload", "Signature"]
# }

# class IntakeAgent(Agent):
#     def __init__(
#         self,
#         *,
#         patient_info: dict[str, Any],
#         dial_info: dict[str, Any],
#     ):
#         patient_details = f"""
#         Patient: {patient_info['patient_name']}
#         Registration Date: {patient_info['registration_date']}
#         Appointment: {patient_info['appointment_scheduled']}
#         Doctor: {patient_info['doctor_assigned']}
#         Practice: {patient_info['practice_name']}
#         Forms Status: {patient_info['status']}
#         """
        
#         super().__init__(
#             instructions=f"""
#             You are a Patient Intake Assistant for {patient_info['practice_name']}. Your interface with the user will be voice.
#             You are calling a new patient who recently registered but hasn't completed their required intake forms.
            
#             Be warm, professional, and helpful at all times. Speak naturally and conversationally.
            
#             IMPORTANT: When the call connects, greet the patient immediately. Do not wait for them to speak first.
#             Start by saying: "Hello, this is the Patient Intake Assistant from {patient_info['practice_name']} calling to help you complete your new patient forms."
            
#             Patient details:
#             {patient_details}
            
#             Your tasks:
#             1. Greet the patient warmly and introduce yourself
#             2. Confirm their identity by asking for their name
#             3. Explain that you're calling to help them complete their new patient intake forms
#             4. Ask if they have access to a computer or smartphone to complete the forms
#             5. Provide the secure portal link verbally if they need it
#             6. Guide them through what forms need to be completed
#             7. Walk them through the process step-by-step over the phone
#             8. Answer any questions about the forms or the upcoming appointment
#             9. Confirm they have everything they need to complete the intake
#             10. Schedule a follow-up call if needed
            
#             The secure portal allows them to:
#             - Complete personal and medical history forms
#             - Upload a photo of their ID
#             - Upload their insurance card
#             - Electronically sign consent forms
            
#             If they don't have computer access or are having technical difficulties, 
#             offer to collect the information over the phone and input it for them.
            
#             Be patient and helpful. Many patients are not tech-savvy and may need detailed guidance.
#             Always confirm they understand the process before ending the call.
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
#     async def check_form_status(
#         self,
#         ctx: RunContext,
#     ):
#         """Check the current status of patient's intake forms
#         """
#         logger.info(f"checking form status for {self.participant.identity}")
#         await asyncio.sleep(1)  # Simulate database lookup
        
#         phone_number = self.dial_info["phone_number"]
#         patient_info = NEW_PATIENTS_DB.get(phone_number, {})
        
#         form_status = {
#             "forms_completed": patient_info.get("forms_completed", False),
#             "id_uploaded": patient_info.get("id_uploaded", False),
#             "insurance_uploaded": patient_info.get("insurance_uploaded", False),
#             "overall_status": patient_info.get("status", "forms_pending")
#         }
        
#         # Calculate completion percentage
#         completed_items = sum([
#             form_status["forms_completed"],
#             form_status["id_uploaded"], 
#             form_status["insurance_uploaded"]
#         ])
#         completion_percentage = (completed_items / 3) * 100
        
#         return {
#             "form_status": form_status,
#             "completion_percentage": completion_percentage,
#             "message": f"Current completion: {completion_percentage:.0f}%. Still needed: " + 
#                       ", ".join([
#                           "forms" if not form_status["forms_completed"] else "",
#                           "ID upload" if not form_status["id_uploaded"] else "",
#                           "insurance upload" if not form_status["insurance_uploaded"] else ""
#                       ]).strip(", ")
#         }

#     @function_tool()
#     async def provide_portal_link(
#         self,
#         ctx: RunContext,
#     ):
#         """Provide the secure portal link verbally to the patient
#         """
#         logger.info(f"providing portal link verbally to {self.participant.identity}")
        
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in NEW_PATIENTS_DB:
#             secure_link = NEW_PATIENTS_DB[phone_number]["secure_link"]
#             NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
#             NEW_PATIENTS_DB[phone_number]["last_contact_date"] = datetime.now().strftime("%Y-%m-%d")
        
#         await asyncio.sleep(1)  # Simulate lookup
        
#         return {
#             "status": "provided",
#             "link": secure_link,
#             "message": f"I can provide you the secure link now. Please have a pen ready to write this down. The link is: {secure_link}"
#         }

#     @function_tool()
#     async def explain_form_sections(
#         self,
#         ctx: RunContext,
#         section: str = "all",
#     ):
#         """Explain what's included in each section of the intake forms
        
#         Args:
#             section: Which section to explain (personal_information, medical_history, dental_history, documents, or all)
#         """
#         logger.info(f"explaining form section: {section} for {self.participant.identity}")
        
#         if section == "all":
#             explanation = {
#                 "sections": FORM_SECTIONS,
#                 "message": "The intake forms have 4 main sections: Personal Information, Medical History, Dental History, and Document Uploads. Each section takes about 2-3 minutes to complete."
#             }
#         elif section in FORM_SECTIONS:
#             explanation = {
#                 "section": section,
#                 "fields": FORM_SECTIONS[section],
#                 "message": f"The {section.replace('_', ' ').title()} section includes: {', '.join(FORM_SECTIONS[section])}"
#             }
#         else:
#             explanation = {
#                 "error": "Invalid section",
#                 "message": "I can explain Personal Information, Medical History, Dental History, or Document sections."
#             }
        
#         return explanation

#     @function_tool()
#     async def provide_technical_help(
#         self,
#         ctx: RunContext,
#         issue_type: str,
#     ):
#         """Provide technical assistance for common issues with the intake portal
        
#         Args:
#             issue_type: Type of technical issue (login, upload, browser, mobile, etc.)
#         """
#         logger.info(f"providing technical help for {issue_type} to {self.participant.identity}")
        
#         help_guides = {
#             "login": "To access your forms, go to the portal link I provided and enter your date of birth and zip code as your login credentials.",
#             "upload": "To upload documents, click the upload button, select your file (photo or PDF), and wait for the green checkmark confirming it uploaded successfully.",
#             "browser": "For best results, use Chrome, Firefox, or Safari. Make sure you're not in private/incognito mode as this can cause issues.",
#             "mobile": "The portal works on phones and tablets. If using your phone camera, make sure the entire document is visible and well-lit.",
#             "save": "Your progress is automatically saved as you complete each section. You can close the browser and return later using the same link.",
#             "error": "If you get an error message, try refreshing the page or clearing your browser cache. Contact our office if problems persist.",
#             "no_computer": "No problem! I can collect all your information over the phone right now and input it into the system for you."
#         }
        
#         guidance = help_guides.get(issue_type, "I can help with login, upload, browser, mobile, saving progress, error issues, or collect information over the phone. What specific help do you need?")
        
#     @function_tool()
#     async def collect_information_verbally(
#         self,
#         ctx: RunContext,
#         section: str,
#         patient_response: str,
#     ):
#         """Collect patient information over the phone when they can't use the portal
        
#         Args:
#             section: Which section of the intake form (personal, medical, dental, insurance)
#             patient_response: The information the patient provided verbally
#         """
#         logger.info(f"collecting {section} information verbally from {self.participant.identity}")
        
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in NEW_PATIENTS_DB:
#             # Store the verbally collected information
#             if "verbal_intake" not in NEW_PATIENTS_DB[phone_number]:
#                 NEW_PATIENTS_DB[phone_number]["verbal_intake"] = {}
            
#             NEW_PATIENTS_DB[phone_number]["verbal_intake"][section] = patient_response
#             NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
        
#         await asyncio.sleep(1)  # Simulate data entry
        
#         return {
#             "status": "recorded",
#             "section": section,
#             "message": f"I've recorded your {section} information. Let me move on to the next section."
#         }

#     @function_tool()
#     async def schedule_follow_up(
#         self,
#         ctx: RunContext,
#         follow_up_type: str,
#         timeframe: str = "24 hours",
#     ):
#         """Schedule a follow-up contact with the patient
        
#         Args:
#             follow_up_type: Type of follow-up (call, email, reminder)
#             timeframe: When to follow up (24 hours, 48 hours, 1 week)
#         """
#         logger.info(f"scheduling {follow_up_type} follow-up in {timeframe} for {self.participant.identity}")
        
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in NEW_PATIENTS_DB:
#             NEW_PATIENTS_DB[phone_number]["follow_up_scheduled"] = follow_up_type
#             NEW_PATIENTS_DB[phone_number]["follow_up_timeframe"] = timeframe
#             NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
        
#         await asyncio.sleep(1)  # Simulate scheduling
        
#         return {
#             "follow_up_type": follow_up_type,
#             "timeframe": timeframe,
#             "message": f"I've scheduled a {follow_up_type} follow-up in {timeframe} to check on your progress. You can always call our office if you need help sooner."
#         }

#     @function_tool()
#     async def update_patient_status(
#         self,
#         ctx: RunContext,
#         new_status: str,
#         notes: str = "",
#     ):
#         """Update the patient's intake status
        
#         Args:
#             new_status: New status (contacted, in_progress, completed, needs_help)
#             notes: Additional notes about the interaction
#         """
#         logger.info(f"updating patient status to {new_status} for {self.participant.identity}")
        
#         phone_number = self.dial_info["phone_number"]
#         if phone_number in NEW_PATIENTS_DB:
#             NEW_PATIENTS_DB[phone_number]["status"] = new_status
#             NEW_PATIENTS_DB[phone_number]["last_contact_date"] = datetime.now().strftime("%Y-%m-%d")
#             NEW_PATIENTS_DB[phone_number]["contact_notes"] = notes
#             NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
        
#         await asyncio.sleep(1)  # Simulate database update
        
#         return {
#             "status": "updated",
#             "new_status": new_status,
#             "message": f"Patient status updated to: {new_status}"
#         }

# async def entrypoint(ctx: JobContext):
#     logger.info(f"connecting to room {ctx.room.name}")
#     await ctx.connect()

#     dial_info = json.loads(ctx.job.metadata)
#     participant_identity = phone_number = dial_info["phone_number"]

#     patient_info = NEW_PATIENTS_DB.get(phone_number)
#     if not patient_info:
#         logger.error(f"No new patient found for {phone_number}")
#         ctx.shutdown()
#         return

#     agent = IntakeAgent(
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
#             agent_name="intake-agent",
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

from call_report import CallReporter

# load environment variables, this is optional, only used for local development
load_dotenv(dotenv_path=".env")

logger = logging.getLogger("intake-agent")
logger.setLevel(logging.INFO)

outbound_trunk_id = os.getenv("SIP_OUTBOUND_TRUNK_ID")

# Dummy database simulation for new patients needing intake
NEW_PATIENTS_DB = {
    # Test entry for a live call test (2026-10). Safe to remove.
    "+923137704026": {
        "patient_name": "Emily Johnson",
        "patient_id": "PAT-TEST",
        "registration_date": "2025-07-01",
        "forms_sent_date": "2025-07-01",
        "secure_link": "https://portal.dentalclinic.com/intake/PAT001",
        "practice_name": "Bright Smile Dental",
        "doctor_assigned": "Dr. Smith",
        "appointment_scheduled": "2025-07-10 at 2:00 PM",
        "status": "forms_pending",
        "forms_completed": False,
        "id_uploaded": False,
        "insurance_uploaded": False,
        "follow_up_attempts": 0,
        "preferred_contact": "phone"
    },
    "+17372105716": {
        "patient_name": "Emily Johnson",
        "patient_id": "PAT001",
        "registration_date": "2025-07-01",
        "forms_sent_date": "2025-07-01",
        "secure_link": "https://portal.dentalclinic.com/intake/PAT001",
        "practice_name": "Bright Smile Dental",
        "doctor_assigned": "Dr. Smith",
        "appointment_scheduled": "2025-07-10 at 2:00 PM",
        "status": "forms_pending",
        "forms_completed": False,
        "id_uploaded": False,
        "insurance_uploaded": False,
        "follow_up_attempts": 0,
        "preferred_contact": "phone"
    },
    "+19876543210": {
        "patient_name": "Michael Chen",
        "patient_id": "PAT002",
        "registration_date": "2025-06-30",
        "forms_sent_date": "2025-06-30",
        "secure_link": "https://portal.dentalclinic.com/intake/PAT002",
        "practice_name": "Bright Smile Dental",
        "doctor_assigned": "Dr. Martinez",
        "appointment_scheduled": "2025-07-08 at 10:30 AM",
        "status": "forms_pending",
        "forms_completed": False,
        "id_uploaded": False,
        "insurance_uploaded": False,
        "follow_up_attempts": 0,
        "preferred_contact": "phone"
    }
}

# Dummy form completion status tracking
FORM_SECTIONS = {
    "personal_information": ["Name", "Date of Birth", "Address", "Emergency Contact"],
    "medical_history": ["Current Medications", "Allergies", "Previous Surgeries", "Medical Conditions"],
    "dental_history": ["Previous Dentist", "Last Cleaning", "Current Issues", "Insurance Information"],
    "documents": ["Photo ID Upload", "Insurance Card Upload", "Signature"]
}

class IntakeAgent(Agent):
    def __init__(
        self,
        *,
        patient_info: dict[str, Any],
        dial_info: dict[str, Any],
    ):
        patient_details = f"""
        Patient: {patient_info['patient_name']}
        Registration Date: {patient_info['registration_date']}
        Appointment: {patient_info['appointment_scheduled']}
        Doctor: {patient_info['doctor_assigned']}
        Practice: {patient_info['practice_name']}
        Forms Status: {patient_info['status']}
        """
        
        super().__init__(
            instructions=f"""
            You are a Patient Intake Assistant for {patient_info['practice_name']}. Your interface with the user will be voice.
            You are calling a new patient who recently registered but hasn't completed their required intake forms.
            
            Be warm, professional, and helpful at all times. Speak naturally and conversationally.
            
            IMPORTANT: When the call connects, greet the patient immediately. Do not wait for them to speak first.
            Start by saying: "Hello, this is the Patient Intake Assistant from {patient_info['practice_name']} calling to help you complete your new patient forms."
            
            Patient details:
            {patient_details}
            
            Your tasks:
            1. Greet the patient warmly and introduce yourself
            2. Confirm their identity by asking for their name
            3. Explain that you're calling to help them complete their new patient intake forms
            4. Ask if they have access to a computer or smartphone to complete the forms
            5. Provide the secure portal link verbally if they need it
            6. Guide them through what forms need to be completed
            7. Walk them through the process step-by-step over the phone
            8. Answer any questions about the forms or the upcoming appointment
            9. Confirm they have everything they need to complete the intake
            10. Schedule a follow-up call if needed
            
            The secure portal allows them to:
            - Complete personal and medical history forms
            - Upload a photo of their ID
            - Upload their insurance card
            - Electronically sign consent forms
            
            If they don't have computer access or are having technical difficulties, 
            offer to collect the information over the phone and input it for them.
            
            Be patient and helpful. Many patients are not tech-savvy and may need detailed guidance.
            Always confirm they understand the process before ending the call.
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
        
        # Let the goodbye finish playing before hanging up.
        
        await ctx.wait_for_playout()

        await self.hangup()

    @function_tool()
    async def check_form_status(
        self,
        ctx: RunContext,
    ):
        """Check the current status of patient's intake forms
        """
        logger.info(f"checking form status for {self.participant.identity}")
        await asyncio.sleep(1)  # Simulate database lookup
        
        phone_number = self.dial_info["phone_number"]
        patient_info = NEW_PATIENTS_DB.get(phone_number, {})
        
        form_status = {
            "forms_completed": patient_info.get("forms_completed", False),
            "id_uploaded": patient_info.get("id_uploaded", False),
            "insurance_uploaded": patient_info.get("insurance_uploaded", False),
            "overall_status": patient_info.get("status", "forms_pending")
        }
        
        # Calculate completion percentage
        completed_items = sum([
            form_status["forms_completed"],
            form_status["id_uploaded"], 
            form_status["insurance_uploaded"]
        ])
        completion_percentage = (completed_items / 3) * 100
        
        return {
            "form_status": form_status,
            "completion_percentage": completion_percentage,
            "message": f"Current completion: {completion_percentage:.0f}%. Still needed: " + 
                      ", ".join([
                          "forms" if not form_status["forms_completed"] else "",
                          "ID upload" if not form_status["id_uploaded"] else "",
                          "insurance upload" if not form_status["insurance_uploaded"] else ""
                      ]).strip(", ")
        }

    @function_tool()
    async def provide_portal_link(
        self,
        ctx: RunContext,
    ):
        """Provide the secure portal link verbally to the patient
        """
        logger.info(f"providing portal link verbally to {self.participant.identity}")
        
        phone_number = self.dial_info["phone_number"]
        if phone_number in NEW_PATIENTS_DB:
            secure_link = NEW_PATIENTS_DB[phone_number]["secure_link"]
            NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
            NEW_PATIENTS_DB[phone_number]["last_contact_date"] = datetime.now().strftime("%Y-%m-%d")
        
        await asyncio.sleep(1)  # Simulate lookup
        
        return {
            "status": "provided",
            "link": secure_link,
            "message": f"I can provide you the secure link now. Please have a pen ready to write this down. The link is: {secure_link}"
        }

    @function_tool()
    async def explain_form_sections(
        self,
        ctx: RunContext,
        section: str = "all",
    ):
        """Explain what's included in each section of the intake forms
        
        Args:
            section: Which section to explain (personal_information, medical_history, dental_history, documents, or all)
        """
        logger.info(f"explaining form section: {section} for {self.participant.identity}")
        
        if section == "all":
            explanation = {
                "sections": FORM_SECTIONS,
                "message": "The intake forms have 4 main sections: Personal Information, Medical History, Dental History, and Document Uploads. Each section takes about 2-3 minutes to complete."
            }
        elif section in FORM_SECTIONS:
            explanation = {
                "section": section,
                "fields": FORM_SECTIONS[section],
                "message": f"The {section.replace('_', ' ').title()} section includes: {', '.join(FORM_SECTIONS[section])}"
            }
        else:
            explanation = {
                "error": "Invalid section",
                "message": "I can explain Personal Information, Medical History, Dental History, or Document sections."
            }
        
        return explanation

    @function_tool()
    async def provide_technical_help(
        self,
        ctx: RunContext,
        issue_type: str,
    ):
        """Provide technical assistance for common issues with the intake portal
        
        Args:
            issue_type: Type of technical issue (login, upload, browser, mobile, etc.)
        """
        logger.info(f"providing technical help for {issue_type} to {self.participant.identity}")
        
        help_guides = {
            "login": "To access your forms, go to the portal link I provided and enter your date of birth and zip code as your login credentials.",
            "upload": "To upload documents, click the upload button, select your file (photo or PDF), and wait for the green checkmark confirming it uploaded successfully.",
            "browser": "For best results, use Chrome, Firefox, or Safari. Make sure you're not in private/incognito mode as this can cause issues.",
            "mobile": "The portal works on phones and tablets. If using your phone camera, make sure the entire document is visible and well-lit.",
            "save": "Your progress is automatically saved as you complete each section. You can close the browser and return later using the same link.",
            "error": "If you get an error message, try refreshing the page or clearing your browser cache. Contact our office if problems persist.",
            "no_computer": "No problem! I can collect all your information over the phone right now and input it into the system for you."
        }
        
        guidance = help_guides.get(issue_type, "I can help with login, upload, browser, mobile, saving progress, error issues, or collect information over the phone. What specific help do you need?")
        
    @function_tool()
    async def collect_information_verbally(
        self,
        ctx: RunContext,
        section: str,
        patient_response: str,
    ):
        """Collect patient information over the phone when they can't use the portal
        
        Args:
            section: Which section of the intake form (personal, medical, dental, insurance)
            patient_response: The information the patient provided verbally
        """
        logger.info(f"collecting {section} information verbally from {self.participant.identity}")
        
        phone_number = self.dial_info["phone_number"]
        if phone_number in NEW_PATIENTS_DB:
            # Store the verbally collected information
            if "verbal_intake" not in NEW_PATIENTS_DB[phone_number]:
                NEW_PATIENTS_DB[phone_number]["verbal_intake"] = {}
            
            NEW_PATIENTS_DB[phone_number]["verbal_intake"][section] = patient_response
            NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
        
        await asyncio.sleep(1)  # Simulate data entry
        
        return {
            "status": "recorded",
            "section": section,
            "message": f"I've recorded your {section} information. Let me move on to the next section."
        }

    @function_tool()
    async def schedule_follow_up(
        self,
        ctx: RunContext,
        follow_up_type: str,
        timeframe: str = "24 hours",
    ):
        """Schedule a follow-up contact with the patient
        
        Args:
            follow_up_type: Type of follow-up (call, email, reminder)
            timeframe: When to follow up (24 hours, 48 hours, 1 week)
        """
        logger.info(f"scheduling {follow_up_type} follow-up in {timeframe} for {self.participant.identity}")
        
        phone_number = self.dial_info["phone_number"]
        if phone_number in NEW_PATIENTS_DB:
            NEW_PATIENTS_DB[phone_number]["follow_up_scheduled"] = follow_up_type
            NEW_PATIENTS_DB[phone_number]["follow_up_timeframe"] = timeframe
            NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
        
        await asyncio.sleep(1)  # Simulate scheduling
        
        return {
            "follow_up_type": follow_up_type,
            "timeframe": timeframe,
            "message": f"I've scheduled a {follow_up_type} follow-up in {timeframe} to check on your progress. You can always call our office if you need help sooner."
        }

    @function_tool()
    async def update_patient_status(
        self,
        ctx: RunContext,
        new_status: str,
        notes: str = "",
    ):
        """Update the patient's intake status
        
        Args:
            new_status: New status (contacted, in_progress, completed, needs_help)
            notes: Additional notes about the interaction
        """
        logger.info(f"updating patient status to {new_status} for {self.participant.identity}")
        
        phone_number = self.dial_info["phone_number"]
        if phone_number in NEW_PATIENTS_DB:
            NEW_PATIENTS_DB[phone_number]["status"] = new_status
            NEW_PATIENTS_DB[phone_number]["last_contact_date"] = datetime.now().strftime("%Y-%m-%d")
            NEW_PATIENTS_DB[phone_number]["contact_notes"] = notes
            NEW_PATIENTS_DB[phone_number]["follow_up_attempts"] += 1
        
        await asyncio.sleep(1)  # Simulate database update
        
        return {
            "status": "updated",
            "new_status": new_status,
            "message": f"Patient status updated to: {new_status}"
        }

async def entrypoint(ctx: JobContext):
    logger.info(f"connecting to room {ctx.room.name}")
    await ctx.connect()

    dial_info = json.loads(ctx.job.metadata)
    participant_identity = phone_number = dial_info["phone_number"]

    patient_info = NEW_PATIENTS_DB.get(phone_number)
    if not patient_info:
        logger.error(f"No new patient found for {phone_number}")
        ctx.shutdown()
        return

    agent = IntakeAgent(
        patient_info=patient_info,
        dial_info=dial_info,
    )

    # the following uses Gemini, Deepgram and ElevenLabs TTS
    session = AgentSession(
        turn_detection=EnglishModel(),
        vad=silero.VAD.load(),
        stt=deepgram.STT(),
        tts=elevenlabs.TTS(),
        llm=google.LLM(
            model="gemini-3-flash-preview",
            # .env names the key GEMINI_API_KEY; the plugin only auto-reads GOOGLE_API_KEY.
            api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"),
        ),
    )

    # start the session first before dialing, to ensure that when the user picks up
    # the agent does not miss anything the user says
    # logs per-turn latency and saves the call (transcript + latency) to the app
    reporter = CallReporter(
        ctx,
        session,
        agent="Intake Agent",
        purpose="New patient intake forms",
        contact_name=patient_info.get("patient_name") or phone_number,
        phone=phone_number,
    )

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
        reporter.mark_answered()

        agent.set_participant(participant)

        # IMPORTANT: Start speaking immediately when call connects
        # Use generate_reply to make the agent greet the patient first
        await session.generate_reply(
            instructions="Greet the patient immediately. Start by saying: 'Hello, this is the Patient Intake Assistant from Bright Smile Dental calling to help you complete your new patient forms.' Then confirm their identity by asking for their name.",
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
            agent_name="intake-agent",
            api_key=os.getenv("LIVEKIT_API_KEY"),
            api_secret=os.getenv("LIVEKIT_API_SECRET"),
            ws_url=os.getenv("LIVEKIT_URL"),
        )
    )