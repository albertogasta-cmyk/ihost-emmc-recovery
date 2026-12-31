# SONOFF iHost: recupero dopo un aggiornamento andato male

🇬🇧 [English version](README.md)

Come ho rimesso in funzione un SONOFF iHost bloccato con la **luce rossa lampeggiante** dopo un aggiornamento firmware, senza reset di fabbrica e senza riscrivere il firmware. Dispositivi, scene e rete Zigbee si sono salvati.

La guida ufficiale non prevede una procedura per questo caso. Qui si usano la porta seriale di debug e U-Boot per raggiungere la memoria interna da un computer.

> **Da leggere prima.** Ha funzionato su **un solo** apparecchio: iHost AIBridge-26, "AI-Bridge Base Board V1.2 2023-01-03", eWeLink CUBE 2.16.0, dicembre 2026. Il tuo guasto può essere diverso. Bisogna aprire il guscio, e i passi 5 e 6 scrivono sulla memoria interna: non saltare la copia del passo 4. Lo fai a tuo rischio. Il progetto non è affiliato a SONOFF o eWeLink.

## Cosa si era guastato

Tre problemi distinti, ognuno nascosto dal precedente:

| # | Problema | Cosa si vede | Rimedio |
|---|---|---|---|
| 1 | Avvio rimasto impostato su **microSD**, senza una scheda avviabile | Luce rossa che lampeggia senza fine, porta Ethernet spenta | Tasto Mute all'accensione (passo 2) |
| 2 | Partizione dati **piena al 100%**: 27 archivi di log da circa 78 MB creati in 6 minuti | Si avvia e risponde al ping, ma la pagina web non si apre o dà errore 502 | `free_space.sh` (passo 5) |
| 3 | `meta.json` rimasto **vuoto** quando è finito lo spazio: CUBE va in errore a ogni avvio | Come sopra, anche con spazio libero | `fix_empty_meta.sh` (passo 6) |

I guai sono cominciati il giorno dell'aggiornamento. Che cosa di preciso abbia impostato l'avvio su microSD e creato gli archivi non è noto.

## Cosa non fare

- **Non tenere premuto Reset per 10 secondi.** È il reset di fabbrica: può cancellare impostazioni e abbinamenti Zigbee.
- **Non riscrivere tutto in modalità MaskROM** prima di aver provato questa strada.
- **Non premere "Inizializza"** se macOS dice che il disco non è leggibile (passo 3). Premi *Ignora*.

## Cosa serve

- Un adattatore USB-seriale a 3,3 V che regga **1.500.000 baud** (io ho usato un FT232RL).
- 3 cavetti. Non ho saldato: è bastato un elastico per tenere fermi i pin nei fori.
- Un Mac con Python 3 ed e2fsprogs: `brew install e2fsprogs`. I due script `.py` sono solo per macOS. Su Linux, al loro posto, usa un qualsiasi terminale seriale; agli script `.sh` basta e2fsprogs, ma li ho provati solo su macOS.
- Circa 8 GB liberi per la copia.

## Dove sono le cose

