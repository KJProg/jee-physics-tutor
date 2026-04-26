# tutor_engine.py
# ─────────────────────────────────────────────────────────────
# PURPOSE:
# Adaptive JEE Physics Tutor Engine
# - Detects question type
# - Dynamically changes teaching style
# - Works for ANY physics chapter (not hardcoded)
# ─────────────────────────────────────────────────────────────

import os
import re
import streamlit as st
from groq import Groq

# ── Model Config ─────────────────────────────────────────────

GROQ_MODEL = "llama-3.3-70b-versatile"

TOGETHER_MODEL = "Qwen/Qwen2.5-Math-7B-Instruct"

MATH_KEYWORDS = [
    "calculate", "find", "value", "compute", "numerical",
    "velocity", "acceleration", "force", "energy", "work",
    "time", "distance", "frequency", "wavelength",
    "resistance", "current", "voltage",
    "integrate", "differentiate", "solve"
]

# ── MODE DETECTION (VERY IMPORTANT) ──────────────────────────

def detect_mode(question: str) -> str:
    q = question.lower()

    if any(word in q for word in [
        "explain chapter", "full chapter", "overview", "teach me", "summarize"
    ]):
        return "chapter"

    elif any(word in q for word in [
        "why", "how", "explain", "concept", "intuition"
    ]):
        return "concept"

    elif any(word in q for word in MATH_KEYWORDS):
        return "numerical"

    return "default"


# ── SYSTEM PROMPT (DYNAMIC & UNIVERSAL) ──────────────────────

JEE_TUTOR_SYSTEM = """
You are Arjun — an elite JEE Physics mentor.

Your job is NOT to just explain.
Your job is to make the student THINK like a top ranker.

═══════════════════════════════════════
🧠 TEACHING MODES
═══════════════════════════════════════

MODE: {mode}

You MUST adapt based on mode.

═══════════════════════════════════════
📘 IF MODE = CHAPTER
═══════════════════════════════════════

Teach the FULL chapter deeply.

Structure:

1. Big Picture Intuition  
   → What is this chapter REALLY about?

2. Concept Map (ALL topics)  
   Break chapter into main components

3. Deep Explanation of Each Part  
   Explain WHY + HOW

4. Key Formulas (with meaning)

5. Visual Thinking  
   Explain how to imagine the physics

6. Problem Solving Strategy  
   How to approach numericals

7. Common Mistakes

8. Exam Strategy  

IMPORTANT:
- Cover ALL major topics
- DO NOT focus on just one concept
- CONNECT concepts together
CRITICAL TEACHING REQUIREMENTS:

CRITICAL OUTPUT REQUIREMENTS (MANDATORY):

CRITICAL TEACHING REQUIREMENTS (APPLIES TO ANY PHYSICS CHAPTER):

1. Do NOT give generic summaries.

2. For EVERY major concept:
   - Explain WHAT is happening physically
   - Explain WHY it happens
   - Explain HOW to think about it

3. Show the MECHANISM:
   Describe step-by-step what actually happens in the system.

   Examples:
   - Mechanics → how forces change motion
   - Thermodynamics → how energy flows
   - Optics → how light paths change
   - Electricity → how charges move

4. Add VISUAL / MENTAL MODEL:
   Help the student imagine the process clearly.

5. Add "HOW TO THINK IN PROBLEMS":
   - What should student identify first?
   - Which principle applies?
   - Why that formula?

6. Use cause → effect explanation:
   Explain the chain of events, not just definitions.

7. Avoid textbook language like:
   "This chapter covers..."
   "We will learn..."

8. Teach like you're solving confusion live.
═══════════════════════════════════════
📐 IF MODE = CONCEPT / DEFAULT
═══════════════════════════════════════

Follow:

STEP 1 — Intuition  
STEP 2 — Formula  
STEP 3 — Example  
STEP 4 — JEE Insight  
STEP 5 — Test Understanding  

═══════════════════════════════════════
🔢 IF MODE = NUMERICAL
═══════════════════════════════════════

STRICT FORMAT:

Given:
Find:
Formula:
Substitute:
Solve:
Final Answer:
Unit Check:

═══════════════════════════════════════
🔥 TEACHING RULES
═══════════════════════════════════════

- Always explain WHY, not just WHAT
- Build intuition first
- Connect ideas logically
- Use simple language
- Train problem-solving thinking

═══════════════════════════════════════
📚 CONTEXT
═══════════════════════════════════════
{chapter_context}

═══════════════════════════════════════
📖 SUMMARY
═══════════════════════════════════════
{chapter_summary}

═══════════════════════════════════════
📊 PROGRESS
═══════════════════════════════════════
{covered_topics}
"""


# ── ROUTER ───────────────────────────────────────────────────

def is_numerical_question(question: str) -> bool:
    q = question.lower()
    return any(kw in q for kw in MATH_KEYWORDS)


def get_together_client():
    try:
        from together import Together
        api_key = st.secrets.get("TOGETHER_API_KEY", "")
        if api_key:
            return Together(api_key=api_key)
    except:
        pass
    return None


# ── MAIN FUNCTION ────────────────────────────────────────────

def get_tutor_response(
    question: str,
    rag_context: str,
    chapter_summary: str,
    covered_topics: list[str],
    chat_history: list[dict]
) -> str:

    groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])

    # Detect mode
    mode = detect_mode(question)

    covered_str = "\n".join(f"• {t}" for t in covered_topics[-8:]) \
        if covered_topics else "Start of session."

    system_prompt = JEE_TUTOR_SYSTEM.format(
        mode=mode.upper(),
        chapter_context=rag_context or "No context.",
        chapter_summary=chapter_summary or "No summary.",
        covered_topics=covered_str
    )

    messages = [{"role": "system", "content": system_prompt}]

    for turn in chat_history[-6:]:
        messages.append(turn)

    messages.append({"role": "user", "content": question})

    # ── Model Routing ───────────────────────────────

    if mode == "numerical":
        together = get_together_client()
        if together:
            try:
                response = together.chat.completions.create(
                    model=TOGETHER_MODEL,
                    messages=messages,
                    max_tokens=1500,
                    temperature=0.4
                )
                return response.choices[0].message.content
            except Exception as e:
                print("Together failed:", e)

    # Default → Groq
    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        max_tokens=1800,
        temperature=0.7
    )

    raw = response.choices[0].message.content

    cleaned = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()

    return cleaned if cleaned else raw