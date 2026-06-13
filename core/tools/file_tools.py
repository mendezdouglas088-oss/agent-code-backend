import os


class FileTools:

    @staticmethod
    def list_files_in_dir(directory="."):
        try:
            return {"files": os.listdir(directory)}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def read_file(path):
        try:
            with open(path, encoding="utf-8") as f:
                # Normalizar CRLF → LF para que el modelo siempre trabaje con \n
                content = f.read().replace("\r\n", "\n").replace("\r", "\n")
            return {"content": content}
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def edit_file(path, new_text, prev_text=""):
        """Crea o edita un archivo.

        - Si el archivo NO existe: lo crea con new_text.
        - Si el archivo existe y se pasa prev_text: reemplaza prev_text por new_text.
        - Si el archivo existe y NO se pasa prev_text: sobreescribe el archivo completo
          con new_text (útil cuando el modelo ya tiene el contenido nuevo completo).
        """
        try:
            existed = os.path.exists(path)

            if existed:
                file_read = FileTools.read_file(path)
                if "error" in file_read:
                    return file_read
                content = file_read["content"]

                if prev_text:
                    # Normalizar prev_text también por si el modelo lo construyó con \r\n
                    prev_text_norm = prev_text.replace("\r\n", "\n").replace("\r", "\n")
                    if prev_text_norm not in content:
                        return {
                            "error": (
                                f"Texto a reemplazar no encontrado en {path}. "
                                "Usa read_file primero para obtener el contenido exacto "
                                "y luego vuelve a llamar edit_file con prev_text correcto."
                            )
                        }
                    content = content.replace(prev_text_norm, new_text)
                else:
                    # Sin prev_text → sobreescribir completo
                    content = new_text
            else:
                dir_name = os.path.dirname(path)
                if dir_name:
                    os.makedirs(dir_name, exist_ok=True)
                content = new_text

            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)

            action = "editado" if existed else "creado"
            return {"success": f"Archivo {path} {action} exitosamente"}

        except Exception as e:
            return {"error": f"Error al crear o editar el archivo {path}: {str(e)}"}
