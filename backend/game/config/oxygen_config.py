"""
Módulos de oxigênio:
- OxygenPriceConfig: multiplicador de preço e função CalculateOxygenPrice(level) via Fibonacci.
- OxygenEquipmentDatabase: os SETE equipamentos (preço é GERADO, nunca digitado à mão).
- OxygenDepthConfig: as sete camadas do abismo (faixa de profundidade, consumo, nível recomendado).
- CalculateOxygenConsumption(depth, equipment): consumo por segundo usado pelo OxygenService.
- Regras de afogamento (DrowningSystem): limiares de alerta e dano.

Nenhum equipamento fornece oxigênio infinito: a capacidade é sempre finita e o consumo > 0.
"""

# ---------------- OxygenPriceConfig ----------------
OXYGEN_PRICE_MULTIPLIER = 7000  # PR por "unidade" de Fibonacci (configurável)


def fibonacci_price_index(level: int) -> int:
    """Retorna o termo da sequência 1, 2, 3, 5, 8, 13, 21... para o nível (1-indexado)."""
    if level < 1:
        raise ValueError("Nível do equipamento deve ser >= 1")
    a, b = 1, 2
    for _ in range(level - 1):
        a, b = b, a + b
    return a


def CalculateOxygenPrice(level: int) -> int:  # noqa: N802 (nome exigido pela especificação)
    """Preço = Fibonacci(n) × OXYGEN_PRICE_MULTIPLIER. Ex.: nível 1 = 7.000 PR, nível 7 = 147.000 PR."""
    return fibonacci_price_index(level) * OXYGEN_PRICE_MULTIPLIER


# ---------------- OxygenEquipmentDatabase ----------------
# Capacidade (unidades internas), eficiência (multiplica o consumo: menor = melhor),
# profundidade recomendada (camada) e nível do jogador para desbloquear.
_OXYGEN_BASE = [
    ("respirador_basico", "Respirador Básico", 100, 1.00, 1, 1, "#94a3b8"),
    ("cilindro_reforcado", "Cilindro Reforçado", 150, 0.95, 2, 3, "#38bdf8"),
    ("cilindro_industrial", "Cilindro Industrial", 225, 0.90, 3, 5, "#f59e0b"),
    ("sistema_cientifico", "Sistema de Oxigênio Científico", 325, 0.85, 4, 8, "#06b6d4"),
    ("respirador_abissal", "Respirador Abissal", 450, 0.80, 5, 11, "#6366f1"),
    ("alta_pressao", "Sistema de Oxigênio de Alta Pressão", 625, 0.75, 6, 14, "#ef4444"),
    ("sistema_supremo", "Sistema de Oxigênio Supremo", 850, 0.70, 7, 18, "#facc15"),
]

OXYGEN_EQUIPMENT = [
    {
        "level": i + 1, "id": eid, "name": name, "capacity": cap, "efficiency": eff,
        "recommended_layer": layer, "unlock_level": unlock, "color": color,
        "price": CalculateOxygenPrice(i + 1),  # gerado automaticamente por Fibonacci
        "fibonacci": fibonacci_price_index(i + 1),
    }
    for i, (eid, name, cap, eff, layer, unlock, color) in enumerate(_OXYGEN_BASE)
]
OXYGEN_BY_LEVEL = {e["level"]: e for e in OXYGEN_EQUIPMENT}

# Sem equipamento: só os pulmões (permite arriscar a Penumbra, mas é muito limitado).
NO_EQUIPMENT = {"level": 0, "id": "pulmoes", "name": "Sem equipamento (pulmões)", "capacity": 40, "efficiency": 1.25,
                "recommended_layer": 0, "unlock_level": 1, "price": 0, "color": "#64748b", "fibonacci": 0}

# ---------------- OxygenDepthConfig ----------------
# Faixas em metros. "rate" = consumo base (unidades/s). Quanto mais fundo, maior o consumo.
DEPTH_LAYERS = [
    {"layer": 1, "id": "penumbra", "name": "Abismo da Penumbra", "min": 0, "max": 150, "rate": 0.6, "label": "Muito baixo", "fog": "#0e3a5c"},
    {"layer": 2, "id": "silencio", "name": "Abismo do Silêncio", "min": 150, "max": 350, "rate": 1.0, "label": "Baixo", "fog": "#0a2440"},
    {"layer": 3, "id": "ossos", "name": "Abismo dos Ossos", "min": 350, "max": 600, "rate": 1.6, "label": "Moderado", "fog": "#13182a"},
    {"layer": 4, "id": "pressao", "name": "Abismo da Pressão", "min": 600, "max": 900, "rate": 2.4, "label": "Alto", "fog": "#0b1020"},
    {"layer": 5, "id": "esquecido", "name": "Abismo Esquecido", "min": 900, "max": 1250, "rate": 3.4, "label": "Muito alto", "fog": "#0a0f14"},
    {"layer": 6, "id": "vazio", "name": "Abismo do Vazio", "min": 1250, "max": 1650, "rate": 4.6, "label": "Extremo", "fog": "#05060a"},
    {"layer": 7, "id": "final", "name": "Abismo Final", "min": 1650, "max": 2100, "rate": 6.5, "label": "Crítico", "fog": "#020203"},
]
MAX_DEPTH = DEPTH_LAYERS[-1]["max"]

# Penalidade por estar abaixo do equipamento recomendado (+35% de consumo por nível faltante).
UNDER_EQUIPPED_PENALTY = 0.35
# Recuperação fora d'água (unidades/s) — gradual, nunca instantânea.
RECOVERY_RATE = 6.0
# Velocidade máxima de descida aceita pelo servidor sem barco especial (m/s) — anti-trapaça.
BASE_DESCENT_SPEED = 18
DESCENT_TOLERANCE = 1.35

# ---------------- DrowningSystem ----------------
DROWNING = {
    "visual_alert_pct": 25,    # alerta visual
    "sound_alert_pct": 10,     # alerta sonoro + efeitos de perigo
    "max_health": 100,
    "damage_per_second": 12,   # dano progressivo quando o oxigênio chega a 0
    "health_regen": 10,        # regeneração de vida quando há oxigênio
}


def layer_for_depth(depth: float) -> dict:
    """Retorna a camada (dicionário) correspondente a uma profundidade em metros."""
    for layer in DEPTH_LAYERS:
        if depth < layer["max"]:
            return layer
    return DEPTH_LAYERS[-1]


def CalculateOxygenConsumption(depth: float, equipment: dict) -> float:  # noqa: N802
    """
    Consumo de oxigênio por segundo na profundidade informada.
    consumo = taxa_da_camada × (1 + fração_dentro_da_camada × 0.3) × eficiência × penalidade
    - A fração faz o consumo crescer suavemente dentro da camada.
    - A penalidade cresce se o equipamento for inferior ao recomendado (risco maior, mas permitido).
    """
    if depth <= 0:
        return 0.0
    layer = layer_for_depth(depth)
    span = layer["max"] - layer["min"]
    frac = min(1.0, max(0.0, (depth - layer["min"]) / span))
    missing = max(0, layer["layer"] - equipment["level"])
    penalty = 1 + UNDER_EQUIPPED_PENALTY * missing
    return round(layer["rate"] * (1 + frac * 0.3) * equipment["efficiency"] * penalty, 4)
