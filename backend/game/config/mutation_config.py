"""
MutationConfig — mutações do jogo em dois grupos.

- ISLAND_MUTATIONS: uma mutação exclusiva por ilha. O campo "mutation" de island_config.py
  aponta para o id daqui (dourado, tecnologico, abissal, minerio_de_poder, celestial, selvagem).
- GLOBAL_MUTATIONS: mutações gerais que podem surgir em QUALQUER ilha, independentemente do
  bioma (radiativo, fantasma, brilhante, sombrio, eletrico). A "brilhante" usa random_color=True:
  o MutationSystem escolhe uma cor brilhante aleatória por peixe e guarda em mutation_color.

MUTATIONS reúne os dois grupos para o MutationSystem/EconomySystem e para GET /api/config.
COMO ADICIONAR UMA MUTAÇÃO EXCLUSIVA: acrescente em ISLAND_MUTATIONS e aponte a ilha.
COMO ADICIONAR UMA MUTAÇÃO GLOBAL: acrescente em GLOBAL_MUTATIONS; ela passa a ser sorteada
em todas as ilhas automaticamente, sem alterar nenhuma ilha.
"""

ISLAND_MUTATIONS = {
    "dourado": {"id": "dourado", "name": "Dourado", "multiplier": 2.0, "color": "#FBBF24", "particle": "#FDE047", "global": False,
                "description": "Escamas douradas com brilho suave e aparência valiosa."},
    "tecnologico": {"id": "tecnologico", "name": "Tecnológico", "multiplier": 3.0, "color": "#06B6D4", "particle": "#67E8F9", "global": False,
                    "description": "Circuitos luminosos, placas metálicas e peças mecânicas."},
    "abissal": {"id": "abissal", "name": "Abissal", "multiplier": 5.0, "color": "#6366F1", "particle": "#818CF8", "global": False,
                "description": "Aparência monstruosa, olhos brilhantes, espinhos e tentáculos."},
    "minerio_de_poder": {"id": "minerio_de_poder", "name": "Minério de Poder", "multiplier": 4.0, "color": "#EC4899", "particle": "#F472B6", "global": False,
                         "description": "Cristais, pedras preciosas e minérios energéticos incorporados ao corpo."},
    "celestial": {"id": "celestial", "name": "Celestial", "multiplier": 5.0, "color": "#F43F5E", "particle": "#FDA4AF", "global": False,
                  "description": "Estrelas, partículas cósmicas e constelações nas escamas."},
    "selvagem": {"id": "selvagem", "name": "Selvagem", "multiplier": 3.0, "color": "#10B981", "particle": "#34D399", "global": False,
                 "description": "Folhas, raízes, musgo e camuflagem vegetal."},
}

# Mutações gerais: valem para qualquer ilha e não dependem do bioma.
GLOBAL_MUTATIONS = {
    "radiativo": {"id": "radiativo", "name": "Radiativo", "multiplier": 2.5, "color": "#84CC16", "particle": "#BEF264", "global": True,
                  "description": "Escamas verde-neon que emitem uma radiação fraca e constante."},
    "fantasma": {"id": "fantasma", "name": "Fantasma", "multiplier": 3.5, "color": "#A5B4FC", "particle": "#E0E7FF", "global": True,
                 "description": "Corpo translúcido e etéreo, como se estivesse entre dois mundos."},
    "brilhante": {"id": "brilhante", "name": "Brilhante", "multiplier": 2.5, "color": "#FFFFFF", "particle": "#FFFFFF", "global": True, "random_color": True,
                  "description": "Brilho intenso com uma cor aleatória que muda a cada peixe."},
    "sombrio": {"id": "sombrio", "name": "Sombrio", "multiplier": 3.0, "color": "#7C3AED", "particle": "#A78BFA", "global": True,
                "description": "Uma aura escura e violeta que absorve a luz ao redor."},
    "eletrico": {"id": "eletrico", "name": "Elétrico", "multiplier": 2.8, "color": "#22D3EE", "particle": "#67E8F9", "global": True,
                 "description": "Faíscas ciano percorrem o corpo em pequenos arcos de energia."},
}

# Chance base de uma mutação global por captura (2%). Vale em todas as ilhas.
GLOBAL_MUTATION_CHANCE = 0.02
GLOBAL_MUTATION_IDS = list(GLOBAL_MUTATIONS)

# Cores candidatas para a mutação Brilhante (visual forte e legível na água escura).
BRIGHT_COLORS = ["#FF3BFF", "#3BFFEA", "#FFE93B", "#7CFF3B", "#FF6B3B",
                 "#3B7CFF", "#FF3B7C", "#B93BFF", "#FFFFFF", "#FFD400"]

# Visão unificada usada pelo MutationSystem, pela economia e por GET /api/config.
MUTATIONS = {**ISLAND_MUTATIONS, **GLOBAL_MUTATIONS}
