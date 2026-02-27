import os
from langchain_mcp_adapters.client import MultiServerMCPClient

#Creacion de cliente para conectar con el servidor MCP de dbhub, utilizando la variable de entorno PG_DSN para la conexión a la base de datos.
def make_client():
    dsn = os.getenv("PG_DSN") #buscamos conexion string de la base de datos en la variable de entorno PG_DSN
    if not dsn:
        raise ValueError("Falta PG_DSN en .env")

    return MultiServerMCPClient(
        {
            "postgres-dbhub": {
                "transport": "stdio",
                "command": "npx",
                "args": ["-y", "@bytebase/dbhub@latest", "--transport", "stdio", "--dsn", dsn],
            }
        }
    )