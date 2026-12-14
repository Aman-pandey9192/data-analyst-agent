import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30_000),  # give up after 30 seconds
)

# Your model first, then backups
MODELS = list(dict.fromkeys([
    os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
]))
TRY_NEXT = ("429", "503", "404", "RESOURCE_EXHAUSTED", "UNAVAILABLE", "timed out")


def ask(prompt):
    problem = ""
    for model in MODELS:
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            print(f"Answered by {model}")
            return response.text
        except Exception as error:
            if not any(word in str(error) for word in TRY_NEXT):
                raise
            problem = f"{model}: {str(error)[:150]}"
            print("Skipping", problem)
    # the RESOURCE_EXHAUSTED label makes the app stop retrying
    raise RuntimeError(f"RESOURCE_EXHAUSTED: all models busy or out of quota. {problem}")


if __name__ == "__main__":
    print(ask("Reply with exactly: Gemini connected"))