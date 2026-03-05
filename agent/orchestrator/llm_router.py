import os
from typing import Optional

from langchain_groq import ChatGroq
from agent.orchestrator.schema import RouteDecision
from agent.orchestrator.router import route_question_to_json  # fallback heurístico
from agent.prompts import ORCHESTRATOR_SYSTEM_PROMPT
from agent.settings import settings


def make_orchestrator_llm():
    return ChatGroq(model=settings.groq_model, temperature=0, api_key=settings.groq_api_key)


def route_with_llm(question: str, chat_history: Optional[list] = None) -> RouteDecision:
    llm = make_orchestrator_llm()

    messages = [("system", ORCHESTRATOR_SYSTEM_PROMPT)]
    if chat_history:
        for msg in chat_history:
            messages.append((msg["role"], msg["content"]))
            
    messages.append(("human", question))

    try:
        structured = llm.with_structured_output(RouteDecision)
        decision: RouteDecision = structured.invoke(messages)
        return decision
    except Exception as e:
        # fallback seguro: reglas heurísticas (nunca te deja sin respuesta)
        print(f"\n⚠️ Error en LLM Router: {e}. Usando fallback heurístico.")
        return route_question_to_json(question)