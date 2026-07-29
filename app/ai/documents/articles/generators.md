# Generators e a palavra-chave `yield`

Um generator é uma função que produz uma sequência de valores um de cada vez,
pausando sua execução em cada `yield` e retomando de onde parou na próxima
chamada, em vez de calcular e devolver tudo de uma só vez com `return`.

```python
def contar_ate(n):
    atual = 1
    while atual <= n:
        yield atual
        atual += 1

for numero in contar_ate(5):
    print(numero)
```

A grande vantagem é o uso de memória: um generator não guarda a sequência
inteira, então funciona bem para fluxos de dados grandes ou até infinitos
(como ler um arquivo linha a linha ou gerar números indefinidamente). Isso é
chamado de avaliação preguiçosa (lazy evaluation) — os valores só são
computados quando pedidos.

Generators implementam o protocolo de iteradores automaticamente, então
funcionam com `for`, `list()`, `sum()` e qualquer função que espere um
iterável. É possível também enviar valores de volta para dentro do generator
com `.send()`, e encadear generators com `yield from` para delegar parte da
iteração a outro generator, o que é a base de bibliotecas de concorrência
como `asyncio` (via `async def` / `await`, um parente conceitual do
`yield`).
