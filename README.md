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