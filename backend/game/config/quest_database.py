"""
QuestDatabase — TODAS as missões são apenas configuração.

COMO CRIAR UMA MISSÃO: adicione um dicionário em QUESTS. O QuestService detecta
automaticamente o progresso a partir do "objective" e do filtro "target".

Objetivos (objective) suportados e campos de "target":
- catch            -> {island?, min_tier?, mutation? ("any" ou id), fish_id?}  (soma 1 por captura)
- discover_species -> {island?}                                               (soma 1 por espécie nova)
- visit_island     -> {island}                                                (1 ao descobrir a ilha)
- sell             -> {}                                                      (soma nº de peixes vendidos)
- buy_equipment    -> {category? ("rod","boat","oxygen","bait","decor")}       (soma 1 por compra)
- reach_layer      -> {layer}                                                 (1 ao alcançar a camada)
- survive          -> {layer}                                                 (soma segundos na camada)
- bestiary_percent -> {island}                                                (progresso = % atual)
- defeat_leviathan -> {}

Categorias: npc, diaria, exploracao, colecao, evento, secreta, sobrevivencia.
Requisitos: {"level": n, "quests": [ids concluídas], "island": id descoberta}.
- daily=True: missão diária (reinicia todo dia, data ancorada no servidor).
- event="id": só pode progredir enquanto o evento estiver ativo.
- hidden=True: missão secreta, só aparece depois que os requisitos forem cumpridos.
"""


def Q(qid, name, desc, npc, island, category, objective, amount, money, xp, target=None, req=None, **extra):
    """Atalho para declarar uma missão."""
    return {
        "id": qid, "name": name, "description": desc, "npc": npc, "island": island,
        "category": category, "objective": objective, "target": target or {}, "amount": amount,
        "reward_money": money, "reward_xp": xp, "requirements": req or {},
        "daily": extra.get("daily", False), "event": extra.get("event"), "hidden": extra.get("hidden", False),
    }


