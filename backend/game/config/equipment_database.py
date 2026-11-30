"""
RodDatabase, BaitDatabase, BoatDatabase e decorações do aquário.

Varas:
- dominio: controle da haste do peixe (10..100). NÃO aumenta preço do peixe.
- luck: bônus de sorte para raridades (RaritySystem).
- bar_width: largura da barra branca no minigame (fração 0..1 da barra).
- lure: multiplicador do tempo de mordida (menor = morde mais rápido).
- shop: ilha cuja loja vende a vara. level: nível mínimo do jogador.

Iscas: luck, bite (multiplicador de tempo), mutation_bonus (soma na chance de mutação).
Barcos: speed (unid/s), resistance, capacity (espaços extras no inventário), descent (m/s nos abismos).
"""

RODS = [
    {"id": "inicial", "name": "Vara Inicial", "dominio": 10, "luck": 0.00, "bar_width": 0.20, "lure": 1.00, "price": 0, "level": 1, "shop": "amizade", "color": "#a16207"},
    {"id": "madeira", "name": "Vara de Madeira", "dominio": 20, "luck": 0.05, "bar_width": 0.21, "lure": 0.95, "price": 600, "level": 2, "shop": "amizade", "color": "#854d0e"},
    {"id": "reforcada", "name": "Vara Reforçada", "dominio": 35, "luck": 0.10, "bar_width": 0.22, "lure": 0.90, "price": 3000, "level": 4, "shop": "amizade", "color": "#57534e"},
    {"id": "cientifica", "name": "Vara Científica", "dominio": 50, "luck": 0.18, "bar_width": 0.23, "lure": 0.85, "price": 12000, "level": 7, "shop": "ciencia", "color": "#06b6d4"},
    {"id": "abissal", "name": "Vara Abissal", "dominio": 65, "luck": 0.28, "bar_width": 0.24, "lure": 0.80, "price": 40000, "level": 11, "shop": "abismos", "color": "#6366f1"},
    {"id": "cristal", "name": "Vara de Cristal", "dominio": 75, "luck": 0.36, "bar_width": 0.25, "lure": 0.75, "price": 90000, "level": 15, "shop": "minas", "color": "#e879f9"},
    {"id": "celestial", "name": "Vara Celestial", "dominio": 90, "luck": 0.48, "bar_width": 0.26, "lure": 0.70, "price": 200000, "level": 20, "shop": "torre", "color": "#fda4af"},
    {"id": "suprema", "name": "Vara Suprema", "dominio": 100, "luck": 0.60, "bar_width": 0.27, "lure": 0.65, "price": 500000, "level": 26, "shop": "florestas", "color": "#facc15"},
]

BAITS = [
    {"id": "inicial", "name": "Isca Inicial", "luck": 0.00, "bite": 1.00, "mutation_bonus": 0.000, "price": 2, "level": 1, "description": "Caixa simples de iscas."},
    {"id": "minhoca", "name": "Minhoca Gorda", "luck": 0.05, "bite": 0.85, "mutation_bonus": 0.000, "price": 8, "level": 1, "description": "Peixes não resistem."},
    {"id": "camarao", "name": "Camarão Fresco", "luck": 0.10, "bite": 0.90, "mutation_bonus": 0.005, "price": 25, "level": 3, "description": "Atrai espécies maiores."},
    {"id": "lula", "name": "Pedaço de Lula", "luck": 0.18, "bite": 0.95, "mutation_bonus": 0.010, "price": 70, "level": 6, "description": "Ótima para predadores."},
    {"id": "luminosa", "name": "Isca Luminosa", "luck": 0.25, "bite": 0.90, "mutation_bonus": 0.015, "price": 180, "level": 9, "description": "Brilha na escuridão dos abismos."},
    {"id": "mutagena", "name": "Isca Mutagênica", "luck": 0.10, "bite": 1.00, "mutation_bonus": 0.060, "price": 400, "level": 12, "description": "Aumenta muito a chance de mutação."},
    {"id": "estelar", "name": "Isca Estelar", "luck": 0.40, "bite": 0.80, "mutation_bonus": 0.020, "price": 900, "level": 16, "description": "Poeira de cometa comprimida."},
]

BOATS = [
    {"id": "basico", "name": "Barco Básico", "speed": 22, "resistance": 100, "capacity": 0, "descent": 18, "price": 0, "level": 1, "color": "#b45309", "kind": "barco"},
    {"id": "lancha", "name": "Lancha", "speed": 48, "resistance": 140, "capacity": 5, "descent": 18, "price": 3500, "level": 3, "color": "#f8fafc", "kind": "lancha"},
    {"id": "pesqueiro", "name": "Barco de Pesca", "speed": 34, "resistance": 220, "capacity": 25, "descent": 20, "price": 9000, "level": 5, "color": "#1d4ed8", "kind": "pesqueiro"},
    {"id": "exploracao", "name": "Embarcação de Exploração", "speed": 60, "resistance": 300, "capacity": 15, "descent": 24, "price": 30000, "level": 9, "color": "#065f46", "kind": "exploracao"},
    {"id": "submarino", "name": "Submarino Abissal", "speed": 40, "resistance": 600, "capacity": 20, "descent": 40, "price": 75000, "level": 13, "color": "#facc15", "kind": "submarino"},
]

DECOR = [
    {"id": "coral", "name": "Coral Rosa", "price": 1500, "color": "#fb7185"},
    {"id": "algas", "name": "Algas Dançantes", "price": 1200, "color": "#22c55e"},
    {"id": "castelo", "name": "Castelo Afundado", "price": 6000, "color": "#a8a29e"},
    {"id": "bau", "name": "Baú do Tesouro", "price": 9000, "color": "#f59e0b"},
    {"id": "cristais", "name": "Cristais de Poder", "price": 15000, "color": "#e879f9"},
]

ROD_BY_ID = {r["id"]: r for r in RODS}
BAIT_BY_ID = {b["id"]: b for b in BAITS}
BOAT_BY_ID = {b["id"]: b for b in BOATS}
DECOR_BY_ID = {d["id"]: d for d in DECOR}

# Inventário base (espaços). O barco de maior capacidade possuído soma espaços extras.
BASE_INVENTORY_CAPACITY = 40
AQUARIUM_CAPACITY = 12
STARTING_MONEY = 250
STARTING_BAITS = {"inicial": 40}
