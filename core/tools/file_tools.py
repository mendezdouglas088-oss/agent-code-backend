import os


class FileTools:

    @staticmethod
    def list_files_in_dir(directory="."):

        try:
            return {
                "files": os.listdir(directory)
            }

        except Exception as e:
            return {
                "error": str(e)
            }

    @staticmethod
    def read_file(path):

        try:
            with open(path, encoding="utf-8") as f:
                return {"content": f.read()}

        except Exception as e:
            return {"error": str(e)}
        
    @staticmethod
    def edit_file(path, new_text, prev_text=""):
        try:
            existed = os.path.exists(path)
            
            if existed:
                if not prev_text:
                    return {"error": f"El archivo {path} ya existe. Especifica 'prev_text' (texto a reemplazar) para editarlo."}
                
                file_read = FileTools.read_file(path)
                if "error" in file_read:
                    return file_read
                content = file_read["content"]
                if prev_text not in content:
                    return {"error": f"Texto '{prev_text}' no encontrado en el archivo"}
                content = content.replace(prev_text, new_text)
            else:
                dir_name = os.path.dirname(path)
                if dir_name:
                    os.makedirs(dir_name, exist_ok=True)
                content = new_text

            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

            action = "editado" if existed else "creado"
            return {"success": f"Archivo {path} {action} exitosamente"}
        except Exception as e:
            return {"error": f"Error al crear o editar el archivo {path}: {str(e)}"}