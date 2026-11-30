# Meu diário de desenvolvimento

[Read in English](DEVELOPMENT_LOG.md)

> **Nota de tradução.** Esta versão em português do Brasil foi traduzida do original em inglês com auxílio de IA.

## Introdução

A ideia surgiu quando pensei em implementar esse recurso no Memop, outro projeto meu. Consultei a documentação e li sobre RAG e suas aplicações. Aprendi a usar um modelo local para selecionar os trechos relevantes do corpus e, em seguida, enviá-los ao Gemini para produzir uma resposta para o usuário.

Comecei com uma pergunta concreta. Se alguém está sem capacete em uma moto em movimento, o que preciso saber antes de sugerir um enquadramento? A partir dessa pergunta, montei um corpus estruturado e comparei quatro formas de recuperar evidências. Experimentei a busca lexical, a semântica, a híbrida e a busca com vínculos entre os trechos. Depois, ensinei o Gemini a pedir mais detalhes quando necessário e criei um avaliador para ver onde o sistema acerta e onde erra.

## Preparação do projeto

- Iniciei o projeto em Python com o `uv` para gerenciar as dependências.
- Escolhi o Gemini por causa da opção gratuita.
- Configurei o `AGENTS.md` para que o Codex atuasse como meu tutor, me ajudasse nas pesquisas e me indicasse onde consultar as fontes.
- Criei o `ROADMAP.md` para manter o foco durante o desenvolvimento.
- Escolhi os dispositivos do Código de Trânsito Brasileiro (CTB) e as fichas do Manual Brasileiro de Fiscalização de Trânsito (MBFT) para os casos de desenvolvimento e salvei os trechos em JSONL.
- Pensei em verificar automaticamente se havia novas versões do CTB e do MBFT, mas deixei isso para depois do MVP.

## Dados

- `passages.jsonl` é a principal referência do projeto. Comecei com dois trechos e cheguei a sete, sendo três dispositivos do CTB e quatro fichas do MBFT. Eles cobrem o uso de capacete por condutores e passageiros, o colete de segurança no transporte remunerado e a proteção ocular.
- `dev.jsonl` e `holdout.jsonl` têm quatro casos fictícios cada. Usei o primeiro para ajustar o sistema e reservei o segundo para testar a configuração escolhida em outros casos. Os arquivos guardam as observações e os gabaritos usados pelo avaliador.
- `corpus.py` carrega os trechos lendo um objeto JSON por linha. Ele confere os campos obrigatórios e os tipos de documento, rejeita IDs duplicados e valida os vínculos das fichas do MBFT com os dispositivos do CTB.
- `__init__.py` carrega o corpus distribuído com o pacote e chama a interface de linha de comando (CLI).

## Os quatro experimentos de busca

Antes de adicionar o Gemini, quis ver qual método encontrava com mais frequência os trechos esperados.

- **Busca lexical.** Compara as palavras da observação com as dos trechos. No meu corpus, esse método teve dificuldade quando a descrição e o trecho legal usavam palavras diferentes para falar da mesma situação.
- **Busca semântica.** Usei o modelo `intfloat/multilingual-e5-small` para transformar trechos e consultas em vetores. Guardei os vetores dos trechos por ID em um dicionário Python e os ordenei por similaridade com a consulta.
- **Busca com vínculos.** Quando o primeiro resultado da busca semântica era um dispositivo do CTB com uma única ficha vinculada, incluí essa ficha no resultado. Alguns dispositivos têm mais de uma ficha, então essa regra só resolveu parte dos casos.
- **Busca híbrida.** Combinei as posições nos rankings lexical e semântico. Para cada lista em que um trecho aparecia, somei `1 / posição` à pontuação dele.

Nos três casos de `dev` com enquadramento esperado, as buscas lexical, semântica e híbrida recuperaram o par completo em 1 de 3 casos cada, com limite de três resultados. A busca com vínculos acertou 2 de 3. Com limite de cinco, a busca semântica acertou 3 de 3, enquanto a lexical e a híbrida acertaram 2 de 3. Escolhi a busca semântica com limite de cinco como padrão. A CLI ainda permite escolher qualquer um dos quatro métodos e ajustar o limite. Os vetores continuam em memória.

No começo, achei que pediria ao Gemini para escolher entre busca lexical e semântica. Quando consegui rodar os dois métodos nos mesmos casos, percebi que podia tomar essa decisão com base nos resultados que medi. A busca semântica com limite de cinco entregou ao Gemini os dois trechos esperados nos três casos de `dev` com enquadramento. Isso me deu um padrão simples. A busca seleciona os trechos que o Gemini recebe. O modelo usa esse material para explicar um possível enquadramento ou perguntar pelo fato que falta.

