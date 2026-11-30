"""
EventConfig — eventos mundiais e relógio do mundo.

O WorldService usa o relógio do SERVIDOR para que todos os jogadores vejam o mesmo
horário, clima e evento ao mesmo tempo (anúncio global).

- rarity_boost: soma na sorte do RaritySystem enquanto o evento estiver ativo.
- mutation_boost: soma na chance de mutação da ilha do evento.
- weather: clima forçado na ilha durante o evento.
- secret: espécies secretas cuja condição "event" é este id passam a poder aparecer.
"""

DAY_LENGTH_SECONDS = 24 * 60          # um dia do jogo = 24 minutos reais
WEATHER_SLOT_SECONDS = 4 * 60         # o clima de cada ilha muda a cada 4 minutos
EVENT_SLOT_SECONDS = 9 * 60           # a cada 9 minutos um evento pode começar...
EVENT_DURATION_SECONDS = 4 * 60       # ...e dura 4 minutos
EVENT_CHANCE = 0.7                    # chance de um slot ter evento

EVENTS = [
    {"id": "chuva_dourada", "name": "Chuva Dourada", "island": "amizade", "rarity_boost": 0.15, "mutation_boost": 0.12, "weather": "chuva_dourada",
     "message": "Uma chuva dourada cai sobre a Ilha-da-Amizade! Mutações Douradas estão mais comuns."},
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
]
EVENT_BY_ID = {e["id"]: e for e in EVENTS}

# Bônus de sorte por condição do mundo (RaritySystem)
NIGHT_LUCK = 0.05
WEATHER_LUCK = {"tempestade": 0.08, "neblina": 0.04, "chuva": 0.03, "noite_estrelada": 0.06, "chuva_dourada": 0.05}
LAYER_LUCK = 0.07   # sorte extra por camada do abismo (mais fundo = mais raro)
