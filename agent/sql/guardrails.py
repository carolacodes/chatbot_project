import re

FORBIDDEN = [
    r"\binsert\b", r"\bupdate\b", r"\bdelete\b", r"\bdrop\b", r"\balter\b",
    r"\bcreate\b", r"\btruncate\b", r"\bgrant\b", r"\brevoke\b",
    r"\bcopy\b", r"\bdo\b", r"\bcall\b", r"\bpg_sleep\b",
]

def ensure_single_statement(sql: str) -> str:
    s = sql.strip()
    # permite un ; final, pero no múltiples statements
    if s.count(";") > 1:
        raise ValueError("SQL inválido: múltiples statements detectados.")
    return s

def forbid_dangerous(sql: str) -> str:
    s = sql.lower()
    for pat in FORBIDDEN:
        if re.search(pat, s):
            raise ValueError(f"SQL bloqueado por guardrail: patrón prohibido ({pat}).")
    return sql

def ensure_select_only(sql: str) -> str:
    s = sql.strip().lower()
    if not s.startswith("select") and not s.startswith("with"):
        raise ValueError("SQL inválido: solo se permiten SELECT o WITH.")
    return sql

def ensure_limit(sql: str, default_limit: int = 200) -> str:
    s = sql.strip()
    # si ya tiene LIMIT (case-insensitive), no tocar
    if re.search(r"\blimit\b\s+\d+", s, flags=re.IGNORECASE):
        return s
    # agregar limit al final (si termina con ;)
    if s.endswith(";"):
        s = s[:-1].rstrip()
        return f"{s}\nLIMIT {default_limit};"
    return f"{s}\nLIMIT {default_limit};"

def apply_guardrails(sql: str, default_limit: int = 200) -> str:
    sql = ensure_single_statement(sql)
    sql = forbid_dangerous(sql)
    sql = ensure_select_only(sql)
    sql = ensure_limit(sql, default_limit=default_limit)
    return sql