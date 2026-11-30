"""
XPConfig — progressão de níveis e recompensas de XP (independente do dinheiro).

xp_required_for(level): XP TOTAL acumulado necessário para alcançar o nível.
Desbloqueios: cada vara/barco/equipamento tem "level" mínimo em sua própria tabela;
UNLOCK_MESSAGES gera notificações bonitas ao subir de nível.
"""

MAX_LEVEL = 50
SPECIES_DISCOVERY_XP_PER_TIER = 60    # XP extra ao descobrir espécie: 60 × (tier + 1)
LEGENDARY_BONUS_XP = 250              # bônus por capturar Lendário ou superior
BESTIARY_COMPLETE_XP = 3000           # bônus ao completar o bestiário de uma ilha
LAYER_EXPLORE_XP = 150                # XP por camada do abismo alcançada pela primeira vez (× camada)
EVENT_CATCH_BONUS_XP = 30             # bônus por capturar durante um evento mundial


def xp_required_for(level: int) -> int:
    """XP total para chegar ao nível (nível 1 = 0 XP). Curva suave: 120 × (n-1)^1.65."""
    if level <= 1:
        return 0
    return int(120 * (level - 1) ** 1.65)


def level_for_xp(xp: int) -> int:
    """Converte XP total em nível (limitado a MAX_LEVEL)."""
    level = 1
    while level < MAX_LEVEL and xp >= xp_required_for(level + 1):
        level += 1
    return level


XP_TABLE = [{"level": n, "xp": xp_required_for(n)} for n in range(1, MAX_LEVEL + 1)]
