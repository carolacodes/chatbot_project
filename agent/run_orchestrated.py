import asyncio
import os
import json
from dotenv import load_dotenv

from agent.tools_mcp import make_client
from agent.orchestrator.llm_router import route_with_llm
from agent.sql.guardrails import apply_guardrails
from agent.domains.emae.agent import sql_for_intent
from agent.domains.emae.llm_sql import generate_sql_free, generate_conversational_response

from agent.formatters.emae import (
    format_last_general,
    format_last_by_sector,
    format_top_bottom,
    _num,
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
        lines = [f"📈 Variaciones (últimos {len(rows)} registros):"]
        for r in rows[:10]:
            try:
                vm = float(r.get("var_mensual_pct", 0) or 0)
                str_m = f"m/m: {vm:.2f}%"
            except (ValueError, TypeError):
                str_m = "m/m: N/A"

            try:
                vi = float(r.get("var_interanual_pct", 0) or 0)
                str_i = f"i/a: {vi:.2f}%"
            except (ValueError, TypeError):
                str_i = "i/a: N/A"

            lines.append(f"- {r.get('periodo', 'N/A')} | {r.get('sector', 'N/A')} | {str_m} | {str_i}")
        if len(rows) > 10:
            lines.append("… (truncado en pantalla)")
        return "\n".join(lines)

    # fallback
    return f"Filas: {len(rows)}\n{rows[:5]}"

import sys
import contextlib

class SuppressStderrOS:
    def __enter__(self):
        self.devnull = os.open(os.devnull, os.O_WRONLY)
        self.old_stderr = os.dup(sys.stderr.fileno())
        sys.stderr.flush()
        os.dup2(self.devnull, sys.stderr.fileno())
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        sys.stderr.flush()
        os.dup2(self.old_stderr, sys.stderr.fileno())
        os.close(self.old_stderr)
        os.close(self.devnull)

async def main():
    # Instanciamos el MCP Client sin suprimir el error estándar para no romper el pipe de NodeJS
    client = make_client()
    tools = await client.get_tools()
    execute = next(t for t in tools if t.name.endswith("execute_sql"))

    print("\n🤖 NIKA - Asistente Económico Inteligente — escribí 'salir' para terminar\n")

    chat_history = []

    while True:
        q = input("👤 Pregunta: ").strip()
        if not q:
            continue
        if q.lower() in {"salir", "exit", "quit"}:
            break
        if q.lower() in {"reset", "reiniciar"}:
            chat_history = []
            print("\n🧹 Memoria borrada.\n")
            continue

        # 1) Orquestador decide (JSON) con memoria
        decision = route_with_llm(q, chat_history=chat_history)
        print("\n🧭 Orquestador (JSON):")
        print(decision.model_dump_json(indent=2))

        # 2) Manejo Conversacional (Agente LLM)
        if decision.mode == "conversational":
            print("\n🗣️ Respuesta (NIKA):")
            # Dejamos que el modelo hable usando su base de conocimiento y la memoria reciente
            respuesta_libre = generate_conversational_response(q, chat_history=chat_history)
            print(respuesta_libre)
            
            chat_history.append({"role": "user", "content": q})
            chat_history.append({"role": "assistant", "content": respuesta_libre})
            print()
            continue

        # 3) Elegir modo SQL e Intentar Ejecutar
        try:
            if decision.mode == "template":
                sql = sql_for_intent(
                    decision.intent,
                    sector=decision.sector,
                    limit=decision.limit,
                    year=decision.year,
                )
            else:
                # ✅ SQL libre o Fallback. Si no genera un SELECT válido, fallará en guardrails.
                sql = generate_sql_free(q, year=decision.year, limit=decision.limit)

            # 4) Guardrails + LIMIT (Acá salta ValueError si el SQL no es SELECT)
            sql_safe = apply_guardrails(sql, default_limit=decision.limit)

            # 5) Ejecutar con MCP (Silenciando stderr para no spamear DBHub)
            with SuppressStderrOS():
                raw = await execute.ainvoke({"sql": sql_safe})

            payload = extract_json(raw)
            rows = rows_from_payload(payload)

            # 6) Respuesta texto simple
            answer = format_answer(decision.intent, rows)
            print("\n🗣️ Respuesta (Base de Datos):")
            print(answer)
            
            chat_history.append({"role": "user", "content": q})
            chat_history.append({"role": "assistant", "content": answer})
            print()
            
        except ValueError as e:
            # Atrapamos errores de Guardrails
            print("\n🗣️ Respuesta (NIKA):")
            error_msg = f"Lo siento, no tengo datos matemáticos tabularizados para responder esa consulta exacta."
            print(error_msg)
            
            chat_history.append({"role": "user", "content": q})
            chat_history.append({"role": "assistant", "content": error_msg})
            print()

if __name__ == "__main__":
    load_dotenv()
    asyncio.run(main())