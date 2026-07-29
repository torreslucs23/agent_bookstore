# List comprehensions em Python

List comprehensions são a forma mais idiomática de criar listas em Python a
partir de outra sequência. A sintaxe básica é
`[expressao for item in iteravel if condicao]`. Por exemplo,
`quadrados = [n ** 2 for n in range(10)]` cria uma lista com os quadrados de
0 a 9, e `pares = [n for n in range(20) if n % 2 == 0]` filtra apenas os
números pares.

Comparadas a um laço `for` tradicional com `append`, list comprehensions
costumam ser mais curtas, mais legíveis e um pouco mais rápidas, porque o
Python otimiza a criação da lista internamente. O mesmo padrão existe para
outros tipos: dict comprehensions (`{k: v for k, v in pares}`) e set
comprehensions (`{n for n in valores}`).

Um cuidado importante: se a expressão ou a condição ficarem muito longas ou
aninhadas (várias cláusulas `for` juntas), a legibilidade cai bastante — nesse
caso vale voltar para um laço `for` explícito. Uma alternativa para
transformações preguiçosas, sem criar a lista inteira em memória, são as
generator expressions, que usam a mesma sintaxe mas com parênteses em vez de
colchetes: `(n ** 2 for n in range(10))`.
