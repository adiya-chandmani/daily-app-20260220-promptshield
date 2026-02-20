from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI(title="PromptShield", version="0.1.0")

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@dataclass(frozen=True)
class Finding:
    category: str
    label: str
    evidence: str


EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(
    r"\b(?:\+?\d{1,3}[\s-]?)?(?:\(\d{2,4}\)[\s-]?)?\d{2,4}[\s-]?\d{3,4}[\s-]?\d{4}\b"
)
CREDIT_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
API_KEY_HINT_RE = re.compile(
    r"\b(sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,}|AKIA[0-9A-Z]{16})\b"
)
ADDRESS_HINT_RE = re.compile(
    r"\b(road|rd\.|street|st\.|ave\.|avenue|blvd\.|boulevard|apartment|apt\.|unit|suite|ste\.|동|로|길)\b",
    re.I,
)
DOB_RE = re.compile(r"\b(19\d{2}|20\d{2})[-/.](0?[1-9]|1[0-2])[-/.](0?[1-9]|[12]\d|3[01])\b")


def analyze_prompt(text: str) -> dict[str, Any]:
    findings: list[Finding] = []

    for m in EMAIL_RE.finditer(text):
        findings.append(Finding("contact", "email", m.group(0)))
    for m in PHONE_RE.finditer(text):
        # avoid matching short numbers; require at least 10 digits total
        digits = re.sub(r"\D", "", m.group(0))
        if len(digits) >= 10:
            findings.append(Finding("contact", "phone", m.group(0)))
    for m in CREDIT_CARD_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19:
            findings.append(Finding("financial", "possible card number", m.group(0)))
    for m in API_KEY_HINT_RE.finditer(text):
        findings.append(Finding("credentials", "possible API/token", m.group(0)))
    if ADDRESS_HINT_RE.search(text):
        findings.append(Finding("location", "address hint", "mentions street/unit terms"))
    for m in DOB_RE.finditer(text):
        findings.append(Finding("identity", "date of birth", m.group(0)))

    # Heuristics for high-risk intent: "everything you know about me" style prompts.
    lowered = text.lower()
    if "everything you know about me" in lowered or "based on everything you know" in lowered:
        findings.append(
            Finding(
                "oversharing",
                "chat-history inference prompt",
                "asks model to use prior context / hidden data",
            )
        )

    risk = 0
    weights = {
        "credentials": 5,
        "financial": 4,
        "identity": 3,
        "contact": 2,
        "location": 2,
        "oversharing": 3,
    }
    for f in findings:
        risk += weights.get(f.category, 1)

    # cap to 10 for a simple UI
    risk_score = min(10, risk)

    summary = (
        "Low risk" if risk_score <= 2 else "Medium risk" if risk_score <= 6 else "High risk"
    )

    return {
        "risk_score": risk_score,
        "summary": summary,
        "findings": [f.__dict__ for f in findings],
    }


def redact_prompt(text: str) -> str:
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = API_KEY_HINT_RE.sub("[REDACTED_TOKEN]", text)

    def _redact_phone(m: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        if len(digits) >= 10:
            return "[REDACTED_PHONE]"
        return m.group(0)

    text = PHONE_RE.sub(_redact_phone, text)

    def _redact_card(m: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19:
            return "[REDACTED_CARD]"
        return m.group(0)

    text = CREDIT_CARD_RE.sub(_redact_card, text)
    text = DOB_RE.sub("[REDACTED_DOB]", text)
    return text


def safe_caricature_prompt(minimal: dict[str, str]) -> str:
    name = minimal.get("name") or "(omit)"
    role = minimal.get("role") or "(omit)"
    vibe = minimal.get("vibe") or "friendly"
    style = minimal.get("style") or "colorful cartoon"

    details = (
        "Provided details (non-sensitive): "
        f"name={name}, role={role}, vibe={vibe}, style={style}."
    )

    return (
        "You are an illustration assistant. "
        "Create a single caricature-style portrait description.\n"
        "Safety rules (must follow):\n"
        "- Do NOT use any private data, browsing, or hidden chat history.\n"
        "- Do NOT infer personal info (address, employer, contacts, finances).\n"
        "- Use ONLY the details provided below.\n\n"
        f"{details}\n\n"
        "Output format:\n"
        "1) Short scene description (1-2 sentences)\n"
        "2) Visual details bullet list (5 bullets)\n"
        "3) Optional funny props related to the role (3 ideas)\n"
    )


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "analysis": None,
            "prompt": "",
            "redacted": "",
            "safe_prompt": "",
        },
    )


@app.post("/analyze", response_class=HTMLResponse)
def analyze(
    request: Request,
    prompt: str = Form(""),
    name: str = Form(""),
    role: str = Form(""),
    vibe: str = Form(""),
    style: str = Form(""),
):
    analysis = analyze_prompt(prompt)
    redacted = redact_prompt(prompt)
    safe_prompt = safe_caricature_prompt(
        {"name": name, "role": role, "vibe": vibe, "style": style}
    )

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "analysis": analysis,
            "prompt": prompt,
            "redacted": redacted,
            "safe_prompt": safe_prompt,
            "minimal": {"name": name, "role": role, "vibe": vibe, "style": style},
        },
    )
