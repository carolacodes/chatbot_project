import asyncio
import json
from collections import defaultdict
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from agent.tools_mcp import make_client


def _extract_json_from_mcp(result: Any) -> Dict[str, Any]:
    """
    DBHub (vía langchain_mcp_adapters) suele devolver:
      [
        {"type": "text", "text": "{...json...}", "id": "..."}
      ]

    Esta función:
    - toma el primer item tipo text
    - parsea el JSON string
    - devuelve un dict
    """
    if isinstance(result, list) and result:
        first = result[0]
        if isinstance(first, dict) and "text" in first:
            try:
                return json.loads(first["text"])
            except json.JSONDecodeError:
                return {"success": False, "error": "No se pudo parsear JSON", "raw_text": first.get("text")}
    # fallback
    return {"success": False, "error": "Formato inesperado", "raw": result}


def print_title(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_tables(search_payload: Dict[str, Any]) -> None:
    data = search_payload.get("data", {})
    results = data.get("results", [])

    if not results:
        print("No se encontraron tablas.")
        return

    # Normalmente viene: [{"name": "...", "schema": "public"}, ...]
    by_schema = defaultdict(list)
    for r in results:
        by_schema[r.get("schema", "unknown")].append(r.get("name", ""))

    for schema, names in by_schema.items():
        print(f"\nSchema: {schema}")
        for n in sorted(names):
            print(f"  - {n}")

    if data.get("truncated"):
        print("\n⚠️ Nota: resultado truncado (hay más items).")


def print_columns(search_payload: Dict[str, Any]) -> None:
    data = search_payload.get("data", {})
    results = data.get("results", [])

    if not results:
        print("No se encontraron columnas.")
        return

    # Normalmente viene: [{"name": "fecha", "table": "emae", "schema": "public"}, ...]
    by_table = defaultdict(list)
    for r in results:
        schema = r.get("schema", "public")
        table = r.get("table", "unknown")
        col = r.get("name", "")
        by_table[(schema, table)].append(col)

    # Mostrar solo tablas relevantes (ej: las que contienen "emae")
    for (schema, table), cols in sorted(by_table.items()):
        print(f"\n{schema}.{table}")
        for c in sorted(set(cols)):
            print(f"  - {c}")

    if data.get("truncated"):
        print("\n⚠️ Nota: resultado truncado (hay más items). Probá afinar el query.")


def print_sql_result(sql_payload: Dict[str, Any]) -> None:
    data = sql_payload.get("data", {})
    rows: List[Dict[str, Any]] = data.get("rows", [])
    count = data.get("count", 0)

    print(f"Filas devueltas: {count}\n")

    if not rows:
        print("(sin filas)")
        return

    # Mostrar keys como columnas
    cols = list(rows[0].keys())
    # ancho simple
    widths = {c: max(len(str(c)), max(len(str(r.get(c, ""))) for r in rows[:20])) for c in cols}

    # header
    header = " | ".join(str(c).ljust(widths[c]) for c in cols)
    sep = "-+-".join("-" * widths[c] for c in cols)
    print(header)
    print(sep)

    # rows (limit display)
    for r in rows[:20]:
        line = " | ".join(str(r.get(c, "")).ljust(widths[c]) for c in cols)
        print(line)

    if len(rows) > 20:
        print("\n… (mostrando primeras 20 filas)")


async def main():
    client = make_client()
    tools = await client.get_tools()

    search = next(t for t in tools if t.name.endswith("search_objects"))
    execute = next(t for t in tools if t.name.endswith("execute_sql"))

    # 1) Tablas que matchean "emae"
    print_title("search_objects | TABLAS que contienen 'emae'")
    raw_tables = await search.ainvoke({"object_type": "table", "query": "emae"})
    tables_payload = _extract_json_from_mcp(raw_tables)
    print_tables(tables_payload)

    # 2) Columnas que matchean "emae"
    print_title("search_objects | COLUMNAS relacionadas a 'emae'")
    raw_cols = await search.ainvoke({"object_type": "column", "query": "emae"})
    cols_payload = _extract_json_from_mcp(raw_cols)
    print_columns(cols_payload)

    # 3) Query simple
    print_title("execute_sql | SELECT 1 AS ok")
    raw_sql = await execute.ainvoke({"sql": "SELECT 1 AS ok;"})
    sql_payload = _extract_json_from_mcp(raw_sql)
    print_sql_result(sql_payload)


if __name__ == "__main__":
    load_dotenv()
    asyncio.run(main())


# Primer prueba pero con resultados sin formatear
"""
import asyncio
from dotenv import load_dotenv
from agent.tools_mcp import make_client

# Este es un ejemplo de cómo usar el cliente MCP para conectarse a DBHub, obtener las tools disponibles y ejecutar una consulta SQL simple usando la tool "execute_sql". Asegúrate de tener la variable de entorno PG_DSN configurada correctamente para que el cliente pueda conectarse a la base de datos.
# Es un test de conectividad: levanto MCP → descubro tools → corro SELECT 1.
async def main():
    client = make_client() # Crea el cliente MCP (y cuando se use, levantará DBHub con npx)
    tools = await client.get_tools() # Obtiene la lista de tools disponibles desde el servidor MCP (DBHub)

    # Buscar tools por nombre (DBHub las expone así)
    search = next(t for t in tools if t.name.endswith("search_objects"))
    execute = next(t for t in tools if t.name.endswith("execute_sql")) # Busca la tool que termina con "execute_sql" (que es la tool para ejecutar consultas SQL en DBHub)

    # 1) Probar search_objects
    # Cambiá "emae" por lo que quieras buscar
    # Ejemplo 1: buscar tablas que contengan “emae”
    print("\n=== search_objects TABLE 'emae' ===")
    tables = await search.ainvoke({"object_type": "table", "query": "emae"})
    print(tables)

    # Ejemplo 2: buscar columnas que contengan “emae”
    print("\n=== search_objects COLUMN 'emae' ===")
    cols = await search.ainvoke({"object_type": "column", "query": "emae"})
    print(cols)

    # 2) Probar execute_sql (sanity)
    print("\n=== execute_sql SELECT 1 ===")
    out = await execute.ainvoke({"sql": "SELECT 1 AS ok;"}) # Invoca la tool "execute_sql" con una consulta SQL simple que devuelve 1 como "ok"
    print(out)

if __name__ == "__main__":
    load_dotenv()
    asyncio.run(main())
"""