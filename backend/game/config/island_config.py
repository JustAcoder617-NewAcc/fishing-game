"""
IslandConfig — posição, tamanho e regras de cada ilha.

Coordenadas no plano XZ do mundo 3D (nível do mar = y 0).
- radius: raio da terra firme.
- zone_radius: raio da "zona de pesca" (ecossistema). Fora de qualquer zona não há peixes.
- mutation: id da mutação exclusiva (mutation_config.py).
- mutation_chance: chance base de mutação (independente da raridade).
- discovery_xp: XP concedido UMA única vez ao descobrir a ilha.
- npcs: posições do Arquiteto, Vendedor e Loja (relativas ao centro da ilha).
- dock: ponto de embarque / ponto seguro de respawn.
- clue: pista do Leviatã escondida na ilha.
- habitats (opcional): sub-regiões circulares com espécies próprias (ex.: rios da floresta).
- weathers: climas possíveis da ilha (o WorldService sorteia periodicamente).

COMO ADICIONAR UMA ILHA: acrescente um item em ISLANDS, crie peixes com "island" = novo id
em fish_database.py e (opcionalmente) uma mutação. O cliente constrói o visual pelo campo "theme".
"""

ISLANDS = [
    {
        "id": "amizade", "name": "Ilha-da-Amizade", "theme": "amizade", "x": 0, "z": 0,
        "radius": 70, "zone_radius": 230, "height": 9, "mutation": "dourado", "mutation_chance": 0.04,
        "discovery_xp": 100, "accent": "#F59E0B", "water": "#1aa3d9", "music": "relaxante",
        "description": "Ilha inicial tranquila, com praias, coqueiros e um vilarejo de pescadores.",
        "npcs": {"architect": [22, 40], "vendor": [-8, 44], "shop": [8, 30]},
        "dock": [0, 74], "clue": {"pos": [-40, -20], "text": "Uma garrafa antiga: 'Algo dorme sob as sete camadas... a primeira marca está nas ilhas.'"},
        "weathers": ["ensolarado", "ensolarado", "nublado", "chuva"],
    },
    {
        "id": "ciencia", "name": "Ilha da Ciência", "theme": "ciencia", "x": 620, "z": -380,
        "radius": 80, "zone_radius": 240, "height": 6, "mutation": "tecnologico", "mutation_chance": 0.035,
        "discovery_xp": 500, "accent": "#06B6D4", "water": "#1590b8", "music": "futurista",
        "description": "Laboratórios, tanques de observação e robôs experimentais.",
        "npcs": {"architect": [30, 44], "vendor": [-14, 50], "shop": [6, 36]},
        "dock": [0, 84], "clue": {"pos": [44, -30], "text": "Relatório do laboratório: 'Sonar registrou um eco de 900 metros de comprimento.'"},
        "weathers": ["ensolarado", "nublado", "neblina", "chuva"],
    },
    {
        "id": "abismos", "name": "Ilha dos 7 Abismos", "theme": "abismos", "x": -700, "z": -620,
        "radius": 210, "inner_radius": 120, "zone_radius": 330, "height": 40, "mutation": "abissal", "mutation_chance": 0.03,
        "discovery_xp": 1500, "accent": "#6366F1", "water": "#0b2a4a", "music": "misterioso",
        "description": "Uma cratera oceânica colossal que desce por sete camadas de escuridão.",
        "npcs": {"architect": [0, 168], "vendor": [-26, 170], "shop": [26, 170], "descent": [0, 128]},
        "dock": [0, 224], "clue": {"pos": [150, 60], "text": "Inscrição na rocha: 'O que ruge no Abismo Final não come peixes. Come navios.'"},
        "weathers": ["nublado", "neblina", "neblina", "tempestade"],
    },
    {
        "id": "minas", "name": "Minas de Poder", "theme": "minas", "x": -640, "z": 520,
        "radius": 95, "zone_radius": 250, "height": 38, "mutation": "minerio_de_poder", "mutation_chance": 0.035,
        "discovery_xp": 800, "accent": "#D946EF", "water": "#1d6f8f", "music": "industrial",
        "description": "Montanhas, minas subterrâneas e cristais energéticos.",
        "npcs": {"architect": [28, 70], "vendor": [-16, 76], "shop": [6, 64], "radiation": [-20, 24]},
        "dock": [0, 100], "clue": {"pos": [-30, 30], "text": "Cristal gravado: 'Os mineiros ouviram batidas vindas de baixo do oceano.'"},
        # Lago de Urânio: sub-habitat exclusivo da espécie mítica "uranio".
        "habitats": [{"id": "uranio", "name": "Lago de Urânio", "x": -45, "z": 10, "r": 22}],
        "weathers": ["ensolarado", "nublado", "chuva"],
    },
    {
        "id": "torre", "name": "Torre da Visão", "theme": "torre", "x": 380, "z": 720,
        "radius": 60, "zone_radius": 220, "height": 8, "mutation": "celestial", "mutation_chance": 0.03,
        "discovery_xp": 1200, "accent": "#E11D48", "water": "#3aa8e0", "music": "celestial",
        "description": "Uma torre que ultrapassa as nuvens. Alguns peixes só aparecem com clima especial.",
        "npcs": {"architect": [24, 34], "vendor": [-14, 38], "shop": [4, 26]},
        "dock": [0, 64], "clue": {"pos": [0, -36], "text": "Telescópio: 'Na noite de tempestade, vi olhos maiores que a torre sob o mar.'"},
        "weathers": ["ensolarado", "neblina", "tempestade", "noite_estrelada"],
    },
    {
        "id": "florestas", "name": "Florestas-Equatoriais", "theme": "florestas", "x": 1050, "z": 260,
        "radius": 170, "zone_radius": 320, "height": 14, "mutation": "selvagem", "mutation_chance": 0.035,
        "discovery_xp": 700, "accent": "#10B981", "water": "#2b7a5c", "music": "tropical",
        "description": "Floresta densa com rios, lagos, manguezais e cachoeiras.",
        "npcs": {"architect": [-150, 70], "vendor": [-160, 40], "shop": [-150, 54]},
        "dock": [-176, 60], "clue": {"pos": [60, -95], "text": "Pintura tribal: uma serpente gigante enrolada no fundo de um buraco no mar."},
        # Sub-habitats: [x, z relativos, raio]. Pescar dentro deles muda o pool de espécies.
        "habitats": [
            {"id": "rio", "name": "Rio Sinuoso", "x": 0, "z": 0, "r": 26},
            {"id": "lago", "name": "Lago da Cachoeira", "x": 70, "z": 60, "r": 24},
            {"id": "mangue", "name": "Manguezal", "x": -120, "z": -90, "r": 40},
            {"id": "oculto", "name": "Lago Escondido", "x": 60, "z": -95, "r": 14},
        ],
        "weathers": ["ensolarado", "chuva", "chuva", "tempestade"],
    },
]

ISLAND_BY_ID = {i["id"]: i for i in ISLANDS}

# Fora de todas as zonas de ilha o mar é "sem vida" (não mistura bestiários).
WATER_LEVEL = 0.0
