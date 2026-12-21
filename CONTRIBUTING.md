# Contribuindo

Obrigado por ajudar o Miranda Wi-Fi Guard a ficar melhor.

## Antes de começar

- Use e teste apenas em redes próprias ou autorizadas.
- Não proponha quebra de senha, captura de tráfego, exploração de WPS, força bruta ou invasão. Este projeto é defensivo.
- Não inclua SSID, BSSID, endereço ou dados reais de terceiros em issues, testes ou exemplos.

## Desenvolvimento

```bash
python3 -m unittest discover -s tests -v
python3 -m miranda_wifi_guard audit --demo
```

## Pull requests

- Explique o problema e a mudança.
- Adicione ou atualize testes quando mudar comportamento.
- Mantenha o projeto sem dependências externas, salvo discussão prévia.
- Preserve acessibilidade, responsividade e redução de movimento no dashboard.
- Atualize o README quando um recurso novo realmente funcionar.

Autor do projeto: Allan Miranda, como Mirandadeveloper.
