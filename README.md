# Agent Source

Este repositorio es el código basado en el video "Tu primer agente de IA" en el canal Ringa Tech.

## ¿Qué hace el agente?

El agente es un asistente conversacional en español que, además de responder preguntas, puede interactuar directamente con el sistema de archivos y la terminal de tu computadora. Esto lo convierte en un agente capaz de realizar tareas reales, no solo dar respuestas de texto.

### Capacidades

| Herramienta | Descripción |
|---|---|
| `list_files_in_dir` | Lista los archivos de un directorio. Por defecto usa el directorio actual. |
| `read_file` | Lee el contenido completo de cualquier archivo del sistema. |
| `edit_file` | Edita un archivo reemplazando un fragmento de texto, o lo crea desde cero si no existe. |
| `execute_command` | Ejecuta cualquier comando en la terminal y devuelve stdout, stderr y el código de retorno.[NEW] |

### Comportamiento del loop

- El agente mantiene el **historial completo** de la conversación en cada llamada al modelo, lo que le da memoria del contexto.
- Si el modelo decide usar una herramienta, la ejecuta y vuelve a llamar al modelo con el resultado — repitiendo el ciclo hasta obtener una respuesta final.
- Si se alcanza el **rate limit** de la API, espera 60 segundos automáticamente y reintenta sin interrumpir la sesión.
- Para salir escribí: `salir`, `exit`, `bye` o `sayonara`.

## Configuración

Para ejecutar el proyecto es necesario:

- Descargar el repositorio
- Opcional: crear un ambiente virtual
- Instalar las dependencias:
  ```
  pip install -r requirements.txt
  ```
- Crear un archivo `.env` con tu clave de API:
  ```
  OPENAI_API_KEY=XXXXXX
  ```
  > El proyecto usa [OpenRouter](https://openrouter.ai) como proveedor, por lo que la clave debe ser de OpenRouter, no de OpenAI directamente.

## Ejecución

- Activar el ambiente virtual
- Ejecutar `main.py`:
  ```
  python main.py
  ```

## Agradecimientos

El proyecto está basado libremente en la publicación de Thorsten Ball en [Ampcode.com](https://ampcode.com/how-to-build-an-agent).