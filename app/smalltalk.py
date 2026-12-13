"""Casual conversation: greetings, thanks, "who are you", and loose phrasings of real questions.

Two jobs, both deterministic:
  * reply(): small talk that needs no retrieval (hi, thanks, bye, what can you do).
  * rewrite(): turn a loose question ("what's he good at?", "is he available?") into a
    form the lexical retriever can match, without changing what the person asked.
"""
from __future__ import annotations

import re

_FLAGS = re.IGNORECASE

GREETING = re.compile(r"^\s*(hi+|hello+|hey+|heya|hiya|yo|sup|salam|assalam\w*|good\s+(morning|afternoon|evening)|greetings)\b[\s!.,?]*(there|everyone|jibran|bot|assistant)?[\s!.?]*$", _FLAGS)
HOW_ARE_YOU = re.compile(r"\b(how\s+are\s+(you|u)|how'?s\s+it\s+going|what'?s\s+up|how\s+do\s+you\s+do)\b", _FLAGS)
THANKS = re.compile(r"^\s*(thanks?|thank\s+you|thx|ty|cheers|much\s+appreciated|appreciate\s+it)\b", _FLAGS)
ACK = re.compile(r"^\s*(ok(ay)?|cool|nice|great|awesome|wow|got\s+it|i\s+see|makes\s+sense|sounds\s+good|perfect)\b[\s!.]*$", _FLAGS)
BYE = re.compile(r"^\s*(bye+|goodbye|see\s+you|see\s+ya|take\s+care|good\s+night|cya)\b", _FLAGS)
WHO_ARE_YOU = re.compile(r"\b(who|what)\s+are\s+(you|u)\b|\bare\s+you\s+(a\s+)?(bot|ai|human|real|chatgpt|robot)\b|\byour\s+name\b", _FLAGS)
CAPABILITIES = re.compile(r"\b(what\s+can\s+(i|you)\s+(ask|do)|how\s+(does\s+this|do\s+you)\s+work|what\s+do\s+you\s+know|help\s+me|what\s+should\s+i\s+ask)\b", _FLAGS)

REPLIES = {
    "greeting": "Hi! I'm Jibran's CV assistant. Ask me about his experience, projects, skills or availability.",
    "how_are_you": "Doing well, thanks for asking! What would you like to know about Jibran's work?",
    "thanks": "You're welcome! Anything else you'd like to know about Jibran?",
    "ack": "Glad that helps. Ask me anything else about Jibran's experience, projects or skills.",
    "bye": "Thanks for stopping by. If you'd like to talk to Jibran directly, the contact details are at the bottom of the page.",
    "who_are_you": "I'm a small search assistant built over Jibran's CV. I look up the answer, show where it came from, and tell you when the CV doesn't cover something.",
    "capabilities": "You can ask about his experience, projects, skills, education or availability. For example: \"What did he build at Doodle?\", \"Which databases has he used?\" or \"Is he open to relocation?\"",
}

