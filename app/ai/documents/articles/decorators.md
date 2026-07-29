# Decorators em Python

Um decorator é uma função que recebe outra função (ou classe) e retorna uma
versão modificada dela, geralmente adicionando comportamento antes ou depois
da execução original. A sintaxe `@meu_decorator` acima de uma função é
apenas açúcar sintático para `funcao = meu_decorator(funcao)`.

Um exemplo clássico é medir o tempo de execução:

```python
import time
from functools import wraps

def cronometrar(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        inicio = time.perf_counter()
        resultado = func(*args, **kwargs)
        print(f"{func.__name__} levou {time.perf_counter() - inicio:.4f}s")
        return resultado
    return wrapper
```

O `@wraps(func)` do módulo `functools` preserva o nome e a docstring
originais da função decorada, o que evita bugs sutis em ferramentas de
introspecção e depuração. Decorators também podem receber argumentos,
criando uma "fábrica de decorators": uma função externa que recebe os
parâmetros e retorna o decorator de fato. Casos de uso comuns incluem
logging, cache (`functools.lru_cache`), controle de permissões e validação
de entrada em frameworks web como FastAPI e Flask.
