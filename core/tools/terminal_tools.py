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
                text=True
            )

            return {
                "stdout": result.stdout,
                "stderr": result.stderr
            }

        except Exception as e:

            return {
                "error": str(e)
            }