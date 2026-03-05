import asyncio
from dotenv import load_dotenv
from agent.tools_mcp import make_client

async def test():
    load_dotenv()
    client = make_client()
    tools = await client.get_tools()
    execute = next(t for t in tools if t.name.endswith("execute_sql"))
    
    sql = """
    WITH base AS (
      SELECT
        e.fecha,
        EXTRACT(YEAR FROM e.fecha AT TIME ZONE 'UTC') AS anio,
        EXTRACT(MONTH FROM e.fecha AT TIME ZONE 'UTC') AS mes,
        to_char(e.fecha AT TIME ZONE 'UTC', 'YYYY-MM') AS periodo,
        d.sector,
        e.id_sector,
        e.valor::numeric AS valor
      FROM emae e
      JOIN dicc_emae d ON d.id_sector = e.id_sector
      WHERE d.sector ILIKE '%Agricultura, ganadería, caza y silvicultura%'
    ),
    ytd AS (
      SELECT
        id_sector,
        periodo,
        SUM(valor) OVER (PARTITION BY id_sector, anio ORDER BY mes ASC) as sum_ytd
      FROM base
    ),
    lagged AS (
      SELECT
        b.periodo,
        b.sector,
        b.valor,
        LAG(b.valor) OVER (PARTITION BY b.id_sector ORDER BY b.periodo ASC) as v_prev,
        LAG(b.valor, 12) OVER (PARTITION BY b.id_sector ORDER BY b.periodo ASC) as v_prev_ia,
        y.sum_ytd,
        LAG(y.sum_ytd, 12) OVER (PARTITION BY b.id_sector ORDER BY b.periodo ASC) as sum_ytd_prev
      FROM base b
      JOIN ytd y ON b.id_sector = y.id_sector AND b.periodo = y.periodo
    )
    SELECT
      periodo,
      sector,
      round(((valor / v_prev) - 1) * 100, 3) AS var_mensual_pct,
      round(((valor / v_prev_ia) - 1) * 100, 3) AS var_interanual_pct,
      round(((sum_ytd / sum_ytd_prev) - 1) * 100, 3) AS var_acumulada_pct
    FROM lagged
    ORDER BY periodo DESC
    LIMIT 12;
    """
    res = await execute.ainvoke({"sql": sql})
    
    from agent.run_orchestrated import extract_json, rows_from_payload
    payload = extract_json(res)
    rows = rows_from_payload(payload)
    for r in rows:
        print(r)

if __name__ == "__main__":
    asyncio.run(test())
