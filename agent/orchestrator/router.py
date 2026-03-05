import json
import re
from agent.orchestrator.schema import RouteDecision

def route_question_to_json(question: str) -> RouteDecision:
    """
    Router MVP (heurístico) que imita lo que haría un LLM+router:
    devuelve una decisión estructurada (JSON) sobre dominio, modo e intent.
    """
    q = question.strip().lower()

    # --- Saludos / Conversacional
    if q in {"hola", "buenas", "buen dia", "buen día", "buenas tardes", "buenas noches"}:
        return RouteDecision(domain="emae", mode="conversational", intent="greeting", limit=1)
    if any(k in q for k in ["ayuda", "qué sos", "que sos", "quien sos", "quién sos", "qué podés hacer", "que podes hacer"]):
        return RouteDecision(domain="emae", mode="conversational", intent="help", limit=1)
    if any(k in q for k in ["que es emae", "qué es emae", "que es el emae", "qué es el emae", "quien calcula", "quién calcula"]):
        return RouteDecision(domain="emae", mode="conversational", intent="definition", limit=1)

    # --- extraer año (ej: 2024)
    year = None
    m_year = re.search(r"\b(19\d{2}|20\d{2})\b", q)
    if m_year:
        year = int(m_year.group(1))

    # --- Detectar si el usuario pide serie temporal de un sector
    # Ej: "serie de industria manufacturera", "evolución del sector X", etc.
    m = re.search(r"(serie|evoluci[oó]n|hist[oó]rico|tendencia)\s+(del\s+)?sector\s+(.*)$", q)
    if m:
        sector = m.group(3).strip()
        return RouteDecision(
            domain="emae",
            mode="template",
            intent="sector_time_series",
            sector=sector,
            limit=60,
        )

    # --- Último dato general
    if any(k in q for k in ["último", "ultimo", "general", "variación", "variacion", "interanual", "mensual"]) and "sector" not in q:
        return RouteDecision(
            domain="emae",
            mode="template",
            intent="last_general",
            year=year,
            limit=1,
        )
    # --- Último dato por sector (aunque diga "sector")
    if ("ultimo" in q or "último" in q) and ("por sector" in q or "sectores" in q or "sector" in q):
        return RouteDecision(
            domain="emae",
            mode="template",
            intent="top_by_level",
            year=year,
            limit=10,
        )
    # --- Ranking suben/bajan
    if any(k in q for k in ["ranking", "subieron", "bajaron", "top", "caida", "caída", "mejores", "peores"]):
        return RouteDecision(
            domain="emae",
            mode="template",
            intent="ranking_top_bottom",
            year=year,
            limit=20,
        )

    # --- Top por nivel
    if any(k in q for k in ["nivel", "valor", "mayor valor", "top sectores", "sectores"]):
        return RouteDecision(
            domain="emae",
            mode="template",
            intent="top_by_level",
            year=year,
            limit=10,
        )
    if q in {"sectores del emae", "sectores emae", "lista de sectores emae"}:
        return RouteDecision(
            domain="emae",
            mode="template",
            intent="list_sectors",
            year=year,
            limit=200
        )
    
    # Fallback (cuando no entendemos): SQL libre
    return RouteDecision(
        domain="emae",
        mode="free_sql",
        intent=None,
        year=year,
        limit=50,
    )


def decision_as_pretty_json(decision: RouteDecision) -> str:
    return json.dumps(decision.model_dump(), ensure_ascii=False, indent=2)