# (pattern, retrieval-friendly rewrite)
REWRITES: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\b(who\s+is\s+(he|jibran)|tell\s+me\s+(about|more\s+about)\s+(him|jibran|yourself|you)|introduce|about\s+(him|jibran)|summar\w+|overview|in\s+a\s+nutshell|what\s+does\s+(he|jibran)\s+do)\b", _FLAGS),
     "Jibran Ali profile senior engineer specialities years of experience"),
    (re.compile(r"\b(good\s+at|strengths?|strong(est)?|speciali[sz]\w*|expert\w*|known\s+for|deepest|main\s+skills?|core\s+skills?)\b", _FLAGS),
     "specialities deepest areas product engineering production LLM systems"),
    (re.compile(r"\b(available|availability|notice\s+period|when\s+can\s+(he|jibran)\s+start|start\s+date|join\s+(us|soon)|looking\s+for\s+(a\s+)?(job|work|role)|open\s+to\s+(work|offers|roles|opportunit\w+|remote)|hire|hiring|freelance)\b", _FLAGS),
     "open to remote work and relocation can start within 30 days"),
    (re.compile(r"\b(where\s+(is\s+he|does\s+he\s+live|are\s+you)|based|location|located|which\s+city|from\s+where|country|timezone)\b", _FLAGS),
     "based in Lahore Pakistan"),
    (re.compile(r"\b(contact|reach|get\s+in\s+touch|email|e-mail|linkedin|github|portfolio|talk\s+to\s+(him|jibran)|message\s+him)\b", _FLAGS),
     "Contact details portfolio site GitHub profile half-blood-king reach out roles email jibrann.ali@gmail.com"),
    (re.compile(r"\b(when|date)\b.*\b(growth|join|joined|start|started|promoted)\b|\b(growth)\b.*\b(when|since|start|date)\b", _FLAGS),
     "Senior Full-Stack Engineer Growth team from 15 October 2026 Doodle"),
    (re.compile(r"\b(role|job|position|title|designation|works?\s+(at|for|as)|working\s+(at|on|as)|employer|company|currently|right\s+now|these\s+days|present)\b", _FLAGS),
     "Senior Software Engineer Doodle May 2026 to present current role"),
    (re.compile(r"\b(why\s+(hire|should\s+we|choose|pick)|hire\s+(him|jibran)|pitch|selling\s+point|value\s+(he|jibran)|what\s+makes\s+(him|jibran)|stand\s+out|worth\s+hiring)\b", _FLAGS),
     "Why hire him ships with guardrails measures results daily production deploys mentored lead engineer"),
    (re.compile(r"\b(lead(er|ership)?|manage[sd]?|team\s+size|manager)\b", _FLAGS),
     "led mentored junior developers AI team frontend module leadership"),
    (re.compile(r"\b(projects?|portfolio|work\s+samples?|built|links?|urls?|demo|live\s+sites?|products?)\b", _FLAGS),
     "projects links Ask Jibran Gerfin STK Automotive Jouzu Doodle Perpetual Intelligence NextAgency"),
    (re.compile(r"\b(numbers?|metrics?|stats?|statistics|figures?|percent\w*)\b", _FLAGS),
     "results cut percent users mentored 12 junior developers 20,000 users 30 million 35 percent 40 percent"),
    (re.compile(r"\b(areas?|domains?|focus|expertise|devops|level)\b", _FLAGS),
     "main areas AI engineering full-stack DevOps moderate"),
    (re.compile(r"\b(biggest|proudest|best\s+known|greatest|top|main)\s+(achievement|accomplishment|win|project|result|impact)\b|\bachievements?\b|\bimpact\b", _FLAGS),
     "results cut latency percent savings improved reduced built"),
    (re.compile(r"\b(tech(nology)?\s+stack|what\s+(tech|technologies|tools)|tools\s+(does|do)\s+he)\b", _FLAGS),
     "skills frontend backend AI data cloud tools"),
]


def reply(question: str) -> tuple[str, str] | None:
    """Return (intent, text) for pure small talk, else None."""
    q = (question or "").strip()
    if len(q) > 80:
        return None
    for name, pattern in (
        ("greeting", GREETING), ("thanks", THANKS), ("ack", ACK), ("bye", BYE),
        ("who_are_you", WHO_ARE_YOU), ("capabilities", CAPABILITIES), ("how_are_you", HOW_ARE_YOU),
    ):
        if pattern.search(q):
            words = len(q.split())
            if "?" in q and name in ("thanks", "ack", "bye", "greeting") and words > 3:
                continue
            if name in ("thanks", "ack", "bye") and words > 6:
                continue
            if name == "how_are_you" and words > 6:
                continue
            return name, REPLIES[name]
    return None


NAMED = re.compile(r"\b(gerfin|stk|jouzu|doodle|nextagency|perpetual|pentanova|zedmetric|kafka|ask\s+jibran)\b", _FLAGS)


def rewrite(question: str) -> str:
    """Append retrieval-friendly terms for loosely phrased questions.

    Questions that already name a project or company are left alone, since extra terms
    would pull in unrelated chunks."""
    if NAMED.search(question):
        return question
    extra = [text for pattern, text in REWRITES if pattern.search(question)]
    return f"{question} {' '.join(extra)}".strip() if extra else question


__all__ = ["reply", "rewrite", "REPLIES"]
