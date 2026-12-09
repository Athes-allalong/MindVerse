import os, time
from dotenv import load_dotenv
from google import genai
load_dotenv("tutor/.env")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
for m in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]:
    ok, err = 0, ""
    for _ in range(3):
        try:
            client.models.generate_content(model=m, contents="Say hi")
            ok += 1
        except Exception as e:
            err = str(e)[:110]
        time.sleep(3)
    print(f"{m}: {ok}/3 worked  {err}")
