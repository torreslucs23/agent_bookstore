# Ambientes virtuais e gerenciamento de dependências

Um ambiente virtual isola as dependências de um projeto Python do restante
do sistema, evitando que bibliotecas de projetos diferentes entrem em
conflito de versão. Sem isolamento, instalar um pacote globalmente pode
quebrar silenciosamente outro projeto que dependia de uma versão diferente
dele.

A forma nativa é o módulo `venv`, incluído na biblioteca padrão:

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
pip install fastapi
```

Cada ambiente virtual tem seu próprio interpretador e seu próprio conjunto de
pacotes instalados, listado tipicamente em `requirements.txt` (gerado com
`pip freeze`) ou declarado em `pyproject.toml`. Ferramentas mais modernas
como `uv` e `poetry` vão além do `venv`: resolvem e travam versões de forma
determinística (lockfile), instalam pacotes de forma muito mais rápida e
gerenciam o próprio interpretador Python. O importante, independentemente da
ferramenta, é nunca instalar dependências de projeto no Python global e
sempre versionar o arquivo de lock junto com o código, para que qualquer
pessoa (ou o servidor de produção) reproduza exatamente o mesmo ambiente.
