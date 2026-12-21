# Apresentação de venda — Miranda Wi-Fi Guard

**Allan Miranda, como Mirandadeveloper**  
Auditoria defensiva e autorizada de Wi-Fi para empresas de roteador, provedores locais, lojas e escritórios.

> Eu não vendo senha de Wi-Fi nem invasão. Eu vendo diagnóstico, correção e prova de melhoria na rede que a empresa tem autorização para revisar.

## A ideia em uma frase

O Miranda Wi-Fi Guard mostra onde a configuração do Wi-Fi está fraca, organiza o que precisa ser corrigido por prioridade e comprova a evolução com relatório e reteste.

## O problema

Muitos roteadores são instalados e esquecidos. Com o tempo, podem continuar com:

- WPS ativado sem necessidade;
- criptografia antiga ou rede aberta;
- nome de rede padrão de fábrica;
- firmware sem revisão;
- credenciais administrativas padrão ou compartilhadas;
- rede administrativa, de funcionários e de visitas misturadas;
- gestão remota aberta sem necessidade;
- canal congestionado e cobertura mal planejada;
- nenhum inventário de roteadores, responsáveis e datas de revisão.

O cliente final normalmente só percebe quando aparece lentidão, acesso indevido, reclamação, suporte repetido ou prejuízo operacional. Para a empresa que instala e mantém roteadores, configuração fraca vira custo de suporte, retrabalho e risco para a reputação.

## O risco para a empresa

Uma configuração fraca pode facilitar acesso não autorizado à rede, exposição de equipamentos internos e uso indevido da conexão. Também dificulta responder perguntas simples:

- Quais roteadores estão instalados e onde?
- Quem é o responsável por cada ativo?
- O WPS foi desligado?
- A criptografia está atualizada?
- A rede de visitas está separada da rede interna?
- O firmware foi revisado?
- A correção realmente foi aplicada?

Sem inventário, evidência e reteste, a empresa trabalha no achismo.

## A solução

O Miranda Wi-Fi Guard organiza uma auditoria defensiva completa:

1. **Autorização escrita** do responsável pela rede.
2. **Escopo fechado**, com locais, redes, roteadores, exclusões e janela de trabalho.
3. **Inventário de ativos**, para saber o que existe e quem responde por cada item.
4. **Checklist de configuração**, incluindo WPS, criptografia, firmware, credenciais padrão, rede de visitas, gestão remota e revisão periódica.
5. **Score de risco de 0 a 100**, com nota, alertas e severidade.
6. **Plano de correção priorizado**, com responsável, prazo e verificação.
7. **Relatório executivo e técnico**, em HTML e Markdown.
8. **Reteste autorizado**, comparando score antes e depois e mostrando itens resolvidos, persistentes ou novos.
9. **Histórico de auditorias**, para acompanhar evolução ao longo do tempo.

A ferramenta bloqueia engajamento real sem autorização escrita vigente, responsável, escopo e inventário. Rede fora do escopo é rejeitada.

## Demonstração segura

A demonstração deve ser feita somente:

- no roteador próprio do Allan;
- em roteador de laboratório dele;
- ou em rede da empresa, depois de autorização escrita e escopo fechado.

Na demo, mostrar:

1. No Windows, dois cliques em `INICIAR.bat`: abre o sistema local no navegador. Clique em **Escanear redes reais agora** e ligue a atualização automática (5, 10 ou 30 segundos, com pausa) para mostrar os Wi-Fi disponíveis ao vivo, sem conectar nem testar senha.
2. Clique no Wi-Fi do laboratório: mostre vulnerabilidades com impacto, correção passo a passo, gráfico de sinal ao vivo, canais congestionados, distribuição de segurança e o painel **Executar testes defensivos** com passa, atenção, falha e não verificado. Latência só até o gateway da rede conectada.
3. A correção aplicada no próprio equipamento de laboratório.
4. Novo scan e **Reteste com scan atual** na aba Cliente autorizado, com score antes e depois e comparação com o scan anterior.
5. O relatório executivo para gestão e o relatório técnico para a equipe, gerados pelo sistema com plano de correção.

A demonstração comercial incluída no projeto usa dados fictícios rotulados. Nunca apresentar demo fictícia como cliente real.

Comandos da demo:

```bat
INICIAR.bat
```

Ou, manual: `py -3 -m miranda_wifi_guard serve`. O navegador abre o sistema local em `http://127.0.0.1:8765/`. Demo fictícia continua disponível dentro do sistema, sempre rotulada.

## O que a empresa ganha

- Padrão de instalação mais seguro para novos roteadores.
- Lista clara de correções por prioridade.
- Menos retrabalho e menos chamado repetido por configuração esquecida.
- Evidência organizada para sócio, gestor ou cliente corporativo.
- Prova de melhoria com score antes e depois.
- Base para revisão periódica de lojas, escritórios e pontos atendidos pelo provedor.
- Um processo profissional, sem depender de promessa milagrosa.

## Roteiro de fala de 2 minutos

