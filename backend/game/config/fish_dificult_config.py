"""
FishingDifficultyConfig — módulo independente para ajustar o minigame.

O FishingDifficultySystem combina estes valores com o peixe (raridade, peso, comportamento)
e com a vara (Domínio) para gerar os parâmetros enviados ao cliente.

Unidades: a barra horizontal vai de 0 (esquerda) a 1 (direita).
"""

BASE = {
    "fish_speed": 0.30,          # velocidade base da haste do peixe (fração da barra por segundo)
    "intensity": 0.55,           # intensidade dos movimentos (amplitude dos saltos de alvo)
    "direction_changes": 1.4,    # mudanças de direção por segundo
    "catch_rate": 0.17,          # progresso ganho por segundo com a barra sobre a haste
    "loss_rate": 0.13,           # progresso perdido por segundo fora da haste
    "start_progress": 0.30,      # progresso inicial (30%)
    "player_gravity": 1.6,       # aceleração da barra branca para a esquerda (soltando)
    "player_force": 2.1,         # aceleração para a direita (segurando o botão)
}

# Dificuldade por raridade (multiplica velocidade/intensidade/mudanças).
RARITY_DIFFICULTY = {"comum": 1.0, "incomum": 1.12, "raro": 1.25, "epico": 1.42, "lendario": 1.62, "mitico": 1.85, "secreto": 2.1}

# Comportamentos de captura de cada espécie.
BEHAVIORS = {
    "calmo": {"speed": 0.80, "intensity": 0.75, "changes": 0.70},
    "agitado": {"speed": 1.15, "intensity": 1.00, "changes": 1.30},
    "teimoso": {"speed": 0.90, "intensity": 1.25, "changes": 0.80},   # puxa forte em uma direção
    "saltador": {"speed": 1.25, "intensity": 1.35, "changes": 1.00},  # saltos grandes
    "erratico": {"speed": 1.20, "intensity": 1.20, "changes": 1.60},  # imprevisível
}

# Penalidade de peso: até +35% de dificuldade conforme o peso se aproxima do máximo da espécie.
WEIGHT_PENALTY = 0.35
# Peixes pesados também reduzem levemente a velocidade de captura.
WEIGHT_CATCH_PENALTY = 0.20

# Domínio: redução máxima (com Domínio 100) de cada aspecto. Nunca chega a 100%,
# por isso uma vara Suprema NÃO torna a pesca automática.
DOMINIO_REDUCTION = {"speed": 0.35, "intensity": 0.45, "changes": 0.55}
# Pisos de segurança: mesmo com tudo a favor, a haste continua se movendo.
FLOORS = {"speed": 0.12, "intensity": 0.20, "changes": 0.45}

# Tempo máximo do minigame no servidor (segundos) e janela para fisgar após a mordida.
MAX_MINIGAME_SECONDS = 150
HOOK_WINDOW_SECONDS = 3.5
