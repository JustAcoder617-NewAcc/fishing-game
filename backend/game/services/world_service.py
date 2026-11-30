"""
WorldService — horário, clima e eventos mundiais, todos derivados do relógio do servidor.

Como é determinístico (hash do intervalo de tempo), todos os jogadores conectados recebem
exatamente o mesmo estado: isso funciona como um "anúncio para todos os jogadores".

Eventos "forçados" (Totem da Radiação) ficam em memória do processo e valem para todos os
jogadores deste servidor. Limitação conhecida: não persistem restart e não são compartilhados
entre múltiplos workers — nesse caso seria necessário guardar o estado no MongoDB/Redis.
"""
import hashlib
import time

from game.config.island_config import ISLANDS
from game.config.event_config import (
    DAY_LENGTH_SECONDS, WEATHER_SLOT_SECONDS, EVENT_SLOT_SECONDS, EVENT_DURATION_SECONDS, EVENT_CHANCE,
    EVENT_BY_ID, RANDOM_EVENTS, event_applies_to,
)

_forced_event: dict | None = None
_forced_until: float = 0.0


def force_event(event_id: str, now: float | None = None):
    """Inicia um evento mundial imediatamente (ex.: Totem da Radiação)."""
    global _forced_event, _forced_until
    if now is None:
        now = time.time()
    event = EVENT_BY_ID.get(event_id)
    if not event:
        raise ValueError("Evento mundial inexistente.")
    current, _ = active_event(now)
    if current:
        raise ValueError("Já existe um evento mundial ativo. Aguarde ele terminar.")
    _forced_event = event
    _forced_until = now + event.get("duration", EVENT_DURATION_SECONDS)
    return event, _forced_until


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
    """Evento ativo agora (ou None) e horário de término.

    Prioridade: evento forçado (totem) > evento sorteado pelo relógio do mundo.
    Eventos marcados como "totem_only" NUNCA entram no sorteio aleatório.
    """
    global _forced_event, _forced_until
    if _forced_event:
        if now < _forced_until:
            return _forced_event, _forced_until
        _forced_event, _forced_until = None, 0.0
    slot = int(now // EVENT_SLOT_SECONDS)
    start = slot * EVENT_SLOT_SECONDS
    if now - start > EVENT_DURATION_SECONDS or _hash01("evt", slot) > EVENT_CHANCE:
        return None, None
    event = RANDOM_EVENTS[int(_hash01("evtpick", slot) * len(RANDOM_EVENTS)) % len(RANDOM_EVENTS)]
    return event, start + EVENT_DURATION_SECONDS


def weather_for(island: dict, now: float) -> str:
    """Clima da ilha no intervalo atual. Um evento ativo da ilha força seu próprio clima."""
    event, _ = active_event(now)
    # Eventos globais não têm clima próprio (weather=None) e não forçam o clima das ilhas.
    if event and event.get("weather") and event_applies_to(event, island["id"]):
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
