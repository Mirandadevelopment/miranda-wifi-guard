# Miranda Wi-Fi Guard

**Auditoria defensiva de Wi-Fi e pacote profissional de engajamento autorizado para empresas e provedores locais, com dashboard premium, score de risco, inventário, checklist, achados, plano de correção, reteste e relatórios executivo/técnico.**

Feito por **Allan Miranda**, como **Mirandadeveloper**, em Magé, RJ.

> Use apenas na sua rede ou em rede com autorização expressa. Esta ferramenta **não quebra senhas, não invade Wi-Fi e não captura tráfego**. Ela ajuda você a encontrar configuração fraca e corrigir antes que vire problema.

## Windows: comece por aqui

No Windows, **não use `python3`**. Esse comando costuma cair no atalho da Microsoft Store e mostrar “Python não foi encontrado”. Use o inicializador pronto ou o comando `py -3`.

### Jeito mais fácil, sem digitar comando

1. Nesta página do GitHub, clique no botão verde **Code** e depois em **Download ZIP**.
2. Abra a pasta **Downloads** e extraia o ZIP inteiro. Não rode de dentro do ZIP.
3. Entre na pasta extraída até encontrar, lado a lado, `INICIAR.bat`, `README.md` e a pasta `miranda_wifi_guard`. Se aparecer uma pasta dentro da outra, como `miranda-wifi-guard-main\miranda-wifi-guard-main`, é essa pasta de dentro que vale.
4. Dê **dois cliques em `INICIAR.bat`**.
5. Ele faz tudo sozinho e já inicia em seguida: procura o Python 3.10 ou mais novo; se não tiver, instala o Python 3.12 oficial automaticamente pelo `winget` da Microsoft e, se o `winget` faltar ou falhar, baixa o instalador oficial do python.org e instala para o seu usuário. Depois ele confere as dependências, **lista as redes reais visíveis neste Windows** com `netsh wlan show networks mode=bssid` e `netsh wlan show interfaces` (somente leitura, sem conectar e sem testar senha), gera o pacote profissional fictício rotulado e abre `reports\dashboard.html`. Se o scan real falhar ou não houver Wi-Fi, ele explica o motivo e só então gera uma **demo fictícia claramente rotulada** para conhecer a tela. Não precisa fechar a janela nem digitar comando.

O projeto **não usa bibliotecas externas**, então não há dependência para baixar hoje. Se um dia existir um `requirements.txt`, o `INICIAR.bat` instala ele automaticamente antes de iniciar.

A instalação automática precisa de internet. O Windows pode pedir permissão (clique em **Sim**) e antivírus ou rede de empresa podem bloquear. Se algo falhar, os detalhes ficam em `iniciar-log.txt`, na mesma pasta, e o plano B manual é https://www.python.org/downloads/windows/ marcando **Add python.exe to PATH**.

### Jeito manual no Windows

Abra o Prompt de Comando já dentro da pasta extraída, aquela que contém `INICIAR.bat`, e rode um comando de cada vez:

```bat
py -3 --version
py -3 -m miranda_wifi_guard audit --scan
py -3 -m miranda_wifi_guard engagement --demo --output-dir reports-profissional
```

Depois abra `reports\dashboard.html`. Você verá no topo **“Redes reais encontradas neste computador”**, a rede conectada destacada, tabela com SSID, BSSID, sinal, canal, autenticação, criptografia, tipo de rádio e score, além de cards com vulnerabilidades de configuração. O relatório profissional fictício fica em `reports-profissional\relatorio-executivo.html`.

### Se o Windows bloquear o `INICIAR.bat`

Se aparecer **“O Controle de Aplicativo Inteligente bloqueou um arquivo que pode não ser seguro”**, é o Windows desconfiando de arquivo `.bat` baixado da internet. Não significa que o projeto esteja quebrado. Faça assim, sem enfraquecer a segurança:

