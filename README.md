# Chatbot Económico (MVP) — EMAE + MCP (DBHub) + PostgreSQL

Este proyecto es un **MVP (Minimum Viable Product)** de un chatbot económico en terminal que consulta una base de datos PostgreSQL **a través de un servidor MCP**.

📌 Por ahora el MVP:
- usa **MCP DBHub** (Bytebase) para conectarse a PostgreSQL y ejecutar queries (`execute_sql`)
- usa **SQL templates controlados** (no hay LLM todavía)
- responde en **texto simple** (formato “humano”)
- sirve para validar el flujo completo: **Pregunta → SQL → DB → Respuesta**

Más adelante se integrará un **LLM** para interpretación avanzada de preguntas y/o generación de SQL con guardrails.

---

## 🧠 Conceptos clave del flujo

### ¿Quién genera el SQL?
En este MVP:
- El **código Python** decide la intención (router simple) y selecciona un **template SQL**.
- El **MCP (DBHub)** NO genera SQL: solo expone herramientas para:
  - ejecutar SQL (`execute_sql`)
  - explorar esquema (`search_objects`)

### ¿Qué hace el MCP en este proyecto?
- DBHub se levanta vía `npx`
- Se conecta a tu PostgreSQL usando un DSN
- Expone tools MCP (ej: `execute_sql`) que tu app consume usando `langchain_mcp_adapters`

---

## 📁 Estructura del proyecto
```
project/
agent/
init.py
tools_mcp.py
app.py
guardrails.py
prompts.py
settings.py
queries/
init.py
emae.py
formatters/
init.py
emae.py
scripts/
test_emae.py
tests/
golden_questions.json
.vscode/
mcp.json
.env
requirements.txt
```

### ¿Qué hace cada archivo?

