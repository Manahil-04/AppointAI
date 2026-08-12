# AppointAI

**AppointAI** is an intelligent **voice AI** appointment scheduling agent for clinics or practices that autonomously handles 
appointment booking, rescheduling, and cancellation over live phone calls.

The system uses a real-time voice pipeline:
- **Telephony:** Twilio (inbound/outbound calls)
- **Speech-to-Text:** Deepgram
- **LLM / reasoning:** OpenAI (tool-calling to book, reschedule, cancel appointments)
- **Text-to-Speech:** Cartesia

The LLM layer doesn't just converse, it calls backend tools to check availability, 
create/modify/cancel appointments in the database, and confirm the outcome back to 
the caller in real time, with the backend enforcing validation before any write 
actually commits.

**Frontend:** [AppointAI Frontend](https://github.com/Manahil-04/AppointAI-Frontend)

## Overview

AppointAI is designed to simplify appointment scheduling and management through a modern web application.

The backend exposes the APIs consumed by the frontend and is responsible for:

* User and account management
* Appointment creation and management
* Appointment scheduling
* Availability management
* Data persistence
* API validation and error handling
* Integration with AI-powered functionality

## Frontend

The corresponding frontend application is available here:

**AppointAI Frontend:**
https://github.com/Manahil-04/AppointAI-Frontend

The frontend is built with React and Vite and communicates with this backend through its API.

## Related Repository

* **Frontend:** https://github.com/Manahil-04/AppointAI-Frontend
* **Backend:** https://github.com/Manahil-04/AppointAI
