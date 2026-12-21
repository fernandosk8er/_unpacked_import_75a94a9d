# Bot IQ Option — motor mecánico (lector_velas + lector_pulso)

Automatiza el motor **mecánico** de tu proyecto (goles, retardo, apagón,
override por tag, solitario) para operar EUR/USD OTC en IQ Option vía
`iqoptionapi`. **No incluye** el marco cualitativo narrativo del `.md` —
por decisión explícita tuya, la decisión de cada vela la toma únicamente
`lector_velas.py` + `lector_pulso.py` (este último solo aporta datos de
diagnóstico al log, no influye en la decisión).

## Instalación

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Configuración (archivo `.env`)

Las variables se leen automáticamente de un archivo `.env` en esta misma
carpeta (`config.py` lo carga solo, no hace falta exportar nada a mano).

### En Windows

1. Copia `.env.example` y renombra la copia a `.env` (así, sin nada más).
   **Cuidado con la extensión oculta:** si el Explorador de Windows tiene
   ocultas las extensiones de archivo, al renombrar puede quedar
   `.env.txt` en vez de `.env`. Para verlo/evitarlo:
   - Explorador → pestaña **Vista** → activa **"Extensiones de nombres
     de archivo"**. Ahí deberías ver que el archivo dice `.env` y no
     `.env.example.txt` ni similar.
   - O más simple, desde PowerShell dentro de la carpeta `iqbot`:
     ```powershell
     Copy-Item .env.example .env
     notepad .env
     ```
     `notepad` te lo abre directo para editarlo — completa `IQ_EMAIL`,
     `IQ_PASSWORD` y lo demás, guarda, cierra.

2. Instala las dependencias (incluye `python-dotenv`, que es lo que lee
   el archivo):
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Corre el bot normal, sin exportar nada:
   ```powershell
   python main.py
   ```

### Contenido del `.env`

```
IQ_EMAIL=tu_correo@ejemplo.com
IQ_PASSWORD=tu_password
IQ_ACCOUNT_TYPE=PRACTICE
IQ_ACTIVE=EURUSD-OTC
IQ_STAKE=1.0
IQ_EXPIRATION_MIN=1
IQ_MAX_DAILY_LOSS=20.0
IQ_MAX_CONSECUTIVE_LOSSES=4
```

Ver `.env.example` para la lista completa con comentarios, y `config.py`
para los defaults de cada variable si la omites.

**Importante:** el archivo `.env` contiene tu contraseña en texto plano.
Ya está listado en `.gitignore` para que nunca se suba a git por
accidente — no lo compartas ni lo pegues en ningún chat o issue público.

Si alguna vez quieres sobreescribir una variable puntualmente sin tocar
el `.env` (por ejemplo para una prueba rápida), una variable de entorno
puesta a mano en PowerShell le gana al `.env`:
```powershell
$env:IQ_STAKE = "2.0"
python main.py
```

## Ejecutar

```bash
python3 main.py
```

Abre **http://127.0.0.1:8765** en el navegador — ese es el panel.

El bot corre en loop indefinido: captura la vela en curso, evalúa la que
acaba de cerrar, decide si opera la siguiente, espera el resultado, lo
registra, repite. `Ctrl+C` para parar limpio.

## Panel e interruptor de "operar en real"

El panel (`dashboard.py`) tiene un interruptor que **arranca siempre
apagado**, sin importar cómo haya quedado en la corrida anterior — es
intencional, para que reiniciar el proceso nunca reactive órdenes reales
por accidente.

- **Apagado (por defecto):** el bot captura, evalúa y predice con el
  mismo motor mecánico de siempre, pero **no abre ninguna operación
  real**. Aun así mide aciertos/fallos, porque para saber si "VERDE"
  predicho coincidió con el color real de la vela siguiente no hace
  falta haber arriesgado dinero — el bot ya captura esa vela de todos
  modos. Esto es justo lo que pediste: poder probar si las predicciones
  van bien antes de comprometer capital.
- **Prendido (desde el panel):** además de predecir, el bot llama a
  `broker.operar()` y arriesga dinero real, respetando los topes de
  `risk_manager.py`.
- Si una operación real queda abierta justo cuando apagas el
  interruptor, el bot espera igual su resultado real — no la abandona.

El panel muestra en vivo: estado de conexión, cuenta/activo/balance, PnL
del día y racha de pérdidas, contador de aciertos/fallos/doji y win rate
(medido siempre, esté o no el interruptor prendido), la tabla de las
últimas velas evaluadas (color real, predicción, mecanismos, si se operó
en real o no, resultado), y el log en vivo — las mismas líneas que
aparecen en consola.

