"""
RarityConfig — tabela central de raridades (RNG e economia).

Cada raridade possui:
- id:        identificador usado nos peixes ("comum".."secreto").
- name:      nome exibido na interface.
- weight:    peso no sorteio (%). As probabilidades iniciais somam 100%.
- tier:      nível de raridade (0..6) usado para dificuldade do minigame e filtros de missão.
- value_mult: multiplicador do preço de venda (EconomySystem).
- xp:        XP base recebido ao capturar uma espécie desta raridade.
- color:     cor de destaque na HUD/bestiário (design_guidelines.json).

Probabilidades iniciais (prompt): 50 / 25 / 13 / 7 / 3 / 1,5 / 0,5.
COMO AJUSTAR O RNG: altere apenas "weight" — o RaritySystem normaliza a soma e o
sorteio continua válido. A raridade "secreto" NÃO participa do sorteio convencional
(espécies secretas têm condições próprias), por isso é excluída da distribuição.
"""

RARITIES = [
    {"id": "comum",    "name": "Comum",    "weight": 50.0, "tier": 0, "value_mult": 1.0,  "xp": 10,   "color": "#94A3B8"},
    {"id": "incomum",  "name": "Incomum",  "weight": 25.0, "tier": 1, "value_mult": 1.6,  "xp": 22,   "color": "#22C55E"},
    {"id": "raro",     "name": "Raro",     "weight": 13.0, "tier": 2, "value_mult": 2.8,  "xp": 50,   "color": "#0EA5E9"},
    {"id": "epico",    "name": "Épico",    "weight": 7.0,  "tier": 3, "value_mult": 5.0,  "xp": 110,  "color": "#A855F7"},
    {"id": "lendario", "name": "Lendário", "weight": 3.0,  "tier": 4, "value_mult": 9.0,  "xp": 260,  "color": "#F59E0B"},
    {"id": "mitico",   "name": "Mítico",   "weight": 1.5,  "tier": 5, "value_mult": 16.0, "xp": 600,  "color": "#EC4899"},
    {"id": "secreto",  "name": "Secreto",  "weight": 0.5,  "tier": 6, "value_mult": 30.0, "xp": 1400, "color": "#F43F5E"},
]

RARITY_BY_ID = {r["id"]: r for r in RARITIES}
