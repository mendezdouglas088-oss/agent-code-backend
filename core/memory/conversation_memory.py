class ConversationMemory:

    def __init__(self):
        self.messages = []

    def add(self, role, content=None, tool_call_id=None):
        """Agregar mensaje al historial.
        
        Args:
            role: 'user', 'assistant', 'tool', o un dict con la estructura completa
            content: contenido del mensaje (opcional si role es un dict)
            tool_call_id: ID de la tool call (solo para role='tool')
        """
        # Si role es un dict, agregarlo directamente
        if isinstance(role, dict):
            self.messages.append(role)
        else:
            message = {
                "role": role,
                "content": content
            }
            if tool_call_id:
                message["tool_call_id"] = tool_call_id
            self.messages.append(message)

    def get_messages(self):
        return self.messages

    def clear(self):
        self.messages.clear()