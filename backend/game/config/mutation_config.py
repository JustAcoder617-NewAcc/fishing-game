"""
MutationConfig — uma mutação exclusiva por ilha.

COMO ADICIONAR UMA MUTAÇÃO: acrescente um item neste dicionário e aponte o campo
"mutation" da ilha (island_config.py) para o novo id. O MutationSystem e o cliente
(cores/partículas) leem daqui automaticamente — nenhuma lógica precisa ser reescrita.
"""

MUTATIONS = {
    "dourado": {"id": "dourado", "name": "Dourado", "multiplier": 2.0, "color": "#FBBF24", "particle": "#FDE047",
                "description": "Escamas douradas com brilho suave e aparência valiosa."},
    "tecnologico": {"id": "tecnologico", "name": "Tecnológico", "multiplier": 3.0, "color": "#06B6D4", "particle": "#67E8F9",
                    "description": "Circuitos luminosos, placas metálicas e peças mecânicas."},
    "abissal": {"id": "abissal", "name": "Abissal", "multiplier": 5.0, "color": "#6366F1", "particle": "#818CF8",
                "description": "Aparência monstruosa, olhos brilhantes, espinhos e tentáculos."},
    "minerio_de_poder": {"id": "minerio_de_poder", "name": "Minério de Poder", "multiplier": 4.0, "color": "#EC4899", "particle": "#F472B6",
                         "description": "Cristais, pedras preciosas e minérios energéticos incorporados ao corpo."},
    "celestial": {"id": "celestial", "name": "Celestial", "multiplier": 5.0, "color": "#F43F5E", "particle": "#FDA4AF",
                  "description": "Estrelas, partículas cósmicas e constelações nas escamas."},
    "selvagem": {"id": "selvagem", "name": "Selvagem", "multiplier": 3.0, "color": "#10B981", "particle": "#34D399",
                 "description": "Folhas, raízes, musgo e camuflagem vegetal."},
}
