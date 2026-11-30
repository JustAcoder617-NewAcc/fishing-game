"""
FishDatabase — tabela de TODAS as espécies, separadas por ilha.

Cada peixe possui: id, nome, ilha de origem, raridade, peso mínimo/máximo (kg), valor base,
comportamento de captura (afeta o minigame), formato do modelo 3D, cores e descrição.
Campos opcionais:
- habitat: sub-região exigida (Florestas: rio/lago/mangue/oculto). "qualquer" = toda a ilha.
- layer: camada mínima do abismo (1..7) para a espécie aparecer (Ilha dos 7 Abismos).
- secret: True => NÃO participa do RNG convencional; aparece só se "conditions" forem atendidas.
- special_chance: chance fixa (0..1) de a espécie ser sorteada ANTES do RNG de raridade,
  quando o habitat/condições permitirem (ex.: urânio, 5% no Lago de Urânio).
- conditions: {"weather": [...], "night": True, "bait": "id", "min_layer": n, "event": "id"}

REGRA FUNDAMENTAL: o FishingService só sorteia peixes cuja "island" é a ilha onde a linha caiu.
REGRA ABSOLUTA: o Leviatã NÃO está aqui. Ele vive apenas no FinalEncounterSystem.

COMO ADICIONAR UM PEIXE: acrescente uma chamada F(...) na lista da ilha. Nada mais precisa mudar.
Comportamentos válidos: ver BEHAVIORS em fishing_difficulty_config.py.
Formatos válidos (cliente): slim, round, long, flat, shark, eel, squid, ray, angler, dragon.
"""


def F(fid, name, island, rarity, wmin, wmax, base, behavior, shape, body, accent, desc, **extra):
    """Cria o dicionário de uma espécie (atalho para manter a tabela legível)."""
    fish = {
        "id": fid, "name": name, "island": island, "rarity": rarity,
        "min_weight": wmin, "max_weight": wmax, "base_value": base,
        "behavior": behavior, "shape": shape, "colors": [body, accent],
        "description": desc, "habitat": extra.get("habitat", "qualquer"),
        "layer": extra.get("layer", 0), "secret": extra.get("secret", False),
        "special_chance": extra.get("special_chance", 0.0),
        "conditions": extra.get("conditions", {}),
    }
    return fish


