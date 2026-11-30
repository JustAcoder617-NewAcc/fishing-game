"""
EventConfig — eventos mundiais e relógio do mundo.

O WorldService usa o relógio do SERVIDOR para que todos os jogadores vejam o mesmo
horário, clima e evento ao mesmo tempo (anúncio global).

- island: ilha afetada. None = evento GLOBAL (vale em todas as ilhas).
- rarity_boost: soma na sorte do RaritySystem enquanto o evento estiver ativo.
- mutation_boost: soma na chance de mutação da ilha do evento.
- weather: clima forçado na ilha durante o evento (None em eventos globais).
- luck_multiplier: multiplica a sorte final (ex.: 8.0 = 8× sorte em todo o jogo).
- global_mutation/global_mutation_chance: força uma mutação global com certa chance
  (ex.: brilho_solar -> brilhante em 25% das capturas).
- totem_only: o evento NÃO entra no sorteio aleatório; só é iniciado pelo Totem da Radiação.
- duration: duração em segundos quando o evento é forçado (padrão: EVENT_DURATION_SECONDS).
- secret: espécies secretas cuja condição "event" é este id passam a poder aparecer.
"""

DAY_LENGTH_SECONDS = 24 * 60          # um dia do jogo = 24 minutos reais
WEATHER_SLOT_SECONDS = 4 * 60         # o clima de cada ilha muda a cada 4 minutos
EVENT_SLOT_SECONDS = 9 * 60           # a cada 9 minutos um evento pode começar...
EVENT_DURATION_SECONDS = 4 * 60       # ...e dura 4 minutos
EVENT_CHANCE = 0.7                    # chance de um slot ter evento

EVENTS = [
    {"id": "experimento", "name": "Experimento Científico", "island": "ciencia", "rarity_boost": 0.20, "mutation_boost": 0.10, "weather": "neblina",
     "message": "Um experimento saiu do controle na Ilha da Ciência! Espécies estranhas surgiram."},
    {"id": "despertar", "name": "Despertar nos Abismos", "island": "abismos", "rarity_boost": 0.30, "mutation_boost": 0.06, "weather": "tempestade",
     "message": "Algo despertou nos Abismos... criaturas raras estão subindo."},
    {"id": "erupcao", "name": "Erupção Energética", "island": "minas", "rarity_boost": 0.20, "mutation_boost": 0.12, "weather": "nublado",
     "message": "Uma erupção energética iluminou as Minas de Poder!"},
    {"id": "meteoros", "name": "Chuva de Meteoros", "island": "torre", "rarity_boost": 0.25, "mutation_boost": 0.10, "weather": "noite_estrelada",
     "message": "Uma chuva de meteoros cruza o céu da Torre da Visão!"},
    {"id": "tempestade_tropical", "name": "Tempestade Tropical", "island": "florestas", "rarity_boost": 0.20, "mutation_boost": 0.10, "weather": "tempestade",
     "message": "Uma tempestade tropical atinge as Florestas-Equatoriais!"},
    # ---- Eventos GLOBAIS (island=None): afetam todas as ilhas ao mesmo tempo ----
    {"id": "liberacao_poder_abissal", "name": "Liberação de Poder Abissal", "island": None, "rarity_boost": 0.0, "mutation_boost": 0.0, "weather": None,
     "luck_multiplier": 8.0, "global": True,
     "message": "O poder dos abismos se liberta! A sorte de todos os pescadores foi multiplicada por 8."},
    {"id": "brilho_solar", "name": "Brilho Solar", "island": None, "rarity_boost": 0.0, "mutation_boost": 0.0, "weather": None,
     "global_mutation": "brilhante", "global_mutation_chance": 0.25, "global": True,
     "message": "Um brilho solar atravessa os mares! Peixes capturados podem sair com a mutação Brilhante."},
    # ---- Evento exclusivo do Totem da Radiação (NÃO entra no sorteio aleatório) ----
    {"id": "radiativo", "name": "Evento Radiativo", "island": None, "rarity_boost": 0.0, "mutation_boost": 0.0, "weather": None,
     "global_mutation": "radiativo", "global_mutation_chance": 1.0, "global": True,
     "totem_only": True, "duration": 180,
     "message": "O Totem da Radiação foi ativado! Todo o arquipélago entra em estado radiativo: as capturas saem Radiativas."},
]
EVENT_BY_ID = {e["id"]: e for e in EVENTS}
# Apenas estes eventos podem ser sorteados pelo relógio do mundo.
RANDOM_EVENTS = [e for e in EVENTS if not e.get("totem_only")]


def event_applies_to(event: dict | None, island_id: str) -> bool:
    """Evento global (island None) vale em todas as ilhas; senão, só na ilha indicada."""
    return bool(event) and (event.get("island") is None or event.get("island") == island_id)

# Bônus de sorte por condição do mundo (RaritySystem)
NIGHT_LUCK = 0.05
WEATHER_LUCK = {"tempestade": 0.08, "neblina": 0.04, "chuva": 0.03, "noite_estrelada": 0.06}
LAYER_LUCK = 0.07   # sorte extra por camada do abismo (mais fundo = mais raro)