1. Clique em **OK** para fechar o aviso.
2. Clique com o **botão direito** em `INICIAR.bat` e abra **Propriedades**.
3. Na aba **Geral**, se existir a opção **Desbloquear** na parte de baixo, marque ela, clique em **Aplicar** e depois em **OK**.
4. Dê **dois cliques** em `INICIAR.bat` de novo.

Se não houver **Desbloquear**, ou se continuar bloqueando mesmo depois disso, abra o Prompt de Comando já dentro da pasta extraída, aquela que contém `INICIAR.bat`, e rode:

```bat
INICIAR.bat
```

Se ainda assim não abrir, use o jeito manual completo. Primeiro instale o Python oficial pelo `winget`, depois rode a demonstração com `py -3`, um comando de cada vez:

```bat
winget install -e --id Python.Python.3.12 --source winget --scope user --silent --accept-package-agreements --accept-source-agreements
py -3 --version
py -3 -m miranda_wifi_guard audit --scan
py -3 -m miranda_wifi_guard engagement --demo --output-dir reports-profissional
```

Depois abra `reports\dashboard.html`.

> **Não desligue o Controle de Aplicativo Inteligente só por causa deste arquivo.** Depois de desligado, reativar pode exigir reinstalação ou reset do Windows. Use o **Desbloquear** nas Propriedades ou os comandos manuais acima.

## Por que este projeto existe

Muita gente só descobre que o roteador está mal configurado depois do problema: WPS ligado, rede aberta, criptografia antiga, SSID padrão, canal congestionado e nenhuma rotina de revisão.

O Miranda Wi-Fi Guard transforma metadados da rede em decisão prática:

- score de 0 a 100 e nota de A a E;
- alertas priorizados por severidade;
- recomendações acionáveis em português;
- dashboard HTML moderno, animado, responsivo e sem dependências;
- histórico local de auditorias;
- comparação com a auditoria anterior;
- tendência do score em gráfico;
- plano de correção passo a passo;
- exportação em HTML, JSON, CSV e Markdown;
- modo demo rico com redes fictícias;
- importação de inventário JSON;
- listagem de redes reais visíveis no Windows com `netsh` e no Linux com `nmcli`, sem conectar em nenhuma;
- Python puro, sem bibliotecas externas;
- gerenciamento de engajamento autorizado com cliente, responsável, validade, escopo e ativos;
- checklist defensivo, achados por severidade, responsáveis, prazos e status de reteste;
- relatórios executivo e técnico em HTML e Markdown;
- proposta comercial e termo de autorização editáveis, sem preço fechado inventado.

## Demonstração rápida no Linux ou macOS

Requer Python 3.10 ou mais novo. No Windows, siga a seção **Windows: comece por aqui** no topo deste README e use `INICIAR.bat` ou `py -3`, nunca `python3`.

```bash
git clone https://github.com/Mirandadevelopment/miranda-wifi-guard.git
cd miranda-wifi-guard
python3 -m miranda_wifi_guard audit --demo
```

Abra o arquivo gerado:

```text
reports/dashboard.html
```

Também serão gerados:

```text
reports/audit.json
reports/networks.csv
reports/plano-de-correcao.md
```

## Instalação como comando no Linux ou macOS

No Windows, troque `python3` por `py -3` em todos os comandos manuais deste README.

```bash
python3 -m pip install .
miranda-wifi-guard audit --demo
```

## Auditar sua rede

### Opção 1: Windows ou Linux, redes reais visíveis

No Windows usa `netsh wlan show networks mode=bssid` e `netsh wlan show interfaces`. No Linux usa `nmcli`. Apenas leitura de metadados que o sistema já expõe: SSID, BSSID, sinal, canal, autenticação, criptografia, tipo de rádio e, quando conectado, taxas de recepção/transmissão. Não conecta, não autentica e não tenta senha.

```bat
py -3 -m miranda_wifi_guard audit --scan
```

```bash
python3 -m miranda_wifi_guard audit --scan
```

Observação honesta: `netsh` e `nmcli` normalmente não provam o estado do WPS. Nesse caso o relatório marca **WPS não verificado**, sem afirmar ligado ou desligado, e pede conferência no painel do roteador próprio ou autorizado.

