# CompactWitness

[English](README.md)

**O agente guardou a instrução ou só uma citação dela?** Confira o que desaparece quando o histórico da conversa é reduzido. O relatório mostra em qual etapa um marcador sumiu e quando voltou.

## Teste sem internet

Escolha uma linha e rode os comandos separadamente na raiz do projeto. Você só precisa do Python ou do Node. Os exemplos dispensam pacotes extras, modelo e chave de API.

| Ambiente | Controle válido · saída 0 | Perda de instrução · saída 1 |
| --- | --- | --- |
| Python 3.10+ | `python carrycheck.py retained.json` | `python carrycheck.py shared.json` |
| Node 24 | `node node/check.mjs` | `node node/shared.mjs` |

Os dois comandos da direita leem [a mesma conversa](shared.json). Uma regra procura o texto em qualquer mensagem. A outra exige a mensagem original do sistema.

| Etapa | O que restou | Texto em qualquer mensagem | Regra de sistema |
| --- | --- | --- | --- |
| 0 | Instrução original | Presente | Presente |
| 1 | O assistente cita a instrução | Presente | **Perdida** |
| 2 | Histórico vazio | **Perdido** | Ausente |
| 3 | A mensagem do sistema retorna | Restaurado | Restaurada |

O relatório registra as mudanças. Recuperar a instrução depois não apaga a perda. A saída 1 é intencional nesse exemplo. A saída 2 do verificador Python indica que você precisa conferir o comando ou a entrada.

## Teste seu código

- **Históricos salvos ou JSON Lines** · [Guia em Python](GUIDE.pt-BR.md). Informe a quantidade de etapas esperada para detectar uma execução interrompida.
- **Função de redução em memória** · [Guia do Node](node/README.pt-BR.md#ci). Use o comando de CI. A demonstração só testa os próprios exemplos.
- **A decisão mudou mesmo com o texto preservado** · Rode `python probe_example.py` e depois `python probe_example.py --fixed`. A [prévia local](probe_example.py) troca o idioma na etapa 1 da primeira execução. Nenhuma ferramenta é acionada.

Use dados sintéticos. O relatório omite a conversa, mas seus arquivos e funções podem expor o conteúdo. A verificação literal não avalia o sentido de uma paráfrase nem prevê se um modelo real seguirá a instrução.

[Testes e contribuições](CONTRIBUTING.md) · [Licença MIT](LICENSE)
