# Casa Hermes · kit di avvio

Un solo computer sempre acceso, con **Home Assistant** per la domotica e **Hermes Agent** di Nous Research per
interpretare le richieste. **Tito** rimane l'assistente personale. Nessun dispositivo è ancora collegato.

Questo repository contiene il file Compose del passo 1 (solo Home Assistant) e questa lista di collaudo.

## Hardware

- Se hai già un **Raspberry Pi 5 da 4 GB**: riusalo. Alimentatore ufficiale 27 W, case ventilato, Ethernet e SSD
  128–256 GB con adattatore compatibile; non comprare una seconda scheda se li possiedi già.
- Se compri da zero: preferenza per **mini PC ricondizionato con 8 GB e SSD**, non oltre 170 € come tetto obiettivo.
  Un Pi 5 resta valido ma confronta il totale con alimentatore, raffreddamento e memoria realmente inclusa.
- Non servono per partire NAS, ponte Zigbee o abbonamenti aggiuntivi.

## Collaudo in ordine

### 1. Host e Home Assistant

Host Debian o Raspberry Pi OS Lite 64 bit, Docker Compose, disco SSD e cavo Ethernet.

```bash
git clone https://github.com/cosimoscialpiacademy-cloud/domoticAI.git
cd domoticAI
docker compose config      # verifica la configurazione prima di avviare
docker compose up -d
```

Poi apri `http://<ip-dell-host>:8123` dalla rete locale e crea l'utente di Home Assistant.

Il file Compose include **solo Home Assistant**; non installa Hermes, non tocca il router e non contiene
credenziali. I dati di Home Assistant finiscono in `ha-config/`, che resta sull'host (è esclusa da Git).

### 2. Una sola lampadina Action

Aggiungi una sola lampadina Action. Se compatibile con Smart Life/Tuya Smart, prova accensione, spegnimento e
luminosità dentro Home Assistant. Non ripristinare in massa gli altri dispositivi: le procedure dipendono da
modello e firmware.

### 3. Roborock

Con il modello Roborock identificato, verifica l'integrazione ufficiale. Collauda stato, avvio e rientro alla base
dentro Home Assistant prima di esporli a Hermes. La normale integrazione Roborock usa anche il servizio del
produttore.

### 4. Hermes

Installa Hermes su processo o container **separato** dai dati di Home Assistant, usando solo la documentazione
Nous Research. Verifica prima la modalità senza azioni reali. L'host ospita il servizio, non un modello AI
avanzato: l'eventuale modello remoto va configurato separatamente, con un tetto di spesa se a consumo.

### 5. iPhone

Collega l'iPhone alla dashboard di Home Assistant in rete locale. Per accedere da fuori, valuta una VPN privata;
**non inoltrare porte dal router**.

### 6. Tito → Hermes (solo dopo il collaudo)

- Autenticazione dedicata, registro delle richieste, regole verificate da un componente esterno al modello, non
  solo nel prompt.
- Parti da questa lista: stato / accensione / spegnimento della **sola lampadina di prova**.
- Dopo verifica aggiungi gli script espliciti del Roborock.
- Niente camere, porte, accessi o account.
- **Non passare a Tito un token amministrativo di Home Assistant.**
- Prova anche che un comando non previsto venga rifiutato senza effetti.

## Dopo

Matter nativo è un passaggio successivo: per il supporto ufficiale puoi prevedere Home Assistant OS in macchina
virtuale su mini PC, con Hermes separato sullo stesso host.

## Documentazione ufficiale

- Hermes: https://hermes-agent.nousresearch.com/docs/getting-started/platform-support
- Hermes e Home Assistant: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/homeassistant
- Hermes A2A: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/a2a
- Home Assistant Container: https://www.home-assistant.io/installation/linux#install-home-assistant-container
- Dispositivi: https://www.home-assistant.io/integrations/tuya/ · https://www.home-assistant.io/integrations/roborock/ · https://www.home-assistant.io/integrations/matter/
