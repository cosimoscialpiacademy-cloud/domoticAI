# domoticAI

Un assistente personale in italiano che **comanda davvero i dispositivi di casa**, non solo ne parla.

Nasce come riscrittura di [jarvis-base](https://github.com/AndreaBuzzatti/jarvis-base) di Andrea Buzzatti — da cui
riprende l'idea e il tono del cervello conversazionale (Groq/Gemini gratuiti) — ma con una differenza di fondo:
qui il modello ha a disposizione degli **strumenti reali** (via [Home Assistant](https://www.home-assistant.io/))
per accendere, spegnere e leggere lo stato dei dispositivi, non un prompt che gli vieta di farlo.

Pensato per girare **sempre attivo** su un Raspberry Pi 5 in casa.

## Come è fatto

```
app/
  config.py          impostazioni (legge .env)
  home_assistant.py  client verso Home Assistant: qui si tocca davvero un dispositivo
  dispositivi.py      "presa soggiorno" (come lo chiami tu) -> switch.presa_soggiorno (Home Assistant)
  tools.py            gli strumenti domotici che il cervello può chiamare: lista/stato/accendi/spegni
  meteo.py            previsioni del tempo (Open-Meteo, gratuito)
  cervello.py         Groq + Gemini con tool-calling: qui il modello decide se e quale strumento chiamare
  main.py             server FastAPI: pagina web + endpoint /chat, /dispositivi, /stato
web/index.html        pagina di chat minimale
config/dispositivi.example.yaml   da copiare in dispositivi.yaml e compilare con i tuoi dispositivi
docker-compose.yml     Home Assistant + domoticAI, pensati per girare insieme sul Pi
tests/                 test automatici (non serve hardware reale per farli passare)
```

Differenza principale da `jarvis-base`: lì il prompt diceva esplicitamente "non puoi comandare dispositivi di
casa". Qui il cervello ha accesso a strumenti veri (`lista_dispositivi`, `stato_dispositivo`,
`controlla_dispositivo`) che parlano con Home Assistant via REST API: quando dici "accendi la presa del
soggiorno", il modello chiama lo strumento, lo strumento chiama Home Assistant, Home Assistant accende
davvero la presa.

## Cosa manca ancora rispetto a jarvis-base (prossimi passi)

Questa prima versione si concentra sul pezzo nuovo (il controllo domotico reale). Non ancora portati dal
progetto originale, in ordine di priorità:
- **Voce**: wake-word offline (Vosk) e voce locale (Kokoro) — serve il microfono del Pi, non testabile da qui.
- **Telegram**: chat e vocali da fuori casa.
- **Posta**: controllo periodico Gmail con avviso delle email importanti.
- **Note/memoria**: appunti con ricerca semantica.

Si portano uno per uno, seguendo lo stesso pattern di `tools.py`/`cervello.py` già pronto.

## Stato di questa fase (fatto e verificato qui, senza hardware)

- [x] Riscritto il server su FastAPI (async, niente più `http.server` fatto in casa)
- [x] Client Home Assistant con gestione errori (token scaduto, entità inesistente, Home Assistant irraggiungibile)
- [x] Registro dispositivi: nome parlato -> entity_id, con tolleranza ai piccoli errori di trascrizione vocale
- [x] Strumenti di tool-calling (`lista_dispositivi`, `stato_dispositivo`, `controlla_dispositivo`, `meteo_attuale`)
  implementati sia per Groq che per Gemini
- [x] 14 test automatici (client Home Assistant mockato, dispatch degli strumenti, impostazioni)
- [x] Docker Compose con Home Assistant + domoticAI pronti per il Pi
- [x] Provato dal vivo con un Home Assistant finto che simula `switch.presa_soggiorno`: comando "accendi" /
  "spegni" eseguito con vere chiamate HTTP, stato verificato prima e dopo

Non provato da qui (richiede la tua rete di casa): un vero Home Assistant, la tua presa LSC Smart Connect reale,
la voce, Telegram, la posta.

## Come provarlo per la prima volta con la presa vera (anche oggi, non serve ancora il Pi)

L'integrazione Tuya di Home Assistant passa dal cloud di Tuya, non da una connessione diretta alla presa:
**non serve che il computer sia sulla stessa rete Wi-Fi della presa**, basta che entrambi abbiano internet.
Puoi fare questa prova anche da un Mac su una rete completamente diversa (es. Starlink) mentre la presa resta
sul Wi-Fi di casa — serve solo Docker. Quando arriva il Raspberry Pi 5 sposti la stessa cartella lì, a casa,
e resta acceso per sempre (lì sì che dovrà stare sulla rete di casa, per la voce e per restare sempre attivo).

1. **Clona questo repository** sul computer che useragli, e vai nella cartella.
2. **Account Tuya IoT** (gratuito, serve per collegare la presa LSC Smart Connect a Home Assistant):
   - Installa l'app **Smart Life** sul telefono e aggiungi lì la presa, se non l'hai già fatto.
   - Vai su [iot.tuya.com](https://iot.tuya.com), crea un account, crea un progetto "Smart Home Basic",
     collega il tuo account Smart Life da "Devices" -> "Link Tuya App Account" (ti dà un QR code da
     scansionare nell'app Smart Life). Prendi nota di **Access ID** e **Access Secret** del progetto.
3. **Avvia Home Assistant**: `docker compose up -d homeassistant`, apri `http://<ip-di-questo-computer>:8123`,
   crea il tuo utente. Vai su **Impostazioni -> Dispositivi e servizi -> Aggiungi integrazione -> Tuya**,
   inserisci Access ID e Access Secret: la presa compare da sola.
4. **Trova l'entity_id**: Impostazioni -> Dispositivi e servizi -> Entità, cerca la tua presa (qualcosa come
   `switch.presa_soggiorno`).
5. **Crea il token**: clicca il tuo nome utente (in basso a sinistra in Home Assistant) -> in fondo alla
   pagina, "Token di accesso a lunga scadenza" -> "Crea token". Copialo, non lo rivedrai più.
6. **Configura domoticAI**:
   ```bash
   cp .env.example .env     # poi apri .env e compila:
   #   GROQ_API_KEY=...     (gratis su console.groq.com/keys)
   #   HOME_ASSISTANT_TOKEN=... (il token del punto 5)
   cp config/dispositivi.example.yaml config/dispositivi.yaml
   # poi apri dispositivi.yaml e metti il vero entity_id del punto 4
   ```
7. **Avvia domoticAI**: `docker compose up -d jarvis`, apri `http://<ip-di-questo-computer>:8765`.
8. Scrivi nella chat: **"Accendi la presa del soggiorno"**. La presa vera si accende.

## Verso il Raspberry Pi 5 (quando arriva)

- Scheda SD/SSD con Raspberry Pi OS (64 bit), Docker e Docker Compose installati.
- Clona il repository (o copia la cartella con il `.env` e `dispositivi.yaml` già compilati) sul Pi.
- `docker compose up -d`: Home Assistant e domoticAI partono insieme e si riavviano da soli
  (`restart: unless-stopped`) a ogni riavvio del Pi — questo è il "sempre attivo".
- Da lì si aggiungono voce, Telegram e posta (vedi sopra).

## Avviso di sicurezza

Non esporre mai `8123` o `8765` direttamente su internet (port forwarding): Home Assistant e domoticAI sono
pensati per restare sulla rete di casa. Per usarli da fuori casa, una rete privata come
[Tailscale](https://tailscale.com) è la via sicura.

## Test

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```