> Meu nome é Allan Miranda, trabalho como Mirandadeveloper e desenvolvi o Miranda Wi-Fi Guard para auditoria defensiva de redes Wi-Fi.
>
> O problema que eu resolvo é simples: muito roteador é instalado e nunca mais revisado. Ele pode ficar com WPS ligado, criptografia antiga, nome padrão, firmware desatualizado e rede de visitas misturada com a rede interna. Isso aumenta risco e gera suporte, retrabalho e reclamação.
>
> Meu trabalho começa com autorização escrita e escopo fechado. Eu inventário os roteadores autorizados, aplico um checklist de configuração, gero um score de risco e entrego um plano de correção por prioridade, com responsável e prazo. Depois da correção, faço o reteste e mostro o score antes e depois.
>
> Eu não trabalho invadindo rede nem descobrindo senha de cliente, vizinho ou terceiro. O valor está em encontrar configuração fraca, corrigir e provar a melhoria com relatório executivo e técnico.
>
> Posso demonstrar agora no meu roteador de laboratório. Se fizer sentido para vocês, o próximo passo é um piloto pequeno, em poucos ativos autorizados, com escopo, prazo e entregáveis combinados antes. A partir do resultado, vocês decidem se vira rotina, serviço para clientes ou uma oportunidade de trabalho para mim na equipe.

## Perguntas prováveis e respostas honestas

### Você consegue descobrir a senha do Wi-Fi?

Não é esse o serviço. Eu não quebro, testo ou revelo senha de rede alheia. Eu audito a configuração autorizada, identifico pontos fracos como WPS e criptografia antiga, recomendo correção e faço reteste.

### Você garante que a rede fica invulnerável?

Não. Nenhum profissional sério garante isso. Score alto significa boa configuração nos itens analisados e risco conhecido reduzido. Segurança também depende de firmware, senha forte, equipamentos, segmentação, usuários e revisão contínua.

### Precisa de autorização mesmo sendo só uma olhada?

Sim. Sem autorização escrita, responsável identificado e escopo fechado, eu não começo. Isso protege a empresa, o cliente final e o meu trabalho.

### Vocês mexem na rede do cliente final do provedor?

Somente se houver autorização válida de quem pode autorizar aquela rede e se ela estiver expressamente no escopo. Sem isso, o trabalho fica nos ativos e locais autorizados pela empresa.

### A ferramenta captura tráfego ou senha?

Não. Ela trabalha com metadados e inventário autorizado, checklist e evidência de configuração. Não captura tráfego, não captura handshake, não faz força bruta e não explora WPS.

### O WPS aparece automaticamente?

Nem sempre. `netsh` no Windows e `nmcli` no Linux normalmente não provam o estado do WPS. Nesse caso, o relatório marca **WPS não verificado** e pede conferência manual autorizada no roteador. Eu prefiro mostrar essa limitação do que inventar resultado.

### Funciona em Windows e macOS?

No Windows, o scan real usa `netsh`; no Linux, `nmcli`. Nos dois casos é somente leitura de metadados, sem conectar. macOS usa importação de inventário JSON nesta versão. O relatório e o gerenciamento funcionam a partir dos dados autorizados.

### Quanto custa?

Depende da quantidade de locais e roteadores, deslocamento, prazo, relatório e reteste. Eu monto a proposta depois de entender o escopo, sem preço inventado na apresentação. O piloto pode começar pequeno para a empresa avaliar resultado antes de ampliar.

### Isso substitui firewall, antivírus ou equipe de TI?

Não. É uma camada de auditoria e organização da configuração Wi-Fi. Ela complementa boas práticas, atualização de firmware, controle de acesso, segmentação e suporte técnico.

### Por que contratar você?

Porque eu junto desenvolvimento, documentação e processo: inventário, score, prioridade, relatório, correção acompanhada e reteste. Não entrego só uma opinião. Entrego evidência organizada para a empresa decidir e acompanhar.

### Você já fez isso para outro cliente?

Responder somente com a verdade. Se ainda não houver cliente real, dizer:

> Ainda estou apresentando o piloto. A demonstração que vou mostrar usa meu laboratório e dados fictícios rotulados. Justamente por isso proponho começar pequeno, com escopo fechado e resultado mensurável.

## Próximos passos comerciais

1. **Conversa curta:** entender quantos locais, roteadores e responsáveis existem.
2. **Demonstração em laboratório:** mostrar score, alertas, correção e reteste sem tocar rede de terceiro.
3. **Piloto autorizado:** escolher poucos ativos, definir escopo, janela, entregáveis e responsáveis.
4. **Proposta editável:** preencher quantidade, tempo, deslocamento, desconto e taxas somente depois do escopo. Nenhum preço deve ser presumido nesta apresentação.
5. **Termo de autorização:** assinar antes de qualquer auditoria real.
6. **Auditoria e relatório:** entregar achados priorizados, plano de correção e relatório executivo/técnico.
7. **Correção e reteste:** confirmar o que foi resolvido e mostrar score antes e depois.
8. **Decisão de continuidade:** ampliar para rotina periódica, pacote para clientes da empresa ou vaga/projeto para Allan, conforme resultado e interesse real.

## Fechamento

> Minha proposta não é prometer senha nem milagre. É ajudar a empresa a instalar, revisar e provar que seus roteadores estão bem configurados. Se o piloto mostrar valor, a gente amplia com processo e autorização.

---

**Autor:** Allan Miranda, como **Mirandadeveloper**.  
**Uso:** somente rede própria ou expressamente autorizada.  
**Limite:** sem quebra, teste ou revelação de senha; sem invasão; sem captura de tráfego.