Variables opcionales:

```bash
export IQ_DASHBOARD_HOST="127.0.0.1"   # cambiar si quieres exponerlo en la red local
export IQ_DASHBOARD_PORT=8765
```

## Qué es exactamente lo automatizado

- **`lector_velas.py` y `lector_pulso.py` están copiados sin modificar.**
  `signal_engine.py` los importa y llama directamente — no reescribe
  ningún mecanismo (goles, retardo, tags, turnos, proporción). Solo
  cambia la orquestación de `diagnostico()`: en vez de imprimir a
  consola, devuelve un diccionario estructurado.
- El **cooldown de riesgo** (10 min de suspensión tras un fallo de ALTA
  CONFIANZA) es el mismo mecanismo oficial del script original —
  persiste en `cooldown_estado.json`, sobrevive reinicios.
- Los **topes de pérdida diaria / racha de pérdidas** (`risk_manager.py`)
  son nuevos, agregados para este bot — no existían en el pipeline de
  backtesting porque ahí no hacía falta.

## Limitaciones que debes conocer antes de operar en `REAL`

### 1. Los "ticks" no son ticks reales del servidor
`iqoptionapi` no expone un stream de ticks crudo estable. El bot
reconstruye ticks **sondeando** (polling) el precio de la vela en
formación cada `IQ_POLL_INTERVAL` segundos (default 0.2s) y tratando
cada cambio de precio detectado como un tick, con timestamp de
**recepción local** — la misma convención que ya usas en tus
capturadores de Pepperstone/IBKR. Pero la resolución real está acotada
por la frecuencia de sondeo, no por el timing real del servidor. Dos
movimientos más rápidos que el intervalo de sondeo se ven como uno solo.
Esto puede subestimar latigazos (`dt<=1.05s`) o fusionar eventos que
deberían contar como pausa (`PAUSA_SEG=1.85s`).

**Recomendación concreta:** antes de operar en `REAL`, correr el bot en
`PRACTICE` una temporada, exportar `logs/senales_evaluadas.csv`, y
comparar la distribución de `dt` / número de goles contra vela
equivalente capturada con tu pipeline original de CSV, para confirmar
que el sondeo no está distorsionando el conteo.

### 2. Inconsistencia heredada del archivo original: Apagón sin Respuesta
El glosario de `lector_velas.py` dice que este mecanismo **no** debe
usarse en el veredicto ("por instrucción del autor"), pero el código
real de `diagnostico()` sí lo usa activamente. Es una discrepancia entre
comentario y código que ya existía en tu archivo — no algo introducido
acá. Este bot, por defecto, **respeta la intención documentada**
(`USAR_APAGON_SIN_RESPUESTA = False` en `config.py`, controlable con
`IQ_USAR_APAGON=1`). Si quieres el comportamiento exacto de
`diagnostico()` tal cual está hoy (con el bug), actívalo explícitamente.

### 3. El sistema mecánico, en tus propios backtests, no bate el punto de equilibrio
2,790 pares de velas: 49.4% general, 47.7% en Alta Confianza. Con el
payout típico de OTC (85-92%), el punto de equilibrio ronda 54-55%. Este
bot no cambia esa realidad — solo la ejecuta más rápido. Los topes de
riesgo (`IQ_MAX_DAILY_LOSS`, `IQ_MAX_CONSECUTIVE_LOSSES`) están para
acotar cuánto puede costar confirmar esto en vivo, no para arreglarlo.

### 4. No pude probar la conexión real
Este entorno no tiene acceso de red al dominio de IQ Option, así que
todo lo de arriba está verificado por: (a) lectura del código fuente
real de `iqoptionapi` instalado en este sandbox, y (b) pruebas
unitarias del motor de señal con datos simulados. La primera corrida
real con tus credenciales es la prueba de fuego — correla primero en
`PRACTICE`.

## Estructura

```
config.py          configuración vía variables de entorno
lector_velas.py     motor de goles/retardo/tags/solitario (sin modificar)
lector_pulso.py     turnos/proporción/descanso (sin modificar, solo informativo)
signal_engine.py    adapta ticks en vivo al formato de lector_velas, orquesta veredicto
broker_iq.py         conector real contra iqoptionapi
risk_manager.py      topes de pérdida diaria / racha de pérdidas
trade_logger.py      CSV de señales evaluadas y operaciones ejecutadas
main.py               loop principal
logs/                 se crea al correr — senales_evaluadas.csv, operaciones_ejecutadas.csv
```
