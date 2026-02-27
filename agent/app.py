import asyncio
import json
from typing import Any, Dict, List

from dotenv import load_dotenv

from agent.tools_mcp import make_client
from agent.queries.emae import (
    last_general_variaciones,
    last_by_sector,
    last_sector_ranking_top_bottom,
)
from agent.formatters.emae import (
    format_last_general,
    format_last_by_sector,
    format_top_bottom,
)


def extract_json(result: Any) -> Dict[str, Any]:
    if isinstance(result, list) and result and isinstance(result[0], dict) and "text" in result[0]:
        return json.loads(result[0]["text"])
    return {"success": False, "raw": result}


def rows_from_payload(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    data = payload.get("data", {})
    return data.get("rows", []) or []


async def run_sql(execute_tool, sql: str) -> List[Dict[str, Any]]:
    raw = await execute_tool.ainvoke({"sql": sql})
    payload = extract_json(raw)
    return rows_from_payload(payload)


def route_question(q: str) -> str:
    """
    Router ultra simple (sin LLM todavía).
    Clasifica la intención del usuario y decide qué query correr.
    """
    q = q.lower().strip()

    if any(k in q for k in ["último", "ultimo", "general", "variación", "variacion", "interanual", "mensual"]) and "sector" not in q:
        return "last_general"

    if any(k in q for k in ["ranking", "top", "subieron", "bajaron", "caida", "caída"]):
        return "ranking"

    if "sector" in q or "sectores" in q:
        return "by_sector"

    # fallback
    return "ranking"


async def main():
    client = make_client()
    tools = await client.get_tools()
    execute = next(t for t in tools if t.name.endswith("execute_sql"))

    print("\n🤖 Chat EMAE (MVP) — escribí 'salir' para terminar\n")

    while True:
        q = input("👤 Pregunta: ").strip()
        if not q:
            continue
        if q.lower() in {"salir", "exit", "quit"}:
            break

        intent = route_question(q)

        if intent == "last_general":
            rows = await run_sql(execute, last_general_variaciones())
            answer = format_last_general(rows)

        elif intent == "by_sector":
            rows = await run_sql(execute, last_by_sector(limit=10))
            answer = format_last_by_sector(rows)

        else:  # ranking
            rows = await run_sql(execute, last_sector_ranking_top_bottom())
            answer = format_top_bottom(rows)

        print("\n" + answer + "\n")


if __name__ == "__main__":
    load_dotenv()
    asyncio.run(main())