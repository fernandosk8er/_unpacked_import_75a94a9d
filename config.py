"""
Configuracion del bot. TODO se lee de variables de entorno -- nunca de
texto plano commiteado al repo, para no dejar credenciales expuestas.

Estas variables se pueden cargar de dos formas (ver README.md):
    1. Exportandolas a mano en la terminal antes de correr el bot.
    2. Poniendolas en un archivo .env junto a este archivo -- se carga
       AUTOMATICAMENTE al importar config.py (ver load_dotenv() abajo).
       El .env NUNCA debe subirse a git (ya viene en .gitignore).

Ejemplo de .env (ver .env.example en esta misma carpeta):
    IQ_EMAIL=tu_correo@ejemplo.com
    IQ_PASSWORD=tu_password
    IQ_ACCOUNT_TYPE=PRACTICE
    IQ_ACTIVE=EURUSD-OTC
    IQ_STAKE=1.0
    IQ_MAX_DAILY_LOSS=20.0
    IQ_MAX_CONSECUTIVE_LOSSES=4
"""
import os
from dotenv import load_dotenv

# Busca un archivo .env en la misma carpeta que config.py (no en el
# directorio desde donde se ejecuta python) y carga sus variables al
# entorno del proceso. Si ya existe una variable de entorno real con el
# mismo nombre (por ejemplo puesta a mano con set/export), esa tiene
# prioridad -- override=False es el default de load_dotenv().
_ENV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
load_dotenv(dotenv_path=_ENV_PATH)


def _float_env(name, default):
    val = os.environ.get(name)
    return float(val) if val not in (None, "") else default


def _int_env(name, default):
    val = os.environ.get(name)
    return int(val) if val not in (None, "") else default


def _bool_env(name, default):
    val = os.environ.get(name)
    if val is None or val == "":
        return default
    return val.strip().lower() in ("1", "true", "yes", "si", "s")


IQ_EMAIL = os.environ.get("IQ_EMAIL")
IQ_PASSWORD = os.environ.get("IQ_PASSWORD")

# "PRACTICE" (demo) o "REAL". Por defecto PRACTICE aunque el usuario pida
# operar en vivo -- el cambio a REAL requiere ponerlo explicito, a
# proposito, para que no sea el default silencioso de un typo.
IQ_ACCOUNT_TYPE = os.environ.get("IQ_ACCOUNT_TYPE", "PRACTICE").upper()

IQ_ACTIVE = os.environ.get("IQ_ACTIVE", "EURUSD-OTC")

# Monto fijo por operacion, en la moneda de la cuenta.
IQ_STAKE = _float_env("IQ_STAKE", 1.0)

# Expiracion de la operacion en minutos (velas de 60s -> 1 minuto).
IQ_EXPIRATION_MIN = _int_env("IQ_EXPIRATION_MIN", 1)

# --- Topes de riesgo (0 = sin tope, no recomendado para cuenta REAL) ---
IQ_MAX_DAILY_LOSS = _float_env("IQ_MAX_DAILY_LOSS", 20.0)
IQ_MAX_CONSECUTIVE_LOSSES = _int_env("IQ_MAX_CONSECUTIVE_LOSSES", 4)
IQ_MAX_TRADES_PER_DAY = _int_env("IQ_MAX_TRADES_PER_DAY", 0)  # 0 = sin tope

# --- Mecanismos activos en la decision (ver signal_engine.py) ---
# El glosario de lector_velas.py documenta que 'apagon sin respuesta'
# NO deberia usarse en el veredicto (bug conocido, instruccion explicita
# del autor de no invocarlo). Pero el codigo de diagnostico() SI lo usa.
# Por defecto este bot respeta la INTENCION documentada (desactivado),
# no el comportamiento real del script original. Cambiar con cuidado.
USAR_APAGON_SIN_RESPUESTA = _bool_env("IQ_USAR_APAGON", False)

# Intervalo de sondeo de precio en vivo, en segundos. Determina la
# resolucion real de los "ticks" reconstruidos -- ver limitaciones en
# broker_iq.py y en el README.
POLL_INTERVAL_SEG = _float_env("IQ_POLL_INTERVAL", 0.2)

# Directorio de logs / estado persistente
LOG_DIR = os.environ.get("IQ_LOG_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs"))

# --- Panel web local (dashboard.py) ---
DASHBOARD_HOST = os.environ.get("IQ_DASHBOARD_HOST", "127.0.0.1")
DASHBOARD_PORT = _int_env("IQ_DASHBOARD_PORT", 8765)
# El interruptor de "operar en real" arranca SIEMPRE apagado al iniciar el
# proceso -- es una decision de seguridad a proposito, para que reiniciar
# el bot nunca reactive ordenes reales por accidente. Se prende a mano
# desde el panel.


def validar():
    faltantes = [n for n, v in (("IQ_EMAIL", IQ_EMAIL), ("IQ_PASSWORD", IQ_PASSWORD)) if not v]
    if faltantes:
        raise SystemExit(
            f"Faltan variables de entorno obligatorias: {', '.join(faltantes)}. "
            f"Ver instrucciones al inicio de config.py."
        )
    if IQ_ACCOUNT_TYPE not in ("PRACTICE", "REAL"):
        raise SystemExit("IQ_ACCOUNT_TYPE debe ser 'PRACTICE' o 'REAL'.")