FISH = [
    # ---------------- ILHA-DA-AMIZADE (tutorial) ----------------
    F("sardinha", "Sardinha Praiana", "amizade", "comum", 0.1, 0.4, 8, "calmo", "slim", "#9fb7c9", "#5d7c93", "Pequena e abundante, nada em cardumes perto da praia."),
    F("tilapia_sol", "Tilápia do Sol", "amizade", "comum", 0.5, 2.0, 10, "calmo", "round", "#e2b86b", "#b5793a", "Adora as águas mornas e rasas."),
    F("peixe_palhaco", "Peixe-Palhaço Amigo", "amizade", "incomum", 0.1, 0.3, 14, "agitado", "round", "#ff8c2b", "#ffffff", "Sempre curioso, se aproxima dos pescadores."),
    F("robalo_coqueiro", "Robalo do Coqueiral", "amizade", "incomum", 1.0, 6.0, 12, "teimoso", "slim", "#7f9aa3", "#3f5961", "Esconde-se perto das raízes dos coqueiros."),
    F("baiacu_feliz", "Baiacu Feliz", "amizade", "raro", 0.5, 2.5, 16, "saltador", "round", "#f2d16b", "#8a6d1d", "Infla de alegria quando é fisgado."),
    F("tubarao_lixa", "Tubarão-Lixa da Baía", "amizade", "epico", 20, 90, 14, "teimoso", "shark", "#8d8a7d", "#4c4a42", "Tubarão manso que patrulha a baía."),
    F("marlin_coral", "Marlin de Coral", "amizade", "lendario", 40, 180, 16, "saltador", "long", "#2d6fd1", "#ff6b9a", "Salta sobre as ondas ao entardecer."),
    F("arraia_aurora", "Arraia Aurora", "amizade", "mitico", 30, 120, 18, "erratico", "ray", "#f6c1ff", "#7ad7ff", "Brilha em tons de aurora nas noites calmas."),
    F("guardiao_amizade", "Guardião da Amizade", "amizade", "secreto", 60, 200, 20, "erratico", "dragon", "#ffd36b", "#ff8a3d", "Lenda local: só aparece nas noites calmas da ilha.",
      secret=True, conditions={"night": True}),

    # ---------------- ILHA DA CIÊNCIA ----------------
    F("lanterna_exp", "Peixe-Lanterna Experimental", "ciencia", "comum", 0.2, 1.0, 22, "calmo", "angler", "#2a3b55", "#4cf2ff", "Sua lanterna foi melhorada em laboratório."),
    F("peixe_circuitos", "Peixe de Circuitos", "ciencia", "comum", 0.5, 2.0, 24, "agitado", "slim", "#3a4a5c", "#39ff9c", "Padrões de circuito correm por suas escamas."),
    F("enguia_eletrica", "Enguia Elétrica", "ciencia", "incomum", 2, 12, 26, "erratico", "eel", "#33415c", "#ffe14d", "Descarrega 600 volts quando assustada."),
    F("peixe_holograma", "Peixe-Holograma", "ciencia", "raro", 0.5, 3, 30, "erratico", "round", "#9ae6ff", "#ff7ad9", "Às vezes parece estar em dois lugares ao mesmo tempo."),
    F("tubarao_cromatico", "Tubarão Cromático", "ciencia", "epico", 60, 220, 28, "teimoso", "shark", "#5b6b8c", "#c0f0ff", "Muda de cor conforme o humor."),
    F("peixe_plasma", "Peixe de Plasma", "ciencia", "lendario", 5, 25, 34, "saltador", "slim", "#7b3cff", "#ff4df0", "Feito de energia contida em membrana orgânica."),
    F("prototipo_omega", "Protótipo Ômega", "ciencia", "mitico", 80, 300, 36, "erratico", "eel", "#1d2433", "#00e5ff", "Fugiu do laboratório há anos."),
    F("ia_marinha", "Consciência Marinha", "ciencia", "secreto", 10, 40, 40, "erratico", "squid", "#0a0f1a", "#7cf7ff", "Surge apenas durante o Experimento Científico.",
      secret=True, conditions={"event": "experimento"}),

    # ---------------- ILHA DOS 7 ABISMOS (camadas 1..7) ----------------
    F("peixe_sem_olhos", "Peixe Sem Olhos", "abismos", "comum", 0.5, 3, 30, "calmo", "slim", "#c9c1b8", "#6b625a", "Nunca precisou enxergar.", layer=1),
    F("peixe_diabo", "Peixe-Diabo", "abismos", "incomum", 1, 6, 34, "agitado", "angler", "#2b1d2e", "#ff5470", "Atrai presas com uma isca luminosa.", layer=1),
    F("medusa_eco", "Medusa do Eco", "abismos", "comum", 0.3, 2, 36, "calmo", "squid", "#5f6fb3", "#b9c6ff", "Localiza-se por vibrações.", layer=2),
    F("peixe_sonar", "Peixe-Sonar", "abismos", "raro", 3, 15, 40, "erratico", "round", "#2a3550", "#8fa6ff", "Emite estalos que ecoam pela cratera.", layer=2),
    F("peixe_caixao", "Peixe-Caixão", "abismos", "incomum", 2, 10, 42, "teimoso", "flat", "#3d3a3a", "#d0c8b0", "Tem a forma de um pequeno caixão.", layer=3),
    F("serpente_ossos", "Serpente dos Ossos", "abismos", "epico", 20, 90, 46, "teimoso", "eel", "#e6dfcf", "#7a6f58", "Vive entre esqueletos colossais.", layer=3),
    F("isopode_pressao", "Isópode da Pressão", "abismos", "raro", 5, 25, 50, "teimoso", "flat", "#8a8fa0", "#4b5060", "Uma armadura viva contra a pressão.", layer=4),
    F("tubarao_fantasma", "Tubarão Fantasma", "abismos", "lendario", 100, 400, 52, "erratico", "shark", "#c7d3e8", "#7e8fb3", "Translúcido, quase invisível.", layer=4),
    F("lula_colossal", "Lula Colossal", "abismos", "epico", 150, 500, 58, "teimoso", "squid", "#7a1f2b", "#ff9aa8", "Tentáculos com ganchos rotativos.", layer=5),
    F("celacanto_antigo", "Celacanto Esquecido", "abismos", "lendario", 40, 120, 62, "calmo", "long", "#3b4b66", "#a0b8d8", "Existe há milhões de anos, intocado.", layer=5),
    F("enguia_vazio", "Enguia do Vazio", "abismos", "mitico", 30, 140, 70, "erratico", "eel", "#05040a", "#8a5bff", "Feita de pura escuridão.", layer=6),
    F("serpente_prof", "Serpente das Profundezas", "abismos", "lendario", 200, 700, 66, "teimoso", "eel", "#14222e", "#3cf0c8", "Enrola-se nas ruínas do Vazio.", layer=6),
    F("dragao_abissal", "Dragão Abissal", "abismos", "mitico", 300, 900, 80, "saltador", "dragon", "#0d0a1f", "#ff3d6e", "Bioluminescência em espiral pelo corpo.", layer=7),
    F("olho_final", "O Olho do Final", "abismos", "secreto", 50, 200, 90, "erratico", "angler", "#000000", "#ff2a2a", "Só morde iscas luminosas na camada final.",
      layer=7, secret=True, conditions={"min_layer": 7, "bait": "luminosa"}),

    # ---------------- MINAS DE PODER ----------------
    F("peixe_quartzo", "Peixe de Quartzo", "minas", "comum", 0.5, 3, 34, "calmo", "slim", "#e8e2f0", "#b39ddb", "Transparente como quartzo lapidado."),
    F("carpa_cristal", "Carpa de Cristal", "minas", "comum", 1, 6, 36, "teimoso", "round", "#a7f3ff", "#5ac8fa", "Seu corpo refrata a luz das minas."),
    F("enguia_energia", "Enguia de Energia", "minas", "incomum", 3, 14, 40, "erratico", "eel", "#3b0a57", "#f0abfc", "Carrega energia dos lagos energéticos."),
    F("peixe_obsidiana", "Peixe de Obsidiana", "minas", "raro", 4, 20, 44, "teimoso", "flat", "#1a1a1f", "#7c3aed", "Duro e afiado como vidro vulcânico."),
    F("tubarao_rubi", "Tubarão de Rubi", "minas", "epico", 70, 260, 46, "teimoso", "shark", "#9f1239", "#fb7185", "Rubis crescem em suas barbatanas."),
    F("peixe_diamante", "Peixe de Diamante", "minas", "lendario", 2, 10, 60, "saltador", "round", "#e0f7ff", "#ffffff", "O peixe mais duro do arquipélago."),
    F("golem_mar", "Golem Marinho", "minas", "mitico", 300, 800, 58, "teimoso", "flat", "#57534e", "#f59e0b", "Uma rocha viva com núcleo de energia."),
    F("nucleo_vivo", "Núcleo Vivo", "minas", "secreto", 20, 60, 70, "erratico", "round", "#ff00aa", "#ffe600", "Desperta durante a Erupção Energética.",
      secret=True, conditions={"event": "erupcao"}),
    F("uranio", "Urânio Mítico", "minas", "mitico", 2, 8, 90, "erratico", "round", "#a3e635", "#facc15",
      "Só aparece no Lago de Urânio. Cinco deles podem ser trocados pelo Totem da Radiação.",
      habitat="uranio", special_chance=0.05),

    # ---------------- TORRE DA VISÃO ----------------
    F("peixe_nuvem", "Peixe das Nuvens", "torre", "comum", 0.2, 1.5, 50, "calmo", "round", "#f1f5f9", "#bae6fd", "Leve como uma nuvem."),
    F("peixe_estelar", "Peixe-Estelar", "torre", "incomum", 0.5, 3, 56, "agitado", "slim", "#1e1b4b", "#fde68a", "Pontos dourados formam constelações.", conditions={"night": True}),
    F("arraia_celeste", "Arraia Celeste", "torre", "raro", 20, 90, 60, "calmo", "ray", "#38bdf8", "#e0f2fe", "Plana sobre as águas como se voasse."),
    F("peixe_cometa", "Peixe Cometa", "torre", "epico", 5, 25, 66, "saltador", "long", "#f97316", "#fef08a", "Deixa um rastro brilhante ao nadar."),
    F("dragao_tempestades", "Dragão das Tempestades", "torre", "lendario", 150, 500, 70, "erratico", "dragon", "#1e3a8a", "#facc15", "Só surge durante tempestades.", conditions={"weather": ["tempestade"]}),
    F("guardiao_visao", "Guardião da Visão", "torre", "mitico", 200, 600, 80, "erratico", "ray", "#fff1f2", "#e11d48", "Aparece na neblina, protegendo a torre.", conditions={"weather": ["neblina"]}),
    F("constelacao_viva", "Constelação Viva", "torre", "secreto", 10, 50, 90, "erratico", "squid", "#0b1026", "#ffffff", "Cai do céu na Chuva de Meteoros.",
      secret=True, conditions={"event": "meteoros"}),

    # ---------------- FLORESTAS-EQUATORIAIS ----------------
    F("lambari", "Lambari da Selva", "florestas", "comum", 0.05, 0.3, 26, "agitado", "slim", "#c0c8a0", "#8a9a50", "Rápido e brilhante, vive no mar costeiro."),
    F("peixe_folha", "Peixe-Folha", "florestas", "comum", 0.2, 1.0, 28, "calmo", "flat", "#4d7c0f", "#a3e635", "Camufla-se entre folhas caídas.", habitat="rio"),
    F("piranha_gigante", "Piranha Gigante", "florestas", "incomum", 2, 8, 32, "agitado", "round", "#9ca3af", "#dc2626", "Dentes afiados como navalhas.", habitat="rio"),
    F("arraia_doce", "Arraia de Água Doce", "florestas", "raro", 5, 30, 36, "calmo", "ray", "#78350f", "#fcd34d", "Pintas como onça no dorso.", habitat="lago"),
    F("enguia_selva", "Enguia da Selva", "florestas", "incomum", 1, 6, 34, "erratico", "eel", "#14532d", "#86efac", "Desliza entre raízes do mangue.", habitat="mangue"),
    F("serpente_mangue", "Serpente dos Manguezais", "florestas", "epico", 30, 120, 40, "teimoso", "eel", "#365314", "#facc15", "Rainha dos manguezais.", habitat="mangue"),
    F("pirarucu", "Pirarucu Ancestral", "florestas", "lendario", 80, 250, 44, "teimoso", "long", "#7f1d1d", "#fca5a5", "Um gigante pré-histórico dos lagos.", habitat="lago"),
    F("guardiao_verde", "Guardião das Águas Verdes", "florestas", "mitico", 100, 350, 52, "erratico", "dragon", "#065f46", "#6ee7b7", "Vive no lago escondido da selva.", habitat="oculto"),
    F("raiz_ancestral", "Raiz Ancestral", "florestas", "secreto", 40, 150, 60, "erratico", "eel", "#3f2a14", "#bef264", "Desperta na Tempestade Tropical, no lago escondido.",
      habitat="oculto", secret=True, conditions={"event": "tempestade_tropical"}),
]

FISH_BY_ID = {f["id"]: f for f in FISH}


def fish_for_island(island_id: str):
    """Retorna somente as espécies da ilha (os bestiários nunca se misturam)."""
    return [f for f in FISH if f["island"] == island_id]
