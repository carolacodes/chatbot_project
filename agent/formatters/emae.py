from typing import Any, Dict, List


def _num(x: Any) -> float | None:
    """Convierte strings/números a float, o None si no se puede."""
    if x is None:
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def format_last_general(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "No encontré datos en emae_variaciones."

    r = rows[0]
    periodo = r.get("periodo") or r.get("fecha") or "N/A"
    var_m = _num(r.get("var_mensual") or r.get("variacion_mensual"))
    var_i = _num(r.get("var_interanual") or r.get("variacion_interanual"))

    parts = [f"📅 Período: {periodo}"]
    if var_m is not None:
        parts.append(f"📈 Variación mensual: {var_m:.3f}%")
    if var_i is not None:
        parts.append(f"📆 Variación interanual: {var_i:.3f}%")

    return "\n".join(parts)


def format_top_bottom(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "No encontré datos para ranking de sectores."

    # Separar TOP y BOTTOM
    top = [r for r in rows if str(r.get("grupo", "")).upper() == "TOP"]
    bottom = [r for r in rows if str(r.get("grupo", "")).upper() == "BOTTOM"]
    periodo = (rows[0].get("periodo") or "N/A")

    def line(r: Dict[str, Any]) -> str:
        sector = r.get("sector", "N/A")
        pct = _num(r.get("variacion_mensual_pct"))
        if pct is None:
            return f"- {sector}"
        sign = "⬆️" if pct > 0 else "⬇️"
        return f"- {sign} {sector}: {pct:.3f}%"

    # Mostrar solo top 3 y bottom 3 para no spamear
    top3 = top[:3]
    bot3 = bottom[:3]

    out = [f"📅 Período: {periodo}"]

    if top3:
        out.append("\n🏆 Top 3 sectores que más subieron (m/m):")
        out.extend(line(r) for r in top3)
    else:
        out.append("\n🏆 No hubo sectores con variación mensual positiva en el período.")

    if bot3:
        out.append("\n📉 Top 3 sectores que más bajaron (m/m):")
        out.extend(line(r) for r in bot3)

    return "\n".join(out)


def format_last_by_sector(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "No encontré datos por sector en emae."

    periodo = rows[0].get("periodo") or rows[0].get("fecha") or "N/A"
    out = [f"📅 Período: {periodo}", "\n📊 Ranking de Sectores (Variación Mensual):"]
    for r in rows[:10]:
        sector = r.get("sector", "N/A")
        valor = _num(r.get("var_mensual_pct"))
        if valor is None:
            out.append(f"- {sector}: (sin datos de variación)")
        else:
            out.append(f"- {sector}: {valor:.3f}%")
    return "\n".join(out)