![Scheda base dell'iHost con i punti usati in questa guida](docs/base-board.jpg)

| | Parte | Si usa in |
|---|---|---|
| **A** | Porta seriale di debug, 3 fori | Passi da 1 a 6 |
| **B** | Porta USB-C | Alimentatore nei passi 2 e 7, computer nei passi da 3 a 6 |
| **C** | Alloggiamento microSD | Lascialo vuoto fino al passo 7 |
| **D** | I 4 tasti superiori, uno è Mute | Passo 2 |

## 1. Collegare la porta seriale

![Adattatore FT232 collegato alla porta seriale dell'iHost](docs/step1-serial.jpg)

Usa la **fila posteriore da 3 fori** (A). Quella davanti da 5 (`BL_TX`, `BL_RX`...) appartiene a un altro chip.

| Adattatore | iHost |
|---|---|
| GND | GND |
| RXD | UTX2 |
| TXD | URX2 |
| VCC | **non collegato** |

Metti l'adattatore su **3,3 V**: con 5 V puoi rovinare il processore. Sul mio il ponticello deve unire `3V3` e `VCC`, come nella foto. Il tuo può avere i pin in un altro ordine: segui i nomi stampati.

Dal vero era così, con un elastico a tenere fermi i pin:

<img src="docs/uart-wiring.jpg" alt="I tre fili tenuti da un elastico" width="420">

## 2. Leggere i messaggi di avvio

**Collegati adesso:** FT232 sulla porta seriale, iHost sul suo alimentatore.

Togli la microSD, avvia la registrazione e **solo dopo** dai corrente all'iHost:

```bash
python3 scripts/serial_log.py /dev/cu.usbserial-XXXX boot.log 1500000 300
```

Se non arriva nulla, scambia TX e RX. Se arrivano caratteri senza senso, la velocità è sbagliata.

Se nel log c'è questo, hai il problema 1:

```
read boot type from vendor storage: sd
last boot_type is sd, ... so boot from sd
```

Togli corrente, ridalla e **premi più volte il tasto Mute (♪, il terzo da sinistra) per circa 5 secondi**. Se il guscio è aperto, appoggia il coperchio sulla scheda per vedere quale dei 4 tasti (D) sta sotto il simbolo ♪. Nel log devono comparire `KEY press ok!` e `write boot type to emmc and boot from emmc`. Aspetta 5 minuti: se la luce diventa blu fissa e la pagina web si apre, hai finito.

## 3. Vedere la memoria interna come disco USB

**Collegati adesso:** FT232 come prima, e la USB-C dell'iHost al computer **al posto** dell'alimentatore.

![USB-C al computer, FT232 ancora collegato, niente microSD](docs/step3-usb.jpg)

1. Togli corrente all'iHost e chiudi ogni registrazione sulla porta seriale.
2. Avvia lo script:

```bash
python3 scripts/uboot.py /dev/cu.usbserial-XXXX ums.log scripts/uboot-ums.txt
```

3. Collega la **USB-C dell'iHost al computer** (da lì prende anche la corrente).
4. Lo script ferma U-Boot al prompt `=>` e lancia `ums 0 mmc 0`. La memoria compare come disco da circa 7,8 GB:

```bash
diskutil list external
```

Da qui in poi `diskX` è quel disco. **Controlla il numero ogni volta**: può cambiare.

Per guardare senza modificare nulla usa invece `scripts/uboot-read.txt`.

## 4. Copia completa

I passi 4, 5 e 6 usano gli stessi collegamenti del passo 3: non toccare i cavi.

Non scambiare `if` e `of`: scriveresti sulla memoria dell'iHost.

```bash
sudo dd if=/dev/rdiskX of=ihost_emmc.img bs=4m status=progress
```

Deve finire a circa 7,8 GB. **Tieni il file privato**: contiene token di accesso, chiavi e tutta la tua configurazione.

## 5. Liberare lo spazio

La partizione dati è la numero 7, con etichetta `oem`. Lo script si ferma se l'etichetta è diversa, ripara il filesystem e cancella solo gli archivi `/download/logs/<13 cifre>.tar.gz`.

```bash
sudo bash scripts/free_space.sh /dev/diskXs7
```

Nel mio caso lo spazio libero è passato da 4 MB a 1,8 GB.

## 6. Togliere il file vuoto

Cancella `/.aibridge-cube/meta/meta.json` solo se è esattamente di 0 byte. CUBE lo ricrea al prossimo avvio. La rete Zigbee sta in un altro file, che non viene toccato.

```bash
sudo bash scripts/fix_empty_meta.sh /dev/diskXs7
```

## 7. Riavviare

1. Stacca la USB-C dal computer. Puoi togliere anche i fili dell'FT232.
2. Alimenta l'iHost con il suo alimentatore (5 V, 2 A), **senza microSD**.
3. Dopo circa 5 minuti apri `http://ihost.local` o il suo indirizzo IP.
4. Fai un backup da *Impostazioni → Backup & Restore*.
5. Spegnilo, rimetti la microSD e riaccendilo.

## Dispositivi doppi dopo l'aggiornamento

L'aggiornamento a CUBE v2 ha anche creato 20 **dispositivi Zigbee doppi**: stesso apparecchio, nuovo ID che comincia con `0x`, nome generico, offline. Le scene puntavano ancora ai vecchi ID. Per me ha funzionato così, un dispositivo alla volta: eliminare **entrambe** le voci, riabbinare il dispositivo, poi ripristinare nome, stanza e scene. Prima annotati le scene.

## Prima del prossimo aggiornamento

Fai un backup, controlla lo spazio libero e resta a casa mentre lavora.

## Licenza

[MIT](LICENSE). Qui non c'è alcun firmware SONOFF o eWeLink.
