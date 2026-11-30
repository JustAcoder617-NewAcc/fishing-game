"""
WorldService — horário, clima e eventos mundiais, todos derivados do relógio do servidor.

Como é determinístico (hash do intervalo de tempo), todos os jogadores conectados recebem
exatamente o mesmo estado: isso funciona como um "anúncio para todos os jogadores".
"""
import hashlib
import time

from game.config.island_config import ISLANDS
from game.config.event_config import (
    DAY_LENGTH_SECONDS, WEATHER_SLOT_SECONDS, EVENT_SLOT_SECONDS, EVENT_DURATION_SECONDS, EVENT_CHANCE, EVENTS,
)


def _hash01(*parts) -> float:
    """Número pseudoaleatório estável entre 0 e 1 a partir de qualquer chave."""
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:8], 16) / 0xFFFFFFFF


def time_of_day(now: float) -> float:
    """Hora do jogo (0..24). Um dia dura DAY_LENGTH_SECONDS reais."""
    return (now % DAY_LENGTH_SECONDS) / DAY_LENGTH_SECONDS * 24.0


def is_night(now: float) -> bool:
    """Noite entre 19h e 6h do horário do jogo."""
    h = time_of_day(now)
    return h >= 19 or h < 6


def active_event(now: float):
    """Evento ativo agora (ou None) e horário de término."""
    slot = int(now // EVENT_SLOT_SECONDS)
    start = slot * EVENT_SLOT_SECONDS
    if now - start > EVENT_DURATION_SECONDS or _hash01("evt", slot) > EVENT_CHANCE:
        return None, None
    event = EVENTS[int(_hash01("evtpick", slot) * len(EVENTS)) % len(EVENTS)]
    return event, start + EVENT_DURATION_SECONDS


def weather_for(island: dict, now: float) -> str:
    """Clima da ilha no intervalo atual. Um evento ativo da ilha força seu próprio clima."""
    event, _ = active_event(now)
    if event and event["island"] == island["id"]:
        return event["weather"]
    slot = int(now // WEATHER_SLOT_SECONDS)
    options = island["weathers"]
    return options[int(_hash01("w", island["id"], slot) * len(options)) % len(options)]


def world_state(now: float | None = None) -> dict:
    """Estado completo do mundo enviado ao cliente (GET /api/world)."""
    now = now or time.time()
    event, ends = active_event(now)
    return {
        "server_time": now,
        "time_of_day": round(time_of_day(now), 3),
        "is_night": is_night(now),
        "day_length": DAY_LENGTH_SECONDS,
        "weather": {i["id"]: weather_for(i, now) for i in ISLANDS},
        "event": event,
        "event_ends_at": ends,
    }
