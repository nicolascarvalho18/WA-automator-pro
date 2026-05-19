import urllib.request
import json

url = "https://api.groq.com/openai/v1/chat/completions"
api_key = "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"

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

payload = {
    "model": "llama-3.3-70b-versatile",
    "messages": [
        {"role": "user", "content": "Olá, teste rápido de conexão."}
    ],
    "temperature": 0.7
}

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers=headers,
    method="POST"
)

print("Enviando requisição de teste para a API da Groq...")
try:
    with urllib.request.urlopen(req, timeout=10) as response:
        print("Status Code:", response.getcode())
        res_data = json.loads(response.read().decode('utf-8'))
        print("Sucesso! Resposta da IA:")
        print(res_data["choices"][0]["message"]["content"])
except urllib.error.HTTPError as e:
    print(f"Erro HTTP da Groq: {e.code} - {e.reason}")
    print("Detalhes do erro retornado pela Groq:")
    print(e.read().decode('utf-8'))
except Exception as e:
    print("Erro inesperado de rede:", str(e))
