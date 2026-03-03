import os
from typing import Optional

from langchain_groq import ChatGroq
from agent.orchestrator.schema import RouteDecision
from agent.orchestrator.router import route_question_to_json  # fallback heurístico


SYSTEM = """Sos un router de un chatbot económico.
Devolvé SOLO un JSON válido con esta estructura:
{
  "domain": "emae",
  "mode": "template" | "free_sql",
  "intent": "last_general" | "ranking_top_bottom" | "top_by_level" | "sector_time_series" | null,
  "sector": string | null,
  "year": number | null,
  "limit": number
}

Reglas:
- Si la pregunta coincide con una intención típica (último dato general, ranking suben/bajan, top por nivel, serie de un sector), usá mode="template" e intent correspondiente.
- Si es una pregunta rara/no típica, usá mode="free_sql" e intent=null.
- Si el usuario menciona un año (ej 2024), setear "year".
- "limit" default 10 (o 20 ranking; 60 series).
No incluyas texto extra.
"""


def make_orchestrator_llm():
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    return ChatGroq(model=model, temperature=0)


def route_with_llm(question: str) -> RouteDecision:
    llm = make_orchestrator_llm()

    # Structured output usando tu Pydantic model (RouteDecision)
    try:
        structured = llm.with_structured_output(RouteDecision)
        decision: RouteDecision = structured.invoke(
            [
                ("system", SYSTEM),
                ("human", question),
            ]
        )
        return decision
    except Exception:
        # fallback seguro: reglas heurísticas (nunca te deja sin respuesta)
        return route_question_to_json(question)