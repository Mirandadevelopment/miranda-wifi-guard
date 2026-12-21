# Lançamento e versões · Miranda Wi-Fi Guard

Guia para Allan Miranda (Mirandadeveloper) mostrar evolução constante do
projeto: cada melhoria vira versão numerada, registrada no changelog e
publicada como release no GitHub. É isso que empresa e cliente veem como
produto vivo, não arquivo solto.

Repositório oficial: https://github.com/Mirandadevelopment/miranda-wifi-guard

## Como a versão funciona

Formato `MAIOR.MENOR.CORREÇÃO`, por exemplo `0.4.0`:

| Tipo | Quando usar | Exemplo |
| --- | --- | --- |
| **Correção (patch)** | Conserto de erro, texto, ajuste pequeno, sem função nova | `0.4.0` → `0.4.1` |
| **Menor (minor)** | Função nova que não quebra o que já existia | `0.4.0` → `0.5.0` |
| **Maior (major)** | Mudança grande ou que quebra compatibilidade; `1.0.0` quando estiver pronto para vender como produto estável | `0.9.0` → `1.0.0` |

Regras simples:

- A versão mora em **um lugar só**: `__version__` em
  `miranda_wifi_guard/__init__.py`. Pacote (`pyproject.toml`), CLI
  (`--version`) e interface leem dali. Nunca edite versão em outro arquivo.
- Tag no GitHub é a versão com `v` na frente: versão `0.5.0`, tag `v0.5.0`.
- Toda versão lançada ganha uma seção datada no `CHANGELOG.md`.
- Nunca reutilize número de versão já publicado. Errou? Lança a próxima.

## Passo a passo de um lançamento

### 1. Durante o trabalho

Anote cada mudança na seção **Não lançado** do `CHANGELOG.md`, no grupo
certo: `Adicionado`, `Alterado`, `Corrigido`, `Removido` ou `Segurança`.
Escreva para o cliente entender, não só para programador.

### 2. Fechar a versão

1. Escolha o número novo pela tabela acima.
2. Edite `__version__` em `miranda_wifi_guard/__init__.py`.
3. No `CHANGELOG.md`, transforme **Não lançado** em
   `## [X.Y.Z] - AAAA-MM-DD` com a data real do lançamento, crie uma seção
   **Não lançado** vazia acima e atualize os links no fim do arquivo.
4. Rode os testes e confira que passam:

   ```bat
   py -3 -m unittest discover -s tests
   py -3 -m miranda_wifi_guard --version
   ```

   No Linux, troque `py -3` por `python3`.
5. Abra o sistema (`INICIAR.bat` ou `serve`) e confira a versão no
   cabeçalho e no rodapé, e o botão **Verificar atualização**.

### 3. Publicar no GitHub

Com Git instalado, na pasta do projeto:

```bat
git add .
git commit -m "release: vX.Y.Z"
git tag vX.Y.Z
git push origin main
git push origin vX.Y.Z
```

Sem Git, pela página do repositório: suba os arquivos alterados e crie a
tag no passo da release abaixo, escolhendo **Create new tag**.

### 4. Criar a release

1. Abra https://github.com/Mirandadevelopment/miranda-wifi-guard/releases
2. Clique em **Draft a new release**.
3. Em **Choose a tag**, selecione `vX.Y.Z` (ou crie a tag nova ali).
4. Título: `Miranda Wi-Fi Guard vX.Y.Z` mais um resumo curto, por exemplo
   `Miranda Wi-Fi Guard v0.5.0 · relatório em PDF`.
5. Na descrição, cole a seção da versão do `CHANGELOG.md` e termine com o
   limite defensivo: somente rede própria ou autorizada, sem descoberta
   ou teste de senha.
6. Deixe **Set as the latest release** marcado e clique em
   **Publish release**. Não marque pré-lançamento para versão de cliente.

É essa release que o botão **Verificar atualização** e o comando
`check-update` consultam. Sem release publicada, o sistema avisa que ainda
não há release e ninguém é enganado.

### 5. Conferir como cliente

1. Numa cópia antiga do projeto, clique em **Verificar atualização** ou rode:

   ```bat
   py -3 -m miranda_wifi_guard check-update
   ```

2. Tem que aparecer a versão nova, as novidades e o link da release.
3. Baixe o ZIP da release, extraia numa pasta nova e rode o `INICIAR.bat`.
   O sistema **nunca** baixa nem substitui código sozinho: atualizar é
   sempre baixar a release nova com confirmação da pessoa.

## Checklist de lançamento

- [ ] Mudanças anotadas no `CHANGELOG.md`, em linguagem de cliente
- [ ] Número escolhido: patch, minor ou major, sem reutilizar versão antiga
- [ ] `__version__` atualizado em `miranda_wifi_guard/__init__.py` (só ali)
- [ ] Seção do changelog datada com a data real e links do fim atualizados
- [ ] Testes passando e `--version` mostrando o número novo
- [ ] Sistema aberto conferido: versão no cabeçalho/rodapé e scan funcionando
- [ ] Nenhum dado real de cliente, rede de vizinho, senha ou segredo nos arquivos
- [ ] Commit e tag `vX.Y.Z` publicados no nome de Allan Miranda
- [ ] Release publicada como **latest**, com novidades e limite defensivo
- [ ] Verificação de atualização testada a partir da versão anterior
- [ ] ZIP da release baixado e `INICIAR.bat` testado como cliente

## Ritmo que mostra evolução

Não precisa lançar todo dia. Um lançamento pequeno e honesto por semana,
com changelog claro, mostra mais profissionalismo que dez mudanças sem
registro. Correção urgente vira patch no mesmo dia; função nova espera
juntar e vira minor. Quando o sistema estiver redondo para vender,
`1.0.0` marca a virada para produto estável.

Autor: Allan Miranda, como Mirandadeveloper.
