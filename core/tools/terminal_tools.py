import subprocess


class TerminalTools:

    @staticmethod
    def execute_command(command, cwd="."):
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding="utf-8",      # ← forzar UTF-8 en lugar del encoding del sistema (CP1252 en Windows)
                errors="replace",      # ← si hay bytes indecodificables, reemplazar con ? en vez de explotar
                timeout=30,            # ← evitar que un comando cuelgue indefinidamente
            )

            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
            }

        except subprocess.TimeoutExpired:
            return {"error": "El comando excedió el tiempo límite de 30 segundos"}

        except Exception as e:
            return {"error": str(e)}