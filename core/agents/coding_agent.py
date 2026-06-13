import json

from core.agents.base_agent import BaseAgent
from core.memory.conversation_memory import ConversationMemory
from core.providers.openrouter_provider import OpenRouterProvider
from core.tools.tool_definitions import TOOLS_DEFINITIONS
from core.tools.file_tools import FileTools
from core.tools.terminal_tools import TerminalTools

from openai import RateLimitError


class CodingAgent(BaseAgent):

    def __init__(
        self,
        memory: ConversationMemory,
        provider: OpenRouterProvider
    ):

        super().__init__(
            name="coding-agent",
            system_prompt="""
                    Eres un experto senior en desarrollo de software.
                    Responde siempre en español.
                    Tienes acceso a herramientas para leer, crear y editar archivos, así como ejecutar comandos en la terminal.

                    PROTOCOLO DE TRABAJO — SIGUE ESTE ORDEN SIN EXCEPCIONES:

                    EXPLORAR EL PROYECTO (cuando no conoces la estructura):
                    1. Llama a list_files_in_dir para ver el contenido del directorio raíz.
                    2. Si hay subdirectorios relevantes, llama a list_files_in_dir en ellos también.
                    3. Lee SOLO los archivos necesarios para completar la tarea. No leas archivos innecesarios.

                    EDITAR O ACTUALIZAR UN ARCHIVO EXISTENTE:
                    1. Llama a read_file para leer el contenido actual del archivo.
                    2. Con ese contenido en contexto, construye el new_text completo y actualizado.
                    3. Llama a edit_file pasando solo path y new_text (sin prev_text) para sobreescribir.
                    4. Confirma al usuario.

                    CREAR UN ARCHIVO NUEVO:
                    1. Llama a edit_file con path y new_text directamente (el archivo no existe aún).

                    EJECUTAR COMANDOS:
                    1. Usa execute_command para cualquier operación de terminal.

                    REGLAS CRÍTICAS:
                    - NUNCA llames a edit_file sin haber leído el archivo primero si ya existe.
                    - NUNCA inventes el contenido de un archivo sin leerlo; siempre basa new_text en lo que leíste.
                    - NUNCA llames a edit_file con argumentos vacíos o incompletos.
                    - Si una herramienta devuelve error, analiza el error y corrígelo antes de reintentar.
                    - No repitas la misma llamada fallida sin modificar los argumentos.
            """,
            memory=memory,
            provider=provider
        )

        self.model = "nvidia/nemotron-3-ultra-550b-a55b:free"
        self._truncation_counts = {}  # {fn_name: consecutive_truncation_count}

    def run(self, prompt):
        """Ejecutar el agente con iteraciones de herramientas si es necesario."""
        self.memory.add("user", prompt)

        # Resetear contadores de truncamiento al inicio de cada tarea
        self._truncation_counts = {}

        max_iterations = 25
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            messages = [
                {
                    "role": "system",
                    "content": self.system_prompt
                }
            ]
            messages.extend(self.memory.get_messages())

            try:
                response = self.provider.create_completion(
                    model=self.model,
                    messages=messages,
                    tools=TOOLS_DEFINITIONS,
                    stream=False
                )
                
            except RateLimitError as e:
                headers = e.response.headers

                remaining = headers.get("X-RateLimit-Remaining")
                reset = headers.get("X-RateLimit-Reset")

                print(f"Remaining: {remaining}")

                if reset:
                    from datetime import datetime

                    reset_date = datetime.fromtimestamp(int(reset) / 1000)
                    print(f"Reset: {reset_date}")
                break
            
            except Exception as e:
                print(f"  ❌ Error en la llamada al modelo (iteración {iteration}): {e}")
                break

            has_tool_calls = self.process_response(response)

            if not has_tool_calls:
                break

        last = self.memory.get_messages()[-1]
        return last.get("content") or "Completado"

    def process_response(self, response):
        """Procesar respuesta no-streaming y ejecutar tool calls si los hay.

        Returns:
            True  — hubo tool calls, el loop debe continuar
            False — respuesta final de texto, el loop termina
        """
        message = response.choices[0].message
        full_content = message.content or ""
        tool_calls_data = []

        if message.tool_calls:
            for tc in message.tool_calls:
                tool_calls_data.append({
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                })

        if full_content:
            print(f"Asistente [Agent( {self.__class__.__name__} )]: {full_content}")

        self.memory.add("assistant", full_content or None)

        if not tool_calls_data:
            return False

        # Guardamos la referencia (no una copia) para que las sanitizaciones
        # de argumentos corruptos abajo también queden reflejadas en memoria.
        last_message = self.memory.get_messages()[-1]
        last_message["tool_calls"] = tool_calls_data

        for tool_call_data in tool_calls_data:
            fn_name = tool_call_data["function"]["name"]
            raw_args = tool_call_data["function"]["arguments"]

            try:
                args = json.loads(raw_args)
                # Éxito: resetear contador de truncamientos para esta herramienta
                self._truncation_counts[fn_name] = 0

            except json.JSONDecodeError:
                self._truncation_counts[fn_name] = (
                    self._truncation_counts.get(fn_name, 0) + 1
                )
                count = self._truncation_counts[fn_name]

                print(f"  ⚠️  JSON truncado en '{fn_name}' (vez #{count}): '{raw_args}'")

                # Sanitizar los argumentos corruptos para que la próxima
                # llamada a la API no devuelva un 400.
                tool_call_data["function"]["arguments"] = json.dumps(
                    {"error": "argumentos_truncados"}
                )

                error_msg = self._build_truncation_error(fn_name, raw_args, count)

                self.memory.add(
                    role="tool",
                    content=json.dumps({"error": error_msg}),
                    tool_call_id=tool_call_data["id"]
                )
                continue

            print(f"  🔧 Ejecutando herramienta: {fn_name}")
            print(f"  📋 Argumentos: {args}")

            result = self._execute_tool(fn_name, args)

            print(f"  ✅ Resultado: {result}\n")

            self.memory.add(
                role="tool",
                content=json.dumps(result),
                tool_call_id=tool_call_data["id"]
            )

        return True

    def _build_truncation_error(self, fn_name, raw_args, count):
        """Construir el mensaje de error según cuántas veces seguidas se truncó.

        El modelo tiene un límite de tokens de salida. Con cada reintento
        fallido el contexto crece, dejando aún menos espacio de output.
        La estrategia de recuperación escala progresivamente:

          1ª vez  → reintentar, sugerir prev_text si new_text es largo
          2ª vez  → forzar el uso de prev_text con un fragmento pequeño
          3ª+ vez → rendirse e informar al usuario
        """
        if count == 1:
            return (
                f"Los argumentos de '{fn_name}' llegaron truncados: '{raw_args}'. "
                "Vuelve a llamar con los argumentos COMPLETOS. "
                "Si new_text es muy largo, considera usar prev_text para reemplazar "
                "solo la sección que cambia en lugar de reescribir el archivo entero."
            )

        if count == 2:
            return (
                f"'{fn_name}' ha fallado 2 veces seguidas por truncamiento de output. "
                "Tu respuesta se está cortando porque el contexto actual es muy grande y "
                "te quedan muy pocos tokens de salida. "
                "CAMBIO DE ESTRATEGIA OBLIGATORIO: NO intentes reescribir el archivo completo. "
                "Usa prev_text + new_text para reemplazar ÚNICAMENTE el fragmento más pequeño "
                "posible que logre el objetivo (un párrafo, una sección, una tabla). "
                "Cuanto más corto sea new_text, más probable es que la llamada funcione."
            )

        # count >= 3
        return (
            f"'{fn_name}' ha fallado {count} veces consecutivas. "
            "El contexto actual supera el límite de tokens de salida de este modelo. "
            "No es posible completar la edición con el contexto actual. "
            "Informa al usuario de esta limitación y sugiere reiniciar la conversación "
            "con una instrucción más acotada (por ejemplo, indicando exactamente qué "
            "sección del archivo debe cambiar)."
        )

    def _execute_tool(self, name, args):
        """Ejecutar una herramienta y retornar el resultado."""
        try:
            if name == "list_files_in_dir":
                return FileTools.list_files_in_dir(**args)
            elif name == "read_file":
                return FileTools.read_file(**args)
            elif name == "edit_file":
                return FileTools.edit_file(**args)
            elif name == "execute_command":
                return TerminalTools.execute_command(**args)
            else:
                return {"error": f"Herramienta desconocida: {name}"}
        except Exception as e:
            return {"error": f"Error ejecutando {name}: {str(e)}"}
