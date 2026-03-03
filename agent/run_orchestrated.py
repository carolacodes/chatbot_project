import asyncio
import json
from dotenv import load_dotenv

from agent.tools_mcp import make_client
from agent.orchestrator.llm_router import route_with_llm
from agent.sql.guardrails import apply_guardrails
from agent.domains.emae.agent import sql_for_intent
from agent.domains.emae.llm_sql import generate_sql_free

from agent.formatters.emae import (
    format_last_general,
    format_last_by_sector,
    format_top_bottom,
)

def extract_json(result):
    if isinstance(result, list) and result and isinstance(result[0], dict) and "text" in result[0]:
        return json.loads(result[0]["text"])
    return {"success": False, "raw": result}

def rows_from_payload(payload):
    return payload.get("data", {}).get("rows", []) or []

def format_answer(intent: str | None, rows):
    # mapping simple (podés expandir)
    if intent == "last_general":
        return format_last_general(rows)
    if intent == "ranking_top_bottom":
        return format_top_bottom(rows)
    if intent == "top_by_level":
        return format_last_by_sector(rows)
    if intent == "list_sectors":
        if not rows:
            return "No encontré sectores."
        lines = ["📋 Sectores EMAE:"]
        for r in rows:
            lines.append(f"- {r.get('sector')}")
        return "\n".join(lines)
    if intent == "sector_time_series":
        # reusamos un formato tipo lista (rápido)
        if not rows:
            return "No encontré datos para ese sector."
        lines = [f"📈 Serie (últimos {len(rows)} registros):"]
        for r in rows[:10]:
            lines.append(f"- {r.get('periodo')} | {r.get('sector')} | {r.get('valor')}")
        if len(rows) > 10:
            lines.append("… (truncado en pantalla)")
        return "\n".join(lines)

    # fallback
    return f"Filas: {len(rows)}\n{rows[:5]}"

async def main():
    client = make_client()
    tools = await client.get_tools()
    execute = next(t for t in tools if t.name.endswith("execute_sql"))

    print("\n🤖 Chat Orquestado (MVP) — escribí 'salir' para terminar\n")

    while True:
        q = input("👤 Pregunta: ").strip()
        if not q:
            continue
        if q.lower() in {"salir", "exit", "quit"}:
            break

        # 1) Orquestador decide (JSON)
        decision = route_with_llm(q)
        print("\n🧭 Orquestador (JSON):")
        # print(decision_as_pretty_json(decision))

        # 2) Elegir modo
        if decision.mode == "template":
            sql = sql_for_intent(
                decision.intent,
                sector=decision.sector,
                limit=decision.limit,
                year=decision.year,
            )
        else:
            # Hoy todavía no implementamos SQL libre con LLM.
            # Dejamos un placeholder claro para implementar.
            # ✅ SQL libre (mini-agente EMAE)
            sql = generate_sql_free(q, year=decision.year, limit=decision.limit)

        # 3) Guardrails + LIMIT
        sql_safe = apply_guardrails(sql, default_limit=decision.limit)

        # 4) Ejecutar con MCP
        raw = await execute.ainvoke({"sql": sql_safe})
        payload = extract_json(raw)
        rows = rows_from_payload(payload)

        # 5) Respuesta texto simple
        answer = format_answer(decision.intent, rows)
        print("\n🗣️ Respuesta:")
        print(answer)
        print()

if __name__ == "__main__":
    load_dotenv()
    asyncio.run(main())