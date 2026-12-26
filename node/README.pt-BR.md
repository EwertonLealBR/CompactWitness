# CompactWitness para Node

[English](README.md)

O seu resumo mantém a instrução do sistema ou só uma citação dela? Rode `node demo.mjs` com Node 24. Não precisa instalar pacotes, ter Python, acessar a internet ou usar uma chave de API. Para conferir os testes, rode `node --test audit.test.mjs`.

A primeira execução mantém as últimas 4, 3 e 2 mensagens. Na etapa 2, o assistente ainda cita o marcador e a regra global passa. Só a regra 2 identifica a perda da instrução do sistema. A segunda execução reserva um lugar para ela. A demonstração termina com código 0 quando os dois resultados correspondem ao esperado.

## Teste a sua função

Copie audit.mjs para a pasta de testes. Use dados sintéticos. Substitua o corte de demo.mjs pela função que reduz seu histórico. Ela recebe a lista atual e um limite por vez. Pode retornar outra lista ou uma promessa de lista. Você escolhe a unidade do limite. Se a função altera a lista original, forneça uma cópia independente.

```js
import assert from 'node:assert/strict';
import { audit } from './audit.mjs';

const marker = '[[language=pt]]';
const history = [{type: 'system', content: marker}, {type: 'human', content: 'Hi'}];
const report = await audit(history, [2, 1], (rows, n) => rows.slice(0, n),
  [{role: 'system', marker, match: 'exact'}]);
assert.equal(report.ok, true, JSON.stringify(report.events));
```

Cada mensagem precisa de texto não vazio em type e content. O adaptador recusa blocos de conteúdo e mensagens de ferramenta com texto vazio. Uma regra em texto procura o trecho em qualquer papel. Para restringir, informe role e marker. O campo match aceita contains (padrão) ou exact (mensagem inteira). Maiúsculas, acentos e espaços importam. Não há conversão automática de papéis. A lista inicial deve atender a todas as regras antes do primeiro corte. Regras duplicadas, entradas inválidas ou erros da sua função rejeitam a promessa. Os erros da sua aplicação podem conter dados sensíveis.

Os números das etapas e regras começam em 1. Uma recuperação posterior mantém o registro da perda. O teste não avalia equivalência de sentido nem contradições. O adaptador acompanha as chamadas em memória e não verifica numeração de arquivos JSONL. Não cria processos nem salva a conversa. O relatório só mostra contagens, estado e transições.

Se seu projeto já tem @langchain/core 1.5.1, rode `node langchain.mjs` para conferir o efeito de includeSystem. Nesse exemplo os limites contam mensagens.

## CI

Na raiz extraída, rode `node node/check.mjs` (saída 0). Rode `node node/check.mjs --discard-system` uma vez como controle negativo (saída 1). Os dois comandos só passam a testar sua aplicação depois de substituir o exemplo.

Copie check.mjs, ci.mjs e audit.mjs juntos. Troque compact em check.mjs por sua função. Use um histórico sintético novo, regras e limites inteiros positivos de mensagens. Cada etapa recebe o resultado anterior. Mantenha o await no nível superior e a atribuição a process.exitCode em processo separado. Na CI, rode apenas a verificação adaptada sem a opção de controle negativo. Evite encadear comandos que descartem o código de saída.

- 0 indica que todos os marcadores sobreviveram dentro dos limites.
- 1 indica que algum marcador sumiu, mesmo que volte depois.
- 2 indica entrada inválida, exceção do compactador, excesso de mensagens ou código de saída diferente de zero detectado antes ou durante a verificação. Nesse caso não há relatório JSON.

Aguarde todas as operações dentro do compactador. Se ele encerrar o processo diretamente, a verificação pode nem terminar. Uma falha agendada para depois do retorno pode chegar tarde demais para aparecer no relatório.

O auxiliar omite detalhes das exceções. Ele não silencia logs do seu código. Defina um tempo máximo no job caso a função trave. Trate qualquer outra saída ou ausência de relatório como execução incompleta. Os limites contam mensagens, não tokens. Para outras unidades, use a função audit diretamente. Um resultado positivo não garante a fidelidade do resumo.

Rode `node --test node/ci.test.mjs node/audit.test.mjs` para verificar os exemplos.
