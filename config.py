import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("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")
)