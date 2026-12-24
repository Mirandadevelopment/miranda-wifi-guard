# Changelog · Miranda Wi-Fi Guard

Todas as mudanças importantes deste projeto ficam registradas aqui, da mais
nova para a mais antiga. O formato segue
[Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões
seguem [Semantic Versioning](https://semver.org/lang/pt-BR/)
(`MAIOR.MENOR.CORREÇÃO`).

Autor: **Allan Miranda**, como **Mirandadeveloper**, em Magé, RJ.

> Limite permanente em todas as versões: auditoria defensiva somente em rede
> própria ou autorizada, leitura de metadados visíveis. Não descobre nem
> testa senha, não captura tráfego, não explora WPS e não invade rede alguma.

## [Não lançado]

## [0.4.1] - 2026-12-24
### Segurança
- Rotas POST agora validam Origin e Sec-Fetch-Site além do Host (anti CSRF
  e DNS rebinding a partir de outros sites abertos no navegador), exigem
  `Content-Type: application/json`, rejeitam corpo com tamanho negativo e
  enviam CSP, frame-deny e no-referrer.

### Adicionado

- Controle de versões profissional: este `CHANGELOG.md`, versão única em
  `miranda_wifi_guard/__init__.py` lida por pacote, CLI e interface, versão
  visível no cabeçalho e no rodapé do sistema local.
- Botão **Verificar atualização** no sistema local e comando
  `check-update` no CLI, consultando a API pública de Releases do GitHub
  (`Mirandadevelopment/miranda-wifi-guard`), sem token, com comparação
  SemVer, novidades da release e link oficial. Nada é baixado nem
  substituído automaticamente; atualizar é sempre decisão da pessoa.
- `INICIAR.bat` avisa se houver versão nova publicada, sem baixar nem
  trocar arquivo algum sozinho.
- Guia de lançamento em `docs/lancamento-e-versoes.md`: como escolher
  patch/minor/major, atualizar changelog, criar tag e release no GitHub,
  com checklist completo.

## [0.4.0] - 2026-12-21

### Adicionado

- Sistema local utilizável no navegador (`serve`, somente `127.0.0.1`):
  botão **Escanear redes reais agora**, atualização automática de
  5/10/30 segundos com pausa, status do scanner e diagnóstico quando o
  scan retorna zero redes (Wi-Fi desligado, serviço WLAN, permissão de
  localização do Windows, adaptador/driver).
- Seleção de Wi-Fi persistente entre scans, com busca, filtros por
  risco/segurança/canal e ordenação por sinal, score ou nome.
- Gráficos próprios em SVG, sem CDN: sinal ao vivo da rede selecionada,
  canais congestionados, distribuição de segurança e evolução do score.
- Testes defensivos autorizados com **executar todos**: criptografia, WPS,
  SSID padrão, canal, sinal, inventário de BSSIDs e latência somente até o
  gateway privado identificado da rede já conectada. Resultados: passa,
  atenção, falha ou não verificado, sem afirmar WPS sem evidência.
- Aba **Cliente autorizado** no sistema: cadastro, autorização escrita com
  referência e validade, escopo selecionado do scan, checklist, relatório
  executivo/técnico em HTML, Markdown e JSON, plano de correção e reteste
  com scan atual provando score antes/depois. Sem autorização, responsável,
  validade e escopo, o relatório real é bloqueado.
- Persistência local em `.miranda-wifi-guard/` (histórico, clientes,
  checklist e relatórios), fora do Git e dos relatórios públicos.
- API JSON interna local: status, scan, history, clients, report, tests e
  checklist, com proteção contra path traversal e Host não local.
- `INICIAR.bat` passou a abrir o sistema local no navegador, mantendo
  dashboard/demo em arquivo como reserva.

### Alterado

- Demonstração fictícia sempre rotulada e separada de cliente e redes reais.

## [0.3.0] - 2026-12-21

### Adicionado

- Scanner real no Windows com comandos somente leitura do sistema
  (`netsh wlan show networks mode=bssid` e `netsh wlan show interfaces`),
  com parser para saída em português e inglês: SSID, BSSID, autenticação,
  criptografia, sinal, canal, rádio e rede conectada.
- Dashboard destacando redes reais encontradas, rede conectada primeiro,
  tabela de redes disponíveis e contadores de redes abertas, fracas,
  somente WPA2 e WPS não verificado.
- Análise de vulnerabilidades de configuração reforçada: rede aberta,
  WEP/WPA antigo, TKIP legado, WPA2 sem WPA3 como atenção, criptografia
  desconhecida, SSID padrão, canal congestionado e mesmo SSID em vários
  BSSIDs. WPS sem evidência do sistema fica **não verificado**.
- `INICIAR.bat` para Windows: procura Python 3.10+, instala o Python 3.12
  oficial automaticamente pelo `winget` (com reserva pelo instalador do
  python.org), confere dependências e inicia em seguida. No Windows, nada
  de `python3`, que cai no atalho da Microsoft Store; o caminho é `py -3`.
- README com seção **Windows: comece por aqui**, incluindo o que fazer se o
  Controle de Aplicativo Inteligente bloquear o `INICIAR.bat` baixado
  (Desbloquear nas Propriedades, sem desligar a proteção do Windows).

### Corrigido

- No Windows o sistema só mostrava demonstração fictícia; agora lista as
  redes reais visíveis e só cai para demo rotulada se o scan falhar.

## [0.2.0] - 2026-12-20

### Adicionado

- Pacote profissional de engajamento autorizado para empresas e provedores
  locais: cadastro de cliente, responsável, autorização escrita com
  vigência, escopo fechado, exclusões e janela de trabalho.
- Inventário de ativos/roteadores, checklist defensivo com evidência,
  achados com severidade e recomendação, plano de correção e reteste com
  score antes/depois, itens resolvidos, persistentes e novos.
- Validação que bloqueia engajamento real sem autorização escrita vigente,
  responsável, escopo ou inventário, e rejeita rede fora do escopo.
- Relatórios executivo e técnico em HTML e Markdown, mais JSON completo.
- Modelos editáveis em `docs/`: proposta comercial, termo de autorização e
  roteiro de venda para empresas e provedores. Precificação somente como
  campos editáveis, sem preço inventado.
- Apresentação de venda com roteiro de fala de 2 minutos, demonstração
  somente em roteador próprio ou de laboratório e respostas honestas para
  perguntas prováveis.

## [0.1.0] - 2026-12-20

### Adicionado

- Primeira versão pública do Miranda Wi-Fi Guard, em Python 3.10+ sem
  dependências externas, autor Allan Miranda como Mirandadeveloper.
- Auditoria defensiva de metadados de Wi-Fi: SSID, BSSID, sinal, canal,
  frequência, WPA3, transição WPA2/WPA3, WPA2, WPA antigo, WEP, rede
  aberta, WPS informado, SSID padrão e canal congestionado.
- Score de 0 a 100, nota de A a E, risco, alertas priorizados e
  recomendações acionáveis de correção.
- Dashboard HTML premium, escuro, animado e responsivo, sem JavaScript
  externo, com exportações em JSON, CSV e plano de correção em Markdown.
- CLI com `audit --demo`, `audit --input arquivo.json`, `audit --scan`
  (Linux com `nmcli`, somente leitura), `history`, `sample` e
  `--fail-under SCORE`.
- Histórico local de auditorias com comparação com a anterior: redes
  melhoradas, pioradas, novas e removidas, e tendência do score.
- Documentação de uso autorizado, licença MIT, guia de contribuição,
  política de segurança e testes automatizados no GitHub Actions
  (Python 3.10 a 3.13).

[Não lançado]: https://github.com/Mirandadevelopment/miranda-wifi-guard/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/Mirandadevelopment/miranda-wifi-guard/releases/tag/v0.4.0
[0.3.0]: https://github.com/Mirandadevelopment/miranda-wifi-guard/releases/tag/v0.3.0
[0.2.0]: https://github.com/Mirandadevelopment/miranda-wifi-guard/releases/tag/v0.2.0
[0.1.0]: https://github.com/Mirandadevelopment/miranda-wifi-guard/releases/tag/v0.1.0
