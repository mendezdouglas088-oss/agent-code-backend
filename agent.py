import os
import json
import subprocess

class Agent:
    def __init__(self):
        self.setup_tools()
        self.messages = [
            {"role": "system", "content": "Eres un asistente útil que habla español y eres muy conciso con tus respuestas"}
        ]
    
    def setup_tools(self):
        self.tools = [
            {
                "type": "function",
                "function": {                          # ✅ envuelto en "function"
                    "name": "list_files_in_dir",
                    "description": "Lista los archivos que existen en un directorio dado (por defecto es el directorio actual)",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "directory": {
                                "type": "string",
                                "description": "Directorio para listar (opcional). Por defecto es el directorio actual"
                            }
                        },
                        "required": []
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "read_file",
                    "description": "Lee el contenido de un archivo en una ruta especificada",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "La ruta del archivo a leer"
                            }
                        },
                        "required": ["path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "edit_file",
                    "description": "Edita el contenido de un archivo reemplazando prev_text por new_text. Crea el archivo si no existe.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "La ruta del archivo a editar"},
                            "prev_text": {"type": "string", "description": "El texto que se va a buscar para reemplazar"},
                            "new_text": {"type": "string", "description": "El texto que reemplazará a prev_text"}
                        },
                        "required": ["path", "new_text"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_command",
                    "description": "Ejecuta un comando en la terminal y devuelve la salida",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "El comando a ejecutar en la terminal"
                            },
                            "cwd": {
                                "type": "string",
                                "description": "Directorio de trabajo (opcional). Por defecto es el directorio actual"
                            }
                        },
                        "required": ["command"]
                    }
                }
            }
        ]

    def list_files_in_dir(self, directory="."):
        print("  ⚙️ Herramienta llamada: list_files_in_dir")
        try:
            return {"files": os.listdir(directory)}
        except Exception as e:
            return {"error": str(e)}

    def read_file(self, path):
        print("  ⚙️ Herramienta llamada: read_file")
        try:
            with open(path, encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            return f"Error al leer el archivo {path}"

    def edit_file(self, path, new_text, prev_text=""):
        print("  ⚙️ Herramienta llamada: edit_file")
        try:
            existed = os.path.exists(path)
            if existed and prev_text:
                content = self.read_file(path)
                if prev_text not in content:
                    return f"Texto '{prev_text}' no encontrado en el archivo"
                content = content.replace(prev_text, new_text)
            else:
                dir_name = os.path.dirname(path)
                if dir_name:
                    os.makedirs(dir_name, exist_ok=True)
                content = new_text

            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

            action = "editado" if existed and prev_text else "creado"
            return f"Archivo {path} {action} exitosamente"
        except Exception as e:
            return f"Error al crear o editar el archivo {path}"

    def execute_command(self, command, cwd="."):
        print("  ⚙️ Herramienta llamada: execute_command")
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",      # ← fuerza UTF-8 en lugar de CP1252
                errors="replace"       # ← reemplaza caracteres inválidos con ? en vez de crashear
            )
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"error": "Comando excedió el tiempo límite (30s)"}
        except Exception as e:
            return {"error": str(e)}

    def process_response(self, response):
        # ✅ Formato Chat Completions
        message = response.choices[0].message

        # Agregar mensaje del asistente al historial
        self.messages.append(message)

        # ¿Hay tool calls?
        if not message.tool_calls:
            print(f"Asistente: {message.content}")
            return False

        for tool_call in message.tool_calls:
            fn_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)

            print(f"  - El modelo considera llamar a la herramienta {fn_name}")
            print(f"  - Argumentos: {args}")

            if fn_name == "list_files_in_dir":
                result = self.list_files_in_dir(**args)
            elif fn_name == "read_file":
                result = self.read_file(**args)
            elif fn_name == "edit_file":
                result = self.edit_file(**args)
            elif fn_name == "execute_command":
                result = self.execute_command(**args)
            else:
                result = f"Herramienta desconocida: {fn_name}"

            # ✅ Formato correcto para tool result en Chat Completions
            self.messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

        return True