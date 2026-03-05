import os
from langchain_ollama import ChatOllama
from agent.prompts import EMAE_SQL_SYSTEM_PROMPT, CONVERSATIONAL_SYSTEM_PROMPT
from agent.settings import settings

def make_emae_llm():
    return ChatOllama(model=settings.ollama_model, temperature=0.3)

def generate_conversational_response(question: str, chat_history: list = None) -> str:
    llm = make_emae_llm()
    
    messages = [("system", CONVERSATIONAL_SYSTEM_PROMPT)]
    if chat_history:
        for msg in chat_history[-6:]:  # Keep last 6 conversational turns to avoid token overflow
            messages.append((msg["role"], msg["content"]))
            
    messages.append(("human", question))
    
    out = llm.invoke(messages)
    return (out.content or "").strip()

def generate_sql_free(question: str, *, year: int | None = None, limit: int = 200) -> str:
    llm = make_emae_llm()

    user = question
    if year:
        user += f"\nAño requerido: {year}."
    user += f"\nSi no se especifica límite, usar LIMIT {limit}."

    out = llm.invoke([("system", EMAE_SQL_SYSTEM_PROMPT), ("human", user)])
    return (out.content or "").strip()
    return (out.content or "").strip()