## Integração com o Gemini

- `gemini.py` envia ao Gemini a observação e os IDs e textos dos trechos recuperados. A instrução pede uma resposta em português do Brasil, e o código interpreta o JSON estruturado que o modelo devolve. Depois de ajustar o prompt, a execução final teve o tipo de resposta esperado nos quatro casos de `dev` e nos quatro de `holdout`. Também observei um consumo total entre 750 e 970 tokens por caso.
- Em `assessment.py`, `validate_citations` confere se os IDs citados pelo Gemini estavam entre os que ele recebeu. **Aprendi que conferir os IDs ajuda a detectar referências inventadas ou que ficaram fora do material enviado ao modelo.**
- Precisei mudar o esquema de resposta porque o Gemini chegou a pedir esclarecimentos e devolver um ID do CTB na mesma resposta, como se já tivesse escolhido o dispositivo aplicável.

## Testes e avaliador

- Escrevi testes offline com `pytest` para todos os módulos.
- Em `evaluate.py`, cada função mede ou reúne uma parte do resultado.
  - `score_retrieval` verifica se os trechos esperados chegaram ao Gemini.
  - `score_assessment` verifica se o Gemini devolveu o tipo de resposta esperado e escolheu o artigo e a ficha corretos.
  - `evaluate_case` executa `ask` uma vez e usa o mesmo resultado para avaliar a busca e a resposta.
  - `batch_summary` conta os acertos e os casos em que cada métrica se aplica. O valor `None` indica que a métrica não se aplica àquele caso.

## Resultados

| Métrica | Dev | Holdout |
|---|---:|---:|
| Tipo de resposta correto | 4/4 | 4/4 |
| Os dois trechos esperados chegaram ao Gemini | 3/3 | 2/2 |
| Dispositivo correto do CTB | 3/3 | 2/2 |
| Ficha correta do MBFT | 3/3 | 2/2 |

Meu `holdout` tinha quatro casos, e um deles era bem parecido com o exemplo do capacete no cotovelo que já estava no corpus. Eu precisaria de cenários mais variados para entender como a busca lida com outras formas de descrever a mesma situação.

## O que aprendi sobre como reduzir erros da IA

- **Fornecer evidências ao modelo e conferir as citações.** Enviei ao Gemini uma lista curta de trechos com IDs estáveis. Quando ele sugeria um enquadramento, o código em Python conferia se os dois IDs citados estavam nessa lista. Assim, eu conseguia detectar um ID inventado ou uma referência a um trecho que o Gemini nunca recebeu.
- **Dar a cada tipo de resposta seu próprio formato.** Uma vez, o Gemini fez a pergunta certa e também devolveu um ID do CTB. Minha CLI travou porque esperava que o ID estivesse vazio. Passei a usar três formatos de resposta. O primeiro traz um enquadramento sugerido com citações. O segundo traz uma pergunta sobre um fato que falta. O terceiro explica por que as evidências são insuficientes. Isso deixou mais claro quais campos a CLI devia ler em cada caso.
- **Distinguir um fato ausente de uma lacuna nas fontes.** Quando a observação dizia que uma pessoa na moto estava sem capacete, a pergunta que ajudava era se a pessoa conduzia a moto ou estava na garupa. No caso do avanço de sinal vermelho, a observação era clara e minha coleção não tinha um trecho relevante. No primeiro caso, o sistema precisa fazer uma pergunta. No segundo, precisa explicar a lacuna no corpus.
- **Avaliar a busca e a geração separadamente.** A ficha correta ficou em quinto lugar nos dois casos de `holdout` com enquadramento esperado. Com um limite de três, o Gemini não teria recebido nenhuma dessas fichas. Quando a resposta sai errada, agora começo pela pergunta “O modelo recebeu os trechos certos?”. Se recebeu, posso examinar como usou esse material. Se algum trecho ficou de fora, posso investigar a ordem dos resultados antes de mexer no prompt.
- **Anotar o que ainda quero verificar.** Minha validação de citações confirma que cada ID foi enviado ao modelo. Uma verificação futura poderia confirmar se a ficha escolhida está vinculada ao dispositivo do CTB selecionado. Eu ainda revisaria se a explicação se sustenta com base na observação e nas fontes. Mesmo um par com o vínculo correto pode ser aplicado aos fatos errados.
