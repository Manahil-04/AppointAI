"""Per-call latency logging and reporting to the AppointAI backend.

Attach a CallReporter right after creating the AgentSession. It logs latency for
every turn while the call is live, and when the job shuts down it builds the
transcript + latency stats, summarises the call with Gemini, and POSTs it to
APP_API_URL/ingest/calls (authenticated with AGENT_INGEST_KEY). If the backend
can't be reached, the report is written to call_reports/<room>.json instead.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import time
from datetime import datetime, timezone

import aiohttp
from livekit.agents import AgentSession, JobContext, metrics

logger = logging.getLogger("call-report")
logger.setLevel(logging.INFO)

# LiveKit per-turn metric -> name stored in the app. All values are seconds.
LATENCY_KEYS = {
    "transcription_delay": "stt",  # user stopped speaking -> final transcript
    "end_of_turn_delay": "endOfTurn",  # user stopped speaking -> turn committed
    "llm_node_ttft": "llmTtft",  # LLM request -> first token
    "tts_node_ttfb": "ttsTtfb",  # first text -> first audio byte
    "e2e_latency": "e2e",  # user stopped speaking -> agent starts speaking
}

REPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "call_reports")


def _iso(ts: float | None) -> str | None:
    if not ts:
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _stats(values: list[float]) -> dict:
    vals = sorted(v for v in values if isinstance(v, (int, float)) and math.isfinite(v) and v >= 0)
    if not vals:
        return {}

    def pct(p: float) -> float:
        return vals[min(len(vals) - 1, max(0, math.ceil(p * len(vals)) - 1))]

    return {
        "avg": round(sum(vals) / len(vals), 3),
        "p50": round(pct(0.5), 3),
        "p95": round(pct(0.95), 3),
        "max": round(vals[-1], 3),
        "n": len(vals),
    }


def _turn_latency(item) -> dict:
    m = getattr(item, "metrics", None) or {}
    return {
        name: round(float(m[key]), 3)
        for key, name in LATENCY_KEYS.items()
        if isinstance(m.get(key), (int, float))
    }


class CallReporter:
    def __init__(
        self,
        ctx: JobContext,
        session: AgentSession,
        *,
        agent: str,
        purpose: str,
        contact_name: str,
        phone: str,
        call_type: str = "Outbound",
    ):
        self.ctx = ctx
        self.session = session
        self.agent = agent
        self.purpose = purpose
        self.contact_name = contact_name
        self.phone = phone
        self.call_type = call_type
        self.answered_at: float | None = None

        session.on("metrics_collected", self._on_metrics)
        session.on("conversation_item_added", self._on_item)
        ctx.add_shutdown_callback(self._report)

    def mark_answered(self) -> None:
        self.answered_at = time.time()

    # live logging -------------------------------------------------------

    def _on_metrics(self, ev) -> None:
        metrics.log_metrics(ev.metrics, logger=logger)

    def _on_item(self, ev) -> None:
        item = ev.item
        if getattr(item, "role", None) != "assistant":
            return
        lat = _turn_latency(item)
        if lat:
            logger.info(
                "turn latency  e2e=%s  llm_ttft=%s  tts_ttfb=%s",
                *(f"{lat[k]:.2f}s" if k in lat else "n/a" for k in ("e2e", "llmTtft", "ttsTtfb")),
            )

    # final report -------------------------------------------------------

    def _collect(self) -> tuple[list[dict], list[str]]:
        transcript, actions = [], []
        for item in self.session.history.items:
            kind = getattr(item, "type", None)
            if kind == "message" and item.role in ("user", "assistant"):
                text = (item.text_content or "").strip()
                if not text:
                    continue
                turn = {
                    "role": "agent" if item.role == "assistant" else "contact",
                    "text": text[:5000],
                    "at": _iso(item.created_at),
                }
                if item.interrupted:
                    turn["interrupted"] = True
                lat = _turn_latency(item)
                if lat:
                    turn["latency"] = lat
                transcript.append(turn)
            elif kind == "function_call":
                actions.append(f"{item.name}({item.arguments})")
        return transcript, actions

    async def _summarize(self, transcript: list[dict], actions: list[str]) -> tuple[str, bool | None]:
        """Ask Gemini for a one-line summary and whether the call's goal was met."""
        lines = "\n".join(f"{t['role'].upper()}: {t['text']}" for t in transcript)
        prompt = (
            f"Call purpose: {self.purpose}\n"
            f"Tools the agent used: {'; '.join(actions) or 'none'}\n\n"
            f"Transcript:\n{lines}\n\n"
            "Write a 1-2 sentence summary of this phone call for a call log. "
            "Then on its own final line write exactly 'OUTCOME: yes' if the call's purpose "
            "was achieved, or 'OUTCOME: no' if not."
        )
        try:
            from google import genai

            client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"))
            resp = await asyncio.wait_for(
                client.aio.models.generate_content(model="gemini-3-flash-preview", contents=prompt),
                timeout=20,
            )
            text = (resp.text or "").strip()
            summary_lines = [l for l in text.splitlines() if not l.upper().startswith("OUTCOME:")]
            outcome = next((l for l in text.splitlines() if l.upper().startswith("OUTCOME:")), "")
            success = None
            if outcome:
                success = outcome.split(":", 1)[1].strip().lower().startswith("y")
            return " ".join(l.strip() for l in summary_lines if l.strip()), success
        except Exception as e:  # summary is best-effort; never lose the call over it
            logger.warning(f"call summary failed: {e}")
            return "", None

    async def _report(self, reason: str = "") -> None:
        if not self.answered_at:
            logger.info("call was not answered; nothing to report")
            return

        ended_at = time.time()
        transcript, actions = self._collect()
        has_contact = any(t["role"] == "contact" for t in transcript)

        if has_contact:
            summary, success = await self._summarize(transcript, actions)
            summary = summary or f"Conversation with {len(transcript)} turns."
        else:
            # "empty" makes the app classify this as "No conversation"
            summary, success = "Call answered but the conversation was empty.", False

        latency = {}
        for name in LATENCY_KEYS.values():
            s = _stats([t["latency"][name] for t in transcript if name in t.get("latency", {})])
            if s:
                latency[name] = s

        report = {
            "type": self.call_type,
            "patient": {"name": self.contact_name, "phone": self.phone},
            "agent": self.agent,
            "purpose": self.purpose,
            "success": "true" if success else "false",
            "summary": summary,
            "duration": round(ended_at - self.answered_at, 1),
            "externalId": self.ctx.room.name,
            "startedAt": _iso(self.answered_at),
            "endedAt": _iso(ended_at),
            "transcript": transcript[:500],
            "latency": latency,
        }

        if "e2e" in latency:
            e = latency["e2e"]
            logger.info(f"call latency  e2e avg={e['avg']}s p50={e['p50']}s p95={e['p95']}s over {e['n']} turns")

        if not await post_report(report):
            os.makedirs(REPORT_DIR, exist_ok=True)
            path = os.path.join(REPORT_DIR, f"{self.ctx.room.name}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
            logger.warning(f"call report saved locally instead: {path}")


async def post_report(report: dict) -> bool:
    """POST a call report to the app backend. Returns False if it wasn't accepted."""
    base = os.getenv("APP_API_URL", "http://localhost:3000").rstrip("/")
    key = os.getenv("AGENT_INGEST_KEY")
    if not key:
        logger.warning("AGENT_INGEST_KEY is not set; not sending the call to the app")
        return False
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http:
            async with http.post(f"{base}/ingest/calls", json=report, headers={"x-agent-key": key}) as resp:
                if resp.status >= 300:
                    logger.warning(f"backend rejected call report: {resp.status} {await resp.text()}")
                    return False
        logger.info(f"call reported to the app ({base})")
        return True
    except Exception as e:
        logger.warning(f"could not reach the app backend: {e}")
        return False
