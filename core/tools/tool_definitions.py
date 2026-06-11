"""Definiciones de herramientas en formato JSON Schema para OpenRouter."""


TOOLS_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "list_files_in_dir",
            "description": "Lista todos los archivos y carpetas en un directorio",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {
                        "type": "string",
                        "description": "Ruta del directorio. Por defecto es el directorio actual (.)"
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
            "description": "Lee el contenido completo de un archivo",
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
            "description": "Crea un nuevo archivo o edita uno existente reemplazando texto",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Ruta del archivo a crear o editar"
                    },
                    "new_text": {
                        "type": "string",
                        "description": "Nuevo contenido o texto a reemplazar"
                    },
                    "prev_text": {
                        "type": "string",
                        "description": "Texto anterior a reemplazar (si está vacío, se crea nuevo archivo o sobrescribe)"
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
