# CompactWitness · Guia

**CI com Node** · [Use a verificação separada](node/README.pt-BR.md#ci). A demonstração testa os próprios exemplos e termina com zero se detectar a perda prevista.

[English](GUIDE.md)

## Escolha uma linguagem

Na pasta extraída, execute uma das linhas da tabela. Os exemplos funcionam sem instalação de pacotes, acesso à rede ou chave de API.

| Ambiente | Primeiro teste | Mesmo exemplo de perda |
|---|---|---|
| Python 3.10+ | `python carrycheck.py retained.json` | `python carrycheck.py shared.json` |
| Node 24 | `node node/demo.mjs` | `node node/shared.mjs` |

Os dois comandos da última coluna terminam com **código 1** de propósito. Em [shared.json](shared.json), o assistente cita uma instrução que saiu da mensagem de sistema. A regra 2 detecta a perda na etapa 1. A regra 1 perde o texto na etapa 2. Ambas voltam na etapa 3. As perdas anteriores continuam registradas. Veja o [guia do Node](node/README.pt-BR.md) para testar sua função.

Uma decisão pode ser invertida mesmo que o marcador permaneça. Teste a ação resultante em separado. Guarde uma cópia independente do início e use Unicode válido, inclusive em sequências de escape no JSON. Os exemplos usam dados sintéticos.

Descubra em qual resumo uma instrução desapareceu, mesmo que volte no fim da conversa. O verificador compara texto localmente. Não exige conta, chave de API ou instalação de bibliotecas para o uso básico.

## Experimente

Abra um terminal na pasta extraída com Python 3.10 ou mais recente.

```sh
python carrycheck.py retained.json
python carrycheck.py demo.json
python carrycheck.py --help
```

O primeiro exemplo termina com código 0. No segundo, a regra 2 desaparece na etapa 2 e volta na 3. A saída 1 é intencional. Se você comparar apenas a primeira e a última etapa, essa perda passa despercebida.

## Teste seu histórico

Use uma conversa sintética. Em `rules`, defina os marcadores que precisam sobreviver. Em `snapshots`, inclua a lista inicial de mensagens e uma lista depois de cada redução. Todos os marcadores precisam existir no estado inicial. O relatório numera as regras a partir de 1 e as etapas a partir de 0.

- [demo.json](demo.json) verifica trechos literais em qualquer mensagem.
- [roles.json](roles.json) distingue a instrução de sistema de uma citação do assistente. Quando uma regra usa `role`, cada mensagem deve conter apenas `role` e `content`, ambos textos. Os nomes dos papéis precisam coincidir.
- [quoted.json](quoted.json) usa `"match": "exact"` para comparar a mensagem inteira, incluindo espaços. Uma citação no mesmo papel pode enganar a busca padrão por trecho.

## Integração contínua

Para verificar três reduções após o estado inicial, execute `python carrycheck.py --expect-steps 3 demo.json`. Para ler da entrada padrão, use `--jsonl --expect-steps 2 -` com linhas como estas.

```jsonl
{"rules":["[[revisar]]"]}
["[[revisar]]"]
[]
["[[revisar]]"]
```

O código 2 indica entrada inválida ou contagem divergente. Defina a contagem pelo plano de teste. Ela não identifica uma linha ausente substituída por uma duplicata. Verifique também se o processo que produz os dados terminou com sucesso.

A ferramenta não confirma obediência, equivalência semântica ou ausência de instruções contraditórias. Evite armazenar conversas reais no Git. O modo JSON lê o arquivo inteiro. O modo JSONL mantém o estado das regras e a lista de transições entre leituras.

## Verificações

Execute `python -B -m unittest -v`. Três testes opcionais usam LangChain e quatro usam Pydantic AI. Para este exemplo, entre na pasta `node` antes de seguir o guia específico do Node. O [guia em inglês](GUIDE.md) explica os exemplos com LangChain e toolturn-check.

## Detectar uma etapa perdida e substituída por outra

Execute `python carrycheck.py --jsonl --indexed --expect-steps 2 indexed.jsonl`. O [exemplo](indexed.jsonl) passa mesmo com mensagens repetidas. Troque o número da etapa 1 por 0 e o comando encerra com código 2 sem emitir relatório.

Numere cada etapa **no momento da captura**, antes do transporte. Mantenha o cabeçalho de regras. Cada linha seguinte deve conter apenas `step` (inteiro sequencial começando em zero) e `messages` (lista de mensagens). Em Python use `check_lines(stream, indexed=True, expected_steps=2)`. Defina a contagem pelo plano para detectar cortes no fim. Confira separadamente o código de saída do produtor. Renumerar na chegada esconde lacunas. Conteúdo incorreto com numeração válida pode passar.

## Pydantic AI

Teste opcional com Python 3.14 e pydantic-ai-slim 2.84.0 já instalado. Execute na pasta extraída. O exemplo usa duas chamadas locais a FunctionModel, sem provedor. Não use históricos reais neste exemplo.

```sh
python pydantic_example.py
python pydantic_example.py --system-prompt
```

A política de exemplo mantém apenas as duas últimas mensagens. A primeira execução preserva a regra nas instruções ativas e sai com 0. A segunda guarda a regra na primeira mensagem de sistema, que sai da janela. A resposta anterior ainda cita o texto, por isso a regra 1 passa. A regra 2 exige a origem correta, acusa perda na etapa 1 e o processo sai com 1.

Para testar sua política, substitua apenas a função last_two em [pydantic_example.py](pydantic_example.py). O exemplo registra o que chega ao modelo local. Usa info.instructions uma vez por chamada, sem reaproveitar instruções antigas do histórico. Só aceita partes de texto simples. Os dois modos são cenários distintos, sem equivalência geral entre instruções e mensagens de sistema. O teste não avalia a decisão do modelo nem o formato enviado por um provedor.

## Confira o processo que gera os dados na CI

Use esta opção quando o programa que exporta o histórico puder falhar depois de escrever todas as linhas. O verificador que recebe apenas os dados pela entrada padrão não vê o código de saída desse programa.

```sh
python check_producer.py 2 sample_producer.py
python check_producer.py 2 sample_producer.py --fail
```

O primeiro comando sai com 0. No segundo, o programa envia as mesmas linhas e depois sai com 17. A verificação sai com 2, sem imprimir um relatório de sucesso. Uma execução completa com perda de marcador sai com 1, mesmo se houver recuperação.

Troque [sample_producer.py](sample_producer.py) por um script Python **de confiança**. Use a contagem prevista no plano de teste. Envie as regras e as etapas numeradas pela saída padrão, como em [indexed.jsonl](indexed.jsonl). Os argumentos adicionais vão direto ao script, que recebe suas permissões, diretório de trabalho e ambiente. Revise o código antes de executá-lo e não passe segredos nos argumentos. A verificação descarta a saída de erro do script, fecha a entrada padrão e aguarda até 60 segundos pelo processo direto. Use um único processo sem filhos que herdem a saída padrão. Defina também um limite de tempo no serviço de CI. Para depurar, rode o script separadamente com dados sintéticos.

## A próxima chamada mudou?

Na pasta extraída, rode `python check_actions.py 2 actions.json`. O [exemplo sintético](actions.json) termina com 1. A instrução de sistema sobrevive a todas as reduções, mas a prévia pede inglês na etapa 1. A recuperação posterior não apaga a divergência. O exemplo só lê dados. Nenhuma ferramenta ou modelo é executado.

Para adaptar, defina uma pergunta fixa e escreva as chamadas esperadas de forma independente antes de testar. No início e depois de cada redução, faça a mesma pergunta em uma cópia com ferramentas simuladas. Registre as chamadas em ordem antes do envio, só com nome e argumentos decodificados. Use uma lista vazia se nenhuma chamada for permitida. Não acrescente a pergunta ao histórico salvo. Registre as mensagens anteriores à pergunta, começando pela etapa 0. O número no comando é a quantidade planejada de reduções.

O código 0 exige que as duas verificações passem. O código 1 indica marcador ausente ou chamadas inesperadas. O código 2 indica entrada inválida. O relatório omite textos e argumentos, mas o arquivo de entrada os contém. Use dados sintéticos. Uma divergência na etapa 0 já existia antes da redução. A ordem das chaves de objetos é ignorada, a ordem das listas importa e 1, 1.0 e true são distintos após a leitura do JSON. Este exemplo estrito não avalia equivalência de texto livre nem demonstra a causa da mudança.

O comando lê argumentos decimais sem arredondamento binário. Ele considera 1.0 e 1e0 iguais, mas distingue 1.0 de 1.0000000000000001 e diferencia o zero decimal negativo do positivo. Em Python, use json.loads com parse_float=Decimal e object_pairs_hook=unique do carrycheck. Dígitos descartados antes da captura não podem ser recuperados. Expoentes fora do intervalo aceito retornam código 2.

## Teste sua função sem montar um registro à mão

Rode `python probe_example.py` para simular o conflito acima (saída 1). Depois rode `python probe_example.py --fixed` com os mesmos resumos e uma prévia que respeita o idioma definido pelo sistema (saída 0). Os dois comandos funcionam sem rede.

Em [probe_example.py](probe_example.py), substitua as duas funções locais. Chame `observe(history, budgets, reduce, probe, rules, expected)` com uma lista não vazia de limites. A função síncrona de redução devolve as mensagens de texto da etapa seguinte. A função de verificação recebe uma cópia separada no início e após cada redução. Devolva as chamadas propostas em ordem, sem executá-las. Defina o resultado esperado de forma independente. Uma divergência no índice 0 já existia antes da redução. Na CI, confira `report["ok"]` e deixe as exceções reprovarem o teste.

Use funções locais confiáveis, determinísticas e síncronas com dados sintéticos simples. A verificação roda uma vez a mais que a quantidade de limites. A cópia não impede efeitos externos nem evita que a função registre seus dados de entrada. O teste não avalia o comportamento de um modelo real.

### Comparação opcional com LangChain

Com langchain-core 1.9.6 disponível, rode `python langchain_probe.py`. Esta [demonstração de quatro casos](langchain_probe.py) imprime uma linha JSON por caso e termina com código zero mesmo com as divergências intencionais. Na CI, importe run e verifique o campo ok do retorno. A função real trim_messages conta mensagens neste exemplo. A prévia é simulada. Sem preservar o sistema, o marcador desaparece na etapa 2, mas um lembrete do usuário mascara a mudança até a etapa 3. Preservando o sistema, uma função que ignora essa regra muda a prévia nas etapas 2 e 3 mesmo com o texto intacto. Só a combinação de preservar e seguir a regra passa nas duas verificações.