### Opção 2: importar JSON

Ideal para macOS, inventário manual ou dados coletados com autorização.

```bash
python3 -m miranda_wifi_guard sample --output minhas-redes.json
# edite minhas-redes.json com dados reais da sua rede autorizada
python3 -m miranda_wifi_guard audit --input minhas-redes.json
```

Exemplo pronto em [`examples/redes-exemplo.json`](examples/redes-exemplo.json).

Formato:

```json
{
  "networks": [
    {
      "ssid": "MinhaRede-5G",
      "bssid": "AA:BB:CC:DD:EE:FF",
      "signal": 78,
      "channel": 44,
      "frequency_mhz": 5220,
      "security": "WPA3",
      "wps": false,
      "vendor": "Modelo do roteador",
      "notes": "Rede própria"
    }
  ]
}
```

## Pacote profissional para empresas e provedores locais

Hacker ético, neste projeto, significa **autorização escrita, escopo fechado, evidência defensiva, correção e reteste**. É o pacote para vender cibersegurança a empresas, lojas e provedores de roteador do bairro sem invadir rede de cliente final, vizinho ou terceiro.

Demonstração comercial totalmente fictícia e rotulada:

```bash
python3 -m miranda_wifi_guard engagement --demo --output-dir reports-profissional
```

Abra `reports-profissional/relatorio-executivo.html`. Também serão gerados relatório técnico HTML/Markdown, JSON do engajamento, proposta comercial e termo de autorização.

Para um cliente real, gere o modelo, preencha somente dados verdadeiros e valide antes de trabalhar:

```bash
python3 -m miranda_wifi_guard engagement --template --output engajamento-cliente.json
# preencha cliente, responsável, autorização, validade, escopo, ativos, redes e checklist
python3 -m miranda_wifi_guard engagement --input engajamento-cliente.json --validate-only
python3 -m miranda_wifi_guard engagement --input engajamento-cliente.json --output-dir reports-cliente
```

A validação bloqueia relatório real sem autorização escrita, responsável, referência do termo, validade vigente, escopo e inventário. Rede fora do escopo também é rejeitada.

O JSON editável controla:

- cliente/empresa e responsável que autoriza;
- documento, início e validade da autorização;
- locais, SSIDs, BSSIDs, exclusões e janela de trabalho;
- inventário de roteadores/pontos de acesso;
- checklist de firmware, credenciais padrão, WPS, criptografia, senha, rede de visitas, gestão remota, inventário, backup e revisão;
- achados, severidade, evidência, recomendação, responsável, prazo e status;
- reteste com novas redes/checklist, score antes/depois e itens resolvidos, persistentes ou novos;
- precificação apenas como campos editáveis. O total só aparece quando Allan preencher quantidade, preço, desconto e taxas.

Modelos e roteiro de venda:

- [`docs/modelo-proposta-comercial.md`](docs/modelo-proposta-comercial.md)
- [`docs/termo-autorizacao.md`](docs/termo-autorizacao.md)
- [`docs/venda-para-empresas-e-provedores.md`](docs/venda-para-empresas-e-provedores.md)
- [`examples/engajamento-modelo.json`](examples/engajamento-modelo.json)
- [`examples/engajamento-demo-ficticio.json`](examples/engajamento-demo-ficticio.json)

## Gerenciamento de auditorias

Cada auditoria entra no histórico local, por padrão em `.miranda-wifi-guard/history.json`.

```bash
python3 -m miranda_wifi_guard history
python3 -m miranda_wifi_guard history --json
```

Na auditoria seguinte, o dashboard mostra:

- variação do score;
- redes que melhoraram;
- redes que pioraram;
- redes novas e removidas;
- gráfico de tendência das últimas auditorias.

Para automação ou CI local, falhe se o score ficar abaixo do limite:

```bash
python3 -m miranda_wifi_guard audit --input minhas-redes.json --fail-under 80
```

## O que a análise verifica

