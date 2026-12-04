"""Verifica o acesso ao modelo com uma mensagem fictícia."""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main():
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Defina GROQ_API_KEY no terminal antes de executar o teste.")

    modelo = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    payload = {
        "model": modelo,
        "messages": [{"role": "user", "content": "Responda apenas: RotaSaúde OK"}],
        "max_completion_tokens": 128,
        "reasoning_effort": "low",
    }
    requisicao = Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(requisicao, timeout=20) as resposta:
            resultado = json.load(resposta)
    except HTTPError as erro:
        status = f"Groq retornou HTTP {erro.code}."
        try:
            detalhe = json.load(erro)["error"]
            mensagem = detalhe["message"].replace(api_key, "[chave omitida]")
        except (ValueError, KeyError, TypeError, AttributeError):
            raise SystemExit(f"{status} A resposta não trouxe um erro JSON da Groq.") from None
        raise SystemExit(f"{status} {mensagem}") from None
    except (URLError, TimeoutError):
        raise SystemExit("Não foi possível conectar à Groq.") from None

    mensagem = resultado["choices"][0]["message"]["content"]
    if not mensagem:
        raise SystemExit("Groq respondeu sem texto. Verifique o modelo selecionado.")
    print(f"Modelo: {resultado['model']}")
    print(mensagem)
    print(f"Tokens usados: {resultado['usage']['total_tokens']}")


if __name__ == "__main__":
    main()
