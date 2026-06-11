from core.tools.file_tools import FileTools
from core.tools.terminal_tools import TerminalTools


class ToolRegistry:

    def __init__(self):

        self.tools = {
            "list_files_in_dir": FileTools.list_files_in_dir,
            "read_file": FileTools.read_file,
            "edit_file": FileTools.edit_file,
            "execute_command": TerminalTools.execute_command
        }

    def execute(self, name, args):

        return self.tools[name](**args)