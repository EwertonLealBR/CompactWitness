# Contributing to CompactWitness

Use a fresh checkout. The core tests run offline without third-party packages. From the project root, run the suite for your changes.

| Scope | Command |
|---|---|
| Python | `python -B -m unittest discover -v` |
| Node 24 | `node --test node/audit.test.mjs node/ci.test.mjs` |
| Both runtimes | `python -B verify_examples.py` |

The last command checks six examples against their expected reports and exit codes. It should exit zero. Without optional packages, three LangChain tests and four Pydantic AI tests are skipped. For those integrations, describe the versions you tested. See the [Python guide](GUIDE.md) and [Node guide](node/README.md).

For a regression, use a small synthetic input. Include the expected first loss, the actual result and a passing control. Keep credentials, customer data, real conversations and private paths out of issues and patches. Describe any assistance used and how you checked the result.

## Contribuições em português

Rode na raiz os comandos da tabela para os ambientes que alterou. O último exige Python e Node, confere seis exemplos e deve terminar com código zero. Sem os pacotes opcionais, três testes do LangChain e quatro do Pydantic AI ficam de fora. Para essas integrações, informe as versões testadas. Consulte os guias de [Python](GUIDE.pt-BR.md) e [Node](node/README.pt-BR.md).

Use um exemplo pequeno com dados inventados. Informe a primeira perda esperada, o resultado observado e um controle que passa. Não publique credenciais, dados de clientes, conversas reais nem caminhos privados. Explique que tipo de ajuda usou e como conferiu o resultado.