#### `agent/__init__.py`
Marca `agent/` como **paquete** de Python para permitir imports del tipo:
```py
from agent.tools_mcp import make_client
agent/tools_mcp.py

Crea el cliente MCP con MultiServerMCPClient y levanta DBHub por npx usando el DSN (PG_DSN).

agent/app.py

Chatbot MVP en terminal:

recibe preguntas

clasifica intención con un router simple

elige SQL template

ejecuta SQL vía MCP (execute_sql)

formatea salida en texto simple

agent/queries/emae.py

Templates SQL del dominio EMAE:

último dato general (emae_variaciones)

último dato por sector (emae + dicc_emae)

ranking top/bottom por variación mensual (calculado con LAG)

agent/formatters/emae.py

Convierte rows (resultado SQL) a texto simple:

resumen general

top/bottom (top 3 y bottom 3)

top sectores por nivel

agent/scripts/test_emae.py

Scripts manuales de prueba para validar queries y salida, sin “chat”.

tests/golden_questions.json

Conjunto de preguntas “golden” para testear consistencia del MVP y, más adelante, del LLM.

.vscode/mcp.json

Config opcional para usar MCP desde VS Code (chat/tools).
👉 No es obligatorio para correr el chatbot en terminal, pero es útil para pruebas dentro de VS Code.

.env

Variables sensibles (NO subir a GitHub). Ejemplo:

PG_DSN=postgres://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
✅ Requisitos

Python 3.12.x (recomendado)

Node.js + npx (para ejecutar DBHub)

Acceso a la base PostgreSQL remota

🔧 Instalación (Python)
1) Crear entorno virtual

Desde la raíz del proyecto:

python3.12 -m venv .venv
source .venv/bin/activate
python --version
2) Instalar dependencias
pip install -U pip
pip install -r requirements.txt
🔌 Configurar DSN (.env)

Crear archivo .env en la raíz:

PG_DSN=postgres://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require

⚠️ No subas este archivo a GitHub.

🐘 MCP DBHub (Bytebase) — cómo se usa

Este proyecto levanta DBHub automáticamente desde Python usando:

command: npx

args: ["-y", "@bytebase/dbhub@latest", "--transport", "stdio", "--dsn", PG_DSN]

Eso significa que no hace falta Docker para DBHub en este MVP.
(En el futuro se puede correr DBHub como servicio HTTP para evitar procesos duplicados.)

📌 Tools MCP utilizadas:

execute_sql: ejecutar consultas SQL

search_objects: explorar metadatos del esquema (tablas, columnas, etc.)

▶️ Ejecutar el chatbot MVP
python -m agent.app

Vas a ver un prompt tipo:

🤖 Chat EMAE (MVP) — escribí 'salir' para terminar
👤 Pregunta:
💬 Ejemplos de preguntas para probar el MVP

Podés escribir en la terminal:

Último dato general (EMAE variaciones)

"Último dato general del EMAE"

"Variación mensual e interanual del último mes"

"Dame el último dato de variación"

Ranking de sectores (suben/bajan)

"Ranking de sectores"

"Top sectores que subieron y bajaron"

"¿Qué sectores bajaron más este mes?"

Sectores por nivel (top por valor)

"Último dato por sector"

"Sectores del EMAE"

"Mostrame los sectores con mayor valor"

🧪 Ejecutar scripts de prueba (opcional)
python -m agent.scripts.test_emae
📌 Estado actual

✅ MVP funcionando (router simple + templates SQL + MCP execute_sql + output simple)

🚧 Próximo paso:

Integrar LLM para interpretación avanzada (y/o generación de SQL) con guardrails


===============================================================
## 🧠 Orquestador (Agent Manager)

Responsabilidades:

- Identificar intención

- Elegir dominio (emae, salario, ipi, etc.)

- Elegir modo:

template si hay query preparada  

free_sql si no hay 

- Pasar la pregunta al mini-agente correcto

- Unificar respuesta (texto simple)

## 🧰 Mini-agente (por tabla/dominio)

Ej: EmaeAgent
Responsabilidades:

Conocer:

- tablas del dominio (emae, emae_variaciones, dicc_emae)
- columnas
- definiciones (“valor” es nivel, no variación)

Tener:

- templates ya probados
- reglas de guardrail específicas
- formateadores específicos (texto simple)
===============================================================
# Modelos:

## ✅ Recomendación práctica (y barata)

- Orquestador: modelo pequeño/rápido (porque solo clasifica + decide)

- Mini-agentes (especialmente SQL libre): modelo más capaz (porque ahí está el razonamiento duro)

## 📌 Por qué:

- El router hace tareas tipo clasificación → no necesita tantos parámetros.

- Generar SQL correcto + entender schema + evitar errores → sí necesita potencia.

Regla simple

- Orquestador: “cerebro administrativo” → chico y constante

- Mini-agente SQL libre: “cerebro técnico” → grande o mejor modelo

===============================================================

## A) agent/orchestrator/schema.py

- Qué hace: define el “contrato” JSON que el orquestador siempre devuelve.

## B) agent/orchestrator/router.py

- Qué hace: recibe la pregunta del usuario y devuelve un RouteDecision (JSON).
Hoy usa reglas; (lo reemplazamos por LLM).

## C) agent/sql/guardrails.py
- Qué hace: bloquea SQL peligroso y fuerza LIMIT si falta.

## D) agent/domains/emae/agent.py
Qué hace: es tu “mini-agente experto” en EMAE:

- conoce templates
- puede (en el futuro) generar SQL libre con LLM
- formatea respuesta

## E) agent/run_orchestrated.py
Qué hace: reemplaza el app.py anterior para usar:

- orquestador (JSON)
- dominio EMAE
- guardrails
- MCP execute_sql
- respuesta texto simple

===============================================================
# ¿Qué hace esto en tu arquitectura actual? 🧠

✅ Orchestrator

te devuelve siempre un JSON estándar como:

{
  "domain": "emae",
  "mode": "template",
  "intent": "ranking_top_bottom",
  "sector": null,
  "limit": 20
}

✅ EmaeAgent

- recibe intent + params y elige un SQL template seguro

✅ Guardrails

- aseguran “solo SELECT” + “un statement” + “sin palabras peligrosas” + “con LIMIT”

✅ MCP (DBHub)

- solo ejecuta SQL, como hasta ahora

================================================================================
# MODELOS ELEGIGOS PARA LOS AGENTES
- Orquestador (rápido) en Groq → solo clasifica y devuelve JSON (domain/mode/intent/params).

- Mini-agente EMAE (más “pesado”) local → genera SQL libre cuando haga falta, usando gpt-oss:20b (asumo que te referías a ese “GPT2-20B”, porque el modelo disponible es gpt-oss-20b).

- MCP DBHub sigue igual: solo ejecuta SQL.

- Además, Groq + LangChain tiene integración directa vía langchain-groq.

================================================================================
# IMPLEMENTACION
## Instalar dependencias

pip install -U langchain langchain-core pydantic python-dotenv
pip install -U langchain-groq langchain-ollama

- langchain-groq = orquestador (Groq)
- langchain-ollama = mini-agente local (Ollama)

# Variables de entorno (.env)

- Agregá (además de tu PG_DSN):
GROQ_API_KEY=...
GROQ_MODEL=llama-3.3-70b-versatile
OLLAMA_MODEL=gpt-oss:20b

Ollama (para gpt-oss:20b)
- (Asegurate de tener Ollama corriendo y bajá el modelo:)
ollama pull gpt-oss:20b

================================================================================
# 1) Archivos nuevos / modificados ✅
## A) NUEVO — agent/orchestrator/llm_router.py
- Qué hace: usa Groq para devolver un JSON válido según tu RouteDecision.

## B) NUEVO — agent/domains/emae/llm_sql.py
- Qué hace: mini-agente EMAE con ChatOllama que genera SQL libre (solo SQL) cuando el orquestador manda mode="free_sql".

## C) MODIFICAR — agent/run_orchestrated.py
- Qué cambia: ahora el router principal es el LLM (Groq); y si mode="free_sql" usa el mini-agente EMAE para generar SQL libre, luego lo pasa por guardrails y ejecuta con MCP.

================================================================================
¿Qué hace exactamente esta arquitectura? 🧠
✅ Orquestador (Groq, rápido)

- No toca la DB.
- No genera SQL.
- Solo devuelve JSON del estilo:

{ "domain":"emae", "mode":"template", "intent":"ranking_top_bottom", "year":2024, "limit":20 }
✅ Mini-agente EMAE (gpt-oss:20b, “pesado”)

- Solo se usa si mode="free_sql".
- Genera SQL libre pero limitado a tablas EMAE (por prompt).
- Luego tu guardrail lo bloquea si intenta algo peligroso.

✅ MCP DBHub

- Ejecuta SQL (como hasta ahora) con execute_sql
- No “piensa”, no arma SQL.

¿Qué conviene que sea “más grande”? 📌

Tu decisión es correcta:
- Orquestador: modelo más chico/rápido (Groq) ✅
- Mini-agentes: modelo más capaz (20B) ✅
Porque lo “difícil” es generar SQL correcto con contexto (y ahí conviene potencia). El orquestador solo clasifica.

================================================================================
Probar ▶️
python -m agent.run_orchestrated