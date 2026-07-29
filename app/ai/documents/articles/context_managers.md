# Context managers e o bloco `with`

Context managers gerenciam a aquisição e a liberação de um recurso ao redor
de um bloco de código, garantindo que a limpeza aconteça mesmo se uma
exceção for lançada. O exemplo mais comum é abrir arquivos:

```python
with open("dados.txt") as arquivo:
    conteudo = arquivo.read()
# o arquivo é fechado automaticamente aqui, mesmo se read() falhar
```

Um objeto se torna um context manager implementando os métodos `__enter__` e
`__exit__`. `__enter__` roda no início do bloco `with` e pode retornar um
valor (o que vem depois do `as`); `__exit__` roda ao final, recebendo
informações de uma eventual exceção, e pode suprimi-la retornando `True`.

Para casos simples, o módulo `contextlib` evita escrever uma classe inteira:
o decorator `@contextlib.contextmanager` transforma uma função geradora com
um único `yield` em um context manager, onde o código antes do `yield` é o
`__enter__` e o código depois (geralmente dentro de um `try/finally`) é o
`__exit__`. Context managers são usados para arquivos, conexões de banco de
dados, locks de threading, transações e qualquer recurso que precise de um
"abrir/fechar" simétrico e confiável.
