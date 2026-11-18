"""Shared voice pipeline settings and phone-call speaking style for all agents.

Keeping these in one place means the three agents sound and perform the same,
and the model/voice can be changed without touching each agent.
"""

import os

from livekit.plugins import elevenlabs, google

# Benchmarked 2026-11-18 (first token for a short reply): gemini-3-flash-preview took
# 5-6.5s with its default (high) thinking and ~1s with thinking_level="minimal".
LLM_MODEL = os.getenv("AGENT_LLM_MODEL", "gemini-3-flash-preview")
LLM_THINKING = os.getenv("AGENT_LLM_THINKING", "minimal")

# eleven_flash_v2_5 is ElevenLabs' lowest-latency streaming model.
TTS_MODEL = os.getenv("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5")
# "Jessica" (premade, conversational, warm). Free ElevenLabs plans can only use
# premade voices through the API; Voice Library voices return 402.
TTS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "cgSgspJ2msm6clMCkdW9")


def make_llm() -> google.LLM:
    return google.LLM(
        model=LLM_MODEL,
        # .env names the key GEMINI_API_KEY; the plugin only auto-reads GOOGLE_API_KEY.
        api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"),
        thinking_config={"thinking_level": LLM_THINKING},
        temperature=0.6,
    )


def make_tts() -> elevenlabs.TTS:
    return elevenlabs.TTS(
        model=TTS_MODEL,
        voice_id=TTS_VOICE_ID,
        # a little less stability gives more natural, less monotone intonation
        voice_settings=elevenlabs.VoiceSettings(
            stability=0.4,
            similarity_boost=0.75,
            style=0.0,
            speed=1.0,
            use_speaker_boost=True,
        ),
    )


PHONE_STYLE = """

HOW TO SPEAK ON THIS CALL (these rules override anything above):
- This is a live phone call. Talk like a friendly, relaxed receptionist, not a script or an email.
- Keep every reply short: one or two sentences, then stop and let them answer.
- Ask only one question at a time.
- Use plain spoken words only. Never use markdown, bullet points, numbered lists, asterisks, or emojis.
- Never read out web addresses, links, emails, or long codes. Say you'll text it to them instead.
- Say dates and times the way people speak them, like "Thursday, July tenth at two PM".
- Use contractions and everyday phrasing ("you're", "let's", "no problem"). Light acknowledgements like "got it" or "sure" are fine.
- Don't repeat information they've already confirmed, and don't list everything at once; give details only when asked.
- If they want to go, wrap up in one sentence, say goodbye, and end the call.
"""
