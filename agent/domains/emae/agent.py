from typing import Optional
from agent.queries.emae import (
    last_general_variaciones,
    last_by_sector,
    last_sector_ranking_top_bottom,
    sector_time_series,
)

def sql_for_intent(intent: str, *, sector: Optional[str] = None, limit: int = 10, year: Optional[int] = None) -> str:
    if intent == "last_general":
        return last_general_variaciones()

    if intent == "ranking_top_bottom":
        return last_sector_ranking_top_bottom()

    if intent == "top_by_level":
        if year:
            return f"""
            WITH last_in_year AS (
              SELECT max(fecha) AS fecha
              FROM emae
              WHERE EXTRACT(YEAR FROM fecha) = {int(year)}
            )
            SELECT
              to_char(e.fecha::date, 'YYYY-MM') AS periodo,
              d.sector,
              round(e.valor::numeric, 3) AS valor
            FROM emae e
            JOIN dicc_emae d ON d.id_sector = e.id_sector
            WHERE e.fecha = (SELECT fecha FROM last_in_year)
            ORDER BY e.valor DESC
            LIMIT {int(limit)};
            """.strip()

        return last_by_sector(limit=limit)

    if intent == "list_sectors":
        return """
        SELECT DISTINCT sector
        FROM dicc_emae
        ORDER BY sector;
        """.strip()

    if intent == "sector_time_series":
        if not sector:
            raise ValueError("Falta 'sector' para intent sector_time_series")
        return sector_time_series(sector=sector, limit=limit)

    raise ValueError(f"Intent EMAE no soportado: {intent}")