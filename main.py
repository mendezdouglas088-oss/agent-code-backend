from openai import OpenAI, RateLimitError, BadRequestError
import time
from dotenv import load_dotenv
from agent import Agent
import os

load_dotenv()

print("Mi primer agente de IA")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENAI_API_KEY"),
)
agent = Agent()

while True:
    user_input = input("Tú: ").strip()
    
    #Validaciones
    if not user_input:
        continue
    
    if user_input.lower() in ("salir", "exit", "bye", "sayonara"):
        print("Hasta luego!")
        break
    
    #Agregar nuestro mensaje al historial
    agent.messages.append({"role": "user", "content": user_input})
    
    while True:
        try:
            response = client.chat.completions.create(
                model="nvidia/nemotron-3-ultra-550b-a55b:free",
                messages=agent.messages,
                tools=agent.tools,
                stream=True,
            )
        except RateLimitError as e:
            print(f"⚠️  Rate limit alcanzado: {e}")
            print("Esperando 60 segundos antes de reintentar...")
            time.sleep(60)
            continue  # reintenta
        
        except BadRequestError as e:
            print(f"⚠️  Bad request: {e}")
            break
        
        except Exception as e:
            print(f"⚠️  Error inesperado: {e}")
            break
        
        # Procesar respuesta con streaming
        called_tool = agent.process_stream_response(response)

        if not called_tool:
            break  # ✅ Salir cuando no hay más tool calls
    