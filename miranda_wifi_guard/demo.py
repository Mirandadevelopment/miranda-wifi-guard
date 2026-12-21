"""Dados fictícios para demonstração em qualquer sistema."""

from .core import Network


def demo_networks() -> list[Network]:
    return [
        Network.from_dict({
            "ssid": "MirandaLab-5G",
            "bssid": "02:00:00:00:10:01",
            "signal": 82,
            "channel": 44,
            "frequency_mhz": 5220,
            "security": "WPA3",
            "wps": False,
            "vendor": "Equipamento fictício",
            "notes": "Rede demo, não existe de verdade.",
        }),
        Network.from_dict({
            "ssid": "Casa-Demo-2.4G",
            "bssid": "02:00:00:00:10:02",
            "signal": 64,
            "channel": 6,
            "frequency_mhz": 2437,
            "security": "WPA2",
            "wps": True,
            "vendor": "Roteador fictício",
            "notes": "Exemplo para mostrar alerta de WPS.",
        }),
        Network.from_dict({
            "ssid": "TPLINK-DEMO",
            "bssid": "02:00:00:00:10:03",
            "signal": 48,
            "channel": 6,
            "frequency_mhz": 2437,
            "security": "WPA2",
            "wps": None,
            "notes": "Exemplo fictício de SSID padrão e canal repetido.",
        }),
        Network.from_dict({
            "ssid": "Visitas-Demo",
            "bssid": "02:00:00:00:10:04",
            "signal": 57,
            "channel": 11,
            "frequency_mhz": 2462,
            "security": "open",
            "wps": False,
            "notes": "Rede aberta fictícia para demonstrar risco crítico.",
        }),
    ]