QUESTS = [
    # ---- Tutorial / NPC da Ilha-da-Amizade ----
    Q("primeira_pesca", "Primeira Fisgada", "Capture seu primeiro peixe na Ilha-da-Amizade.", "Vendedor", "amizade", "npc", "catch", 1, 100, 50, {"island": "amizade"}),
    Q("cinco_peixes", "Mãos à Obra", "Capture 5 peixes na Ilha-da-Amizade.", "Vendedor", "amizade", "npc", "catch", 5, 250, 120, {"island": "amizade"}, {"quests": ["primeira_pesca"]}),
    Q("vender_peixes", "Negócio Fechado", "Venda 5 peixes ao Vendedor.", "Vendedor", "amizade", "npc", "sell", 5, 200, 100),
    Q("dourado_1", "Brilho de Ouro", "Capture um peixe com a mutação Dourado.", "Arquiteto", "amizade", "colecao", "catch", 1, 1000, 400, {"mutation": "dourado"}),
    Q("raro_amizade", "Olhar Atento", "Capture um peixe Raro ou melhor.", "Vendedor", "amizade", "npc", "catch", 1, 600, 300, {"min_tier": 2}),
    Q("primeira_vara", "Equipamento Novo", "Compre uma vara nova na loja.", "Vendedor", "amizade", "npc", "buy_equipment", 1, 300, 150, {"category": "rod"}),
    # ---- Exploração ----
    Q("visitar_ciencia", "Rumo ao Laboratório", "Descubra a Ilha da Ciência.", "Arquiteto", "amizade", "exploracao", "visit_island", 1, 800, 200, {"island": "ciencia"}, {"level": 2}),
    Q("visitar_minas", "Brilho nas Montanhas", "Descubra as Minas de Poder.", "Arquiteto", "ciencia", "exploracao", "visit_island", 1, 1500, 300, {"island": "minas"}, {"level": 3}),
    Q("visitar_florestas", "Chamado da Selva", "Descubra as Florestas-Equatoriais.", "Arquiteto", "amizade", "exploracao", "visit_island", 1, 1500, 300, {"island": "florestas"}, {"level": 3}),
    Q("visitar_torre", "Acima das Nuvens", "Descubra a Torre da Visão.", "Arquiteto", "florestas", "exploracao", "visit_island", 1, 2500, 400, {"island": "torre"}, {"level": 5}),
    Q("visitar_abismos", "A Grande Cratera", "Descubra a Ilha dos 7 Abismos.", "Arquiteto", "minas", "exploracao", "visit_island", 1, 4000, 600, {"island": "abismos"}, {"level": 6}),
    # ---- Coleção ----
    Q("especies_10", "Naturalista", "Descubra 10 espécies diferentes.", "Vendedor", "amizade", "colecao", "discover_species", 10, 3000, 800),
    Q("bestiario_amizade", "Enciclopédia da Amizade", "Complete 100% do bestiário da Ilha-da-Amizade.", "Vendedor", "amizade", "colecao", "bestiary_percent", 100, 15000, 3000, {"island": "amizade"}),
    Q("tecnologico_1", "Cobaia de Ouro", "Capture um peixe Tecnológico.", "Vendedor", "ciencia", "colecao", "catch", 1, 4000, 800, {"mutation": "tecnologico"}, {"island": "ciencia"}),
    Q("selvagem_1", "Espírito da Selva", "Capture um peixe Selvagem.", "Vendedor", "florestas", "colecao", "catch", 1, 4000, 800, {"mutation": "selvagem"}, {"island": "florestas"}),
    Q("ciencia_5", "Assistente de Laboratório", "Capture 5 peixes na Ilha da Ciência.", "Vendedor", "ciencia", "npc", "catch", 5, 1500, 400, {"island": "ciencia"}, {"island": "ciencia"}),
    Q("minas_5", "Mineiro das Águas", "Capture 5 peixes nas Minas de Poder.", "Vendedor", "minas", "npc", "catch", 5, 2500, 500, {"island": "minas"}, {"island": "minas"}),
    Q("torre_lendario", "Guardião do Céu", "Capture um peixe Lendário na Torre da Visão.", "Vendedor", "torre", "npc", "catch", 1, 20000, 2500, {"island": "torre", "min_tier": 4}, {"island": "torre"}),
    # ---- Sobrevivência / Oxigênio ----
    Q("comprar_oxigenio", "Respire Fundo", "Compre seu primeiro equipamento de oxigênio.", "Arquiteto dos Abismos", "abismos", "sobrevivencia", "buy_equipment", 1, 2000, 500, {"category": "oxygen"}, {"island": "abismos"}),
    Q("sobreviver_penumbra", "Dois Minutos na Penumbra", "Sobreviva 120 segundos no Abismo da Penumbra.", "Arquiteto dos Abismos", "abismos", "sobrevivencia", "survive", 120, 3000, 700, {"layer": 1}, {"island": "abismos"}),
    Q("alcancar_silencio", "Ouvindo o Silêncio", "Alcance o Abismo do Silêncio.", "Arquiteto dos Abismos", "abismos", "sobrevivencia", "reach_layer", 1, 4000, 900, {"layer": 2}, {"island": "abismos"}),
    Q("explorar_ossos", "Cemitério Colossal", "Explore o Abismo dos Ossos.", "Arquiteto dos Abismos", "abismos", "sobrevivencia", "reach_layer", 1, 8000, 1500, {"layer": 3}, {"quests": ["alcancar_silencio"]}),
    Q("alcancar_vazio", "Encarando o Vazio", "Alcance o Abismo do Vazio.", "Arquiteto dos Abismos", "abismos", "sobrevivencia", "reach_layer", 1, 40000, 5000, {"layer": 6}, {"quests": ["explorar_ossos"]}),
    Q("chegar_final", "O Fim de Tudo", "Chegue ao Abismo Final.", "Arquiteto dos Abismos", "abismos", "sobrevivencia", "reach_layer", 1, 80000, 9000, {"layer": 7}, {"quests": ["alcancar_vazio"]}),
    Q("abissal_1", "Monstro das Profundezas", "Capture um peixe com mutação Abissal.", "Vendedor Abissal", "abismos", "colecao", "catch", 1, 10000, 1500, {"mutation": "abissal"}, {"island": "abismos"}),
    # ---- Eventos ----
    Q("evento_dourado", "Sob a Chuva Dourada", "Capture 3 peixes durante a Chuva Dourada.", "Vendedor", "amizade", "evento", "catch", 3, 3000, 600, {"island": "amizade"}, event="chuva_dourada"),
    Q("evento_meteoros", "Pescador de Estrelas", "Capture 2 peixes durante a Chuva de Meteoros.", "Vendedor", "torre", "evento", "catch", 2, 8000, 1200, {"island": "torre"}, event="meteoros"),
    Q("evento_experimento", "Resultado Inesperado", "Capture 3 peixes durante o Experimento Científico.", "Vendedor", "ciencia", "evento", "catch", 3, 5000, 900, {"island": "ciencia"}, event="experimento"),
    # ---- Secretas ----
    Q("secreta_mutacoes", "Colecionador de Anomalias", "Capture 5 peixes mutados de qualquer ilha.", "???", "amizade", "secreta", "catch", 5, 12000, 2000, {"mutation": "any"}, {"level": 5}, hidden=True),
    Q("secreta_leviata", "O Maior de Todos", "Derrote o Leviatã no Abismo Final.", "???", "abismos", "secreta", "defeat_leviathan", 1, 100000, 20000, {}, {"level": 10}, hidden=True),
]

# Missões diárias: o servidor escolhe 3 por dia (determinístico pela data).
DAILY_POOL = [
    Q("diaria_capturar_10", "Diária: Rede Cheia", "Capture 10 peixes em qualquer ilha.", "Vendedor", "amizade", "diaria", "catch", 10, 800, 250, daily=True),
    Q("diaria_raro_2", "Diária: Olho Clínico", "Capture 2 peixes Raros ou melhores.", "Vendedor", "amizade", "diaria", "catch", 2, 1200, 350, {"min_tier": 2}, daily=True),
    Q("diaria_vender_15", "Diária: Mercado Aberto", "Venda 15 peixes.", "Vendedor", "amizade", "diaria", "sell", 15, 900, 250, daily=True),
    Q("diaria_mutacao", "Diária: Anomalia", "Capture 1 peixe mutado.", "Vendedor", "amizade", "diaria", "catch", 1, 1500, 400, {"mutation": "any"}, daily=True),
    Q("diaria_especie", "Diária: Descobridor", "Descubra 1 espécie nova.", "Vendedor", "amizade", "diaria", "discover_species", 1, 1000, 300, daily=True),
    Q("diaria_mergulho", "Diária: Fôlego", "Sobreviva 60 segundos na Penumbra.", "Arquiteto dos Abismos", "abismos", "diaria", "survive", 60, 1500, 400, {"layer": 1}, {"island": "abismos"}, daily=True),
]
DAILY_COUNT = 3

ALL_QUESTS = QUESTS + DAILY_POOL
QUEST_BY_ID = {q["id"]: q for q in ALL_QUESTS}
