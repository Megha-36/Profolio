import os
import ssl
import urllib.request
import json
import certifi

SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def load_env(path=".env"):
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

API_KEY = os.environ.get("OPENROUTER_API_KEY")
API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.3-70b-instruct"


def ask(prompt, history=None):
    if not API_KEY:
        raise RuntimeError("Please set the OPENROUTER_API_KEY environment variable.")

    messages = list(history) if history else []

    context = None
    try:
        from rag import retrieve_context

        context = retrieve_context(prompt)
    except Exception:
        context = None

    if context:
        messages.insert(
            0,
            {
                "role": "system",
                "content": (
                    "Use the provided context to answer the question accurately when "
                    "it is relevant. If the context does not answer the question, "
                    "answer from your own knowledge.\n\n" + context
                ),
            },
        )

    messages.append({"role": "user", "content": prompt})

    request_payload = {
        "model": MODEL,
        "messages": messages,
    }

    payload_bytes = json.dumps(request_payload).encode("utf-8")

    req = urllib.request.Request(
        API_URL,
        data=payload_bytes,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, context=SSL_CONTEXT) as resp:
        response_data = json.loads(resp.read().decode("utf-8"))

    reply = response_data["choices"][0]["message"]["content"]

    return reply, request_payload, response_data


if __name__ == "__main__":
    user_input = input("You: ")
    print("\nLlama:", ask(user_input))
