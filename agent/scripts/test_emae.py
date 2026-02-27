import asyncio
import json
from dotenv import load_dotenv
from agent.tools_mcp import make_client

def extract_json(result):
    if isinstance(result, list) and result and isinstance(result[0], dict) and "text" in result[0]:
        return json.loads(result[0]["text"])
    return {"success": False, "raw": result}

def print_rows(payload):
    data = payload.get("data", {})
    rows = data.get("rows", [])
    if not rows:
        print("(sin filas)")
        return
    for r in rows:
        print(r)

async def main():
    client = make_client()
    tools = await client.get_tools()
    execute = next(t for t in tools if t.name.endswith("execute_sql"))

    # Test 1: Último dato general (emae_variaciones)
    sql1 = """
    SELECT
    to_char(fecha::date, 'YYYY-MM') AS periodo,
    round(variacion_mensual::numeric, 3) AS var_mensual,
    round(variacion_interanual::numeric, 3) AS var_interanual
    FROM emae_variaciones
    ORDER BY fecha DESC
    LIMIT 1;
    """.strip()

    # Test 2 ver ultimos datos por sector
    sql2 = """
    SELECT
    to_char(e.fecha::date, 'YYYY-MM') AS periodo,
    d.sector,
    round(e.valor::numeric, 3) AS valor
    FROM emae e
    JOIN dicc_emae d ON d.id_sector = e.id_sector
    WHERE e.fecha = (SELECT max(fecha) FROM emae)
    ORDER BY e.valor DESC
    LIMIT 10;
    """.strip()

    # TEST 3 Top 10 sectores que más subieron y más bajaron (último mes)
    sql3 = """
    WITH series AS (
    SELECT
        e.fecha::date AS fecha,
        e.id_sector,
        d.sector,
        e.valor::numeric AS valor,
        LAG(e.valor::numeric) OVER (PARTITION BY e.id_sector ORDER BY e.fecha) AS valor_prev
    FROM emae e
    JOIN dicc_emae d ON d.id_sector = e.id_sector
    ),
    calc AS (
    SELECT
        to_char(fecha, 'YYYY-MM') AS periodo,
        id_sector,
        sector,
        valor,
        valor_prev,
        CASE
        WHEN valor_prev IS NULL OR valor_prev = 0 THEN NULL
        ELSE (valor / valor_prev - 1) * 100
        END AS var_mensual_pct
    FROM series
    ),
    last_period AS (
    SELECT max(periodo) AS periodo
    FROM calc
    ),
    top10 AS (
    SELECT
        periodo,
        sector,
        round(valor, 3) AS valor,
        round(valor_prev, 3) AS valor_mes_anterior,
        round(var_mensual_pct, 3) AS variacion_mensual_pct,
        'TOP' AS grupo
    FROM calc
    WHERE periodo = (SELECT periodo FROM last_period)
        AND var_mensual_pct IS NOT NULL
        AND var_mensual_pct > 0
    ORDER BY var_mensual_pct DESC
    LIMIT 10
    )
    SELECT * FROM top10

    UNION ALL

    SELECT * FROM (
    SELECT
        c.periodo,
        c.sector,
        round(c.valor, 3) AS valor,
        round(c.valor_prev, 3) AS valor_mes_anterior,
        round(c.var_mensual_pct, 3) AS variacion_mensual_pct,
        'BOTTOM' AS grupo
    FROM calc c
    WHERE c.periodo = (SELECT periodo FROM last_period)
        AND c.var_mensual_pct IS NOT NULL
        AND c.var_mensual_pct < 0
        AND c.sector NOT IN (SELECT sector FROM top10)
    ORDER BY c.var_mensual_pct ASC
    LIMIT 10
    ) bottom10;
    """.strip()

    #PRINT TEST 1
    raw1 = await execute.ainvoke({"sql": sql1})
    payload = extract_json(raw1)
    print("\n=== Último dato general (emae_variaciones) ===")
    print_rows(payload)

    #PRINT TEST 2
    raw2 = await execute.ainvoke({"sql": sql2})
    payload2 = extract_json(raw2)
    print("\n=== Ver el último dato por sector (emae) ===")
    print_rows(payload2)

    #PRINT TEST 3
    raw3 = await execute.ainvoke({"sql": sql3})
    payload3 = extract_json(raw3)
    print("\n=== Top 10 sectores que más subieron y más bajaron (último mes) ===")
    print_rows(payload3)

if __name__ == "__main__":
    load_dotenv()
    asyncio.run(main())