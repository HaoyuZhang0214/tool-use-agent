import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class LLMClient:
       def __init__(self, base_url: str = None, api_key: str = None, model: str = None):
              self.client = OpenAI(
                     base_url = base_url or os.getenv("BASE_URL", None), 
                     api_key = api_key or os.getenv("API_KEY", None), 
                     model = model or os.getenv("MODEL_NAME", None)
              )


       def invoke(self, system_prompt: str, user_prompt: str):
              response = self.client.chat.completions.create(
                     messages = [
                            
                     ]
              )
              return response