- rede aberta;
- WEP, WPA antigo e TKIP legado;
- WPA2 sem WPA3 como atenção, transição WPA2/WPA3 e WPA3;
- criptografia desconhecida ou não informada;
- WPS ativado, desativado ou **não verificado** quando o sistema não fornece evidência;
- SSID com aparência de padrão de fábrica;
- mesmo SSID em vários BSSIDs, para inventariar mesh/repetidores;
- sinal muito forte apenas como informação, sem penalizar rede fora do escopo;
- canal congestionado entre redes visíveis;
- ações prioritárias e verificação após a correção.

## O que ela não faz

Para deixar claro e proteger quem usa:

- não descobre senha de Wi-Fi;
- não testa senha;
- não captura handshake;
- não faz força bruta;
- não explora WPS;
- não conecta em rede alheia;
- não garante que uma rede esteja invulnerável.

Score alto significa boa configuração nos itens analisados. Segurança real também depende de firmware atualizado, senha forte, aparelhos confiáveis, segmentação de rede e boas práticas.

## Como o dashboard se parece

Sem imagem falsa: ao rodar o demo, você verá uma página escura premium com brilho ciano e violeta, score grande animado, gráfico de tendência, comparação com a auditoria anterior, plano de correção numerado, cards por rede com medidor de score, metadados e alertas coloridos por severidade. Funciona no computador e no celular, respeita redução de movimento e não usa JavaScript externo.

## Testes

```bash
python3 -m unittest discover -s tests -v
```

Os testes cobrem normalização de segurança, rede aberta, WPS, comparação, parsers do `netsh` em português/inglês e do `nmcli`, CLI, histórico, exportações, autorização vencida/ausente, rede fora do escopo, demo fictícia, relatórios profissionais e precificação editável.

## Estrutura

```text
miranda_wifi_guard/
  cli.py        comandos e exportações
  core.py       score, achados e recomendações
  demo.py       redes fictícias de demonstração
  history.py    histórico, comparação e tendência
  report.py     dashboard HTML premium
  scanner.py    JSON, netsh no Windows e nmcli no Linux
  engagement.py engajamento autorizado, relatórios, proposta e termo
tests/          testes automatizados
examples/       inventário e engajamentos JSON de exemplo
docs/           uso autorizado, proposta, termo e venda para provedores
```

## Roadmap honesto

- [ ] Importadores para exportações comuns de inventário Wi-Fi.
- [x] Engajamento autorizado para empresa/provedor, com inventário, checklist e reteste.
- [ ] Perfis adicionais de auditoria para casa, loja e escritório.
- [ ] Checklist guiado de firmware, senha do painel e rede de visitas.
- [ ] Comparação visual lado a lado entre duas auditorias escolhidas.
- [ ] Pacote publicado no PyPI após validação da comunidade.
- [ ] Tradução completa da interface para inglês.

Nada aqui promete recurso que ainda não existe. O que está marcado como pronto no README já funciona e tem teste ou demo.

## Contribuir

Leia [`CONTRIBUTING.md`](CONTRIBUTING.md). Contribuições defensivas, testes, acessibilidade, tradução e melhorias de relatório são bem-vindas. Recursos de invasão ou quebra de senha não serão aceitos.

## Segurança e uso autorizado

Leia [`SECURITY.md`](SECURITY.md) e [`docs/uso-autorizado.md`](docs/uso-autorizado.md).

## Licença

MIT. Veja [`LICENSE`](LICENSE).

---

## English summary

Miranda Wi-Fi Guard is a defensive Wi-Fi audit and authorized-engagement management tool by Allan Miranda (Mirandadeveloper). It analyzes authorized network metadata, scores configuration risk, manages client scope, assets, checklists, findings, remediation and retests, tracks audit history, and exports executive/technical HTML and Markdown reports plus JSON and CSV. It does not crack passwords, capture traffic or handshakes, brute force, exploit WPS, or connect to other people's networks.

```bash
python3 -m miranda_wifi_guard audit --demo
```
