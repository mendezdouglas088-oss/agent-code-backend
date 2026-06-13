"""Definiciones de herramientas en formato JSON Schema para OpenRouter."""


TOOLS_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "list_files_in_dir",
            "description": (
                "Lista los archivos y carpetas que existen en un directorio dado. "
                "Úsala para explorar la estructura del proyecto antes de leer archivos."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Directorio a listar (opcional). Por defecto es el directorio actual (.)"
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
            "description": (
                "Lee el contenido completo de un archivo. "
                "DEBES llamar a esta herramienta antes de editar cualquier archivo existente."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Ruta del archivo a leer"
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
            "description": (
                "Crea un archivo nuevo o sobreescribe uno existente. "
                "Si el archivo ya existe, DEBES haber llamado read_file primero "
                "para basar new_text en el contenido actual. "
                "Pasa solo path y new_text; no uses prev_text salvo que necesites "
                "reemplazar un fragmento específico dentro del archivo."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Ruta del archivo a crear o editar"
                    },
                    "new_text": {
                        "type": "string",
                        "description": (
                            "Contenido completo y final del archivo. "
                            "Debe estar basado en el contenido leído previamente con read_file."
                        )
                    },
                    "prev_text": {
                        "type": "string",
                        "description": (
                            "Opcional. Fragmento exacto a reemplazar dentro del archivo. "
                            "Úsalo solo si quieres editar una sección específica en lugar de "
                            "sobreescribir el archivo completo."
                        )
                    }
                },
                "required": ["path", "new_text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": "Ejecuta un comando en la terminal/consola del sistema",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Comando a ejecutar (ej: 'python script.py', 'npm install')"
                    },
                    "cwd": {
                        "type": "string",
                        "description": "Directorio de trabajo. Por defecto es el directorio actual (.)"
                    }
                },
                "required": ["command"]
            }
        }
    }
]
