import json

from core.agents.base_agent import BaseAgent
from core.tools.tool_definitions import TOOLS_DEFINITIONS
from core.tools.file_tools import FileTools
from core.tools.terminal_tools import TerminalTools


class CodingAgent(BaseAgent):

    def __init__(
        self,
        memory,
        provider
    ):

        super().__init__(
            name="coding-agent",
            system_prompt="""
Eres un experto desarrollador de software.
Responde siempre en español.
Tienes acceso a herramientas para leer, crear y editar archivos, así como ejecutar comandos en la terminal.

PROTOCOLO DE TRABAJO IMPORTANTE:
1. Cuando el usuario pida leer o editar un archivo, LEE el archivo UNA SOLA VEZ para comprender su contenido
2. INMEDIATAMENTE DESPUÉS, ejecuta la acción solicitada (edit_file, execute_command, etc.) con los parámetros correctos
3. NO HAGAS LOOPS infinitos leyendo el mismo archivo múltiples veces
4. Una vez completada la acción, confirma al usuario que se realizó exitosamente

REGLA DE ORO: Una lectura → Una acción. Sin lecturas repetidas.
            """,
            memory=memory,
            provider=provider
        )

        self.model = "nvidia/nemotron-3-ultra-550b-a55b:free"

    def run(self, prompt):
        """Ejecutar el agente con iteraciones de herramientas si es necesario."""
        # Agregar el mensaje del usuario al historial
        self.memory.add("user", prompt)
        
        # Loop para manejar múltiples iteraciones de herramientas
        max_iterations = 5
        iteration = 0
        
        while iteration < max_iterations:
            iteration += 1
            
            # Construir mensajes
            messages = [
                {
                    "role": "system",
                    "content": self.system_prompt
                }
            ]
            
            messages.extend(self.memory.get_messages())
            
            # Llamar al proveedor con herramientas
            response = self.provider.create_completion(
                model=self.model,
                messages=messages,
                tools=TOOLS_DEFINITIONS,
                stream=True
            )
            
            # Procesar stream
            has_tool_calls = self.process_stream_response(response)
            
            # Si no hay tool calls, terminar
            if not has_tool_calls:
                break
        
        # Retornar el último mensaje del asistente
        return self.memory.get_messages()[-1]["content"] or "Completado"
    
    def process_stream_response(self, stream):
        """Procesar respuesta con streaming en tiempo real.
        
        Consume COMPLETAMENTE el stream iterando todos los chunks,
        muestra el contenido en tiempo real, y retorna si hay tool calls.
        
        Args:
            stream: Iterator de chunks del streaming
        
        Returns:
            True si se ejecutó una herramienta (hay más iteraciones)
            False si es respuesta final (termina la conversación)
        """
        # Acumular el contenido y tool calls del stream
        full_content = ""
        tool_calls_data = []
        stream_finished = False
        
        print("Asistente: ", end="", flush=True)
        
        # Consumir COMPLETAMENTE el stream
        for chunk in stream:
            # Verificar si hay delta.content (texto)
            if chunk.choices[0].delta.content:
                delta_content = chunk.choices[0].delta.content
                full_content += delta_content
                print(delta_content, end="", flush=True)  # Mostrar en tiempo real
            
            # Verificar si hay tool calls
            if chunk.choices[0].delta.tool_calls:
                for tool_call_chunk in chunk.choices[0].delta.tool_calls:
                    index = tool_call_chunk.index
                    
                    # Inicializar o recuperar tool call
                    while len(tool_calls_data) <= index:
                        tool_calls_data.append({
                            "id": "",
                            "type": "function",
                            "function": {
                                "name": "",
                                "arguments": ""
                            }
                        })
                    
                    current = tool_calls_data[index]
                    
                    # Acumular datos del tool call
                    if hasattr(tool_call_chunk, 'id') and tool_call_chunk.id:
                        current["id"] = tool_call_chunk.id
                    if hasattr(tool_call_chunk.function, 'name') and tool_call_chunk.function.name:
                        current["function"]["name"] = tool_call_chunk.function.name
                    if hasattr(tool_call_chunk.function, 'arguments') and tool_call_chunk.function.arguments:
                        current["function"]["arguments"] += tool_call_chunk.function.arguments
        
        print()  # Nueva línea después del streaming
        stream_finished = True
        
        # Agregar contenido del asistente al historial
        if full_content:
            self.memory.add("assistant", full_content)
        
        # ¿Hay tool calls?
        if not tool_calls_data:
            return False  # ✅ Respuesta final, no hay herramientas
        
        # Agregar tool calls al último mensaje del asistente
        last_message = self.memory.get_messages()[-1]
        last_message["tool_calls"] = tool_calls_data
        
        # Procesar tool calls
        for tool_call_data in tool_calls_data:
            fn_name = tool_call_data["function"]["name"]
            
            try:
                args = json.loads(tool_call_data["function"]["arguments"])
            except json.JSONDecodeError:
                print(f"  ⚠️  Error parseando argumentos de {fn_name}: '{tool_call_data['function']['arguments']}'")
                args = {}
            
            print(f"  🔧 Ejecutando herramienta: {fn_name}")
            print(f"  📋 Argumentos: {args}")
            
            # Ejecutar la herramienta
            result = self._execute_tool(fn_name, args)
            
            print(f"  ✅ Resultado: {result}\n")
            
            # Agregar resultado de herramienta al historial
            self.memory.add(
                role="tool",
                content=json.dumps(result),
                tool_call_id=tool_call_data["id"]
            )
        
        return True  # ✅ Hubo tool calls, necesita otra iteración
    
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
