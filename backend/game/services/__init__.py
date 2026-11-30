"""
Serviços autoritativos do servidor ("ServerScriptService/Services").

Comunicação entre módulos:
  routers/game.py  ->  fishing_service / shop_service / oxygen_service / ...  (ações)
  serviços de ação ->  xp_service, quest_service, bestiary_service, inventory_service (efeitos)
  todos            ->  data_service (carregar/salvar o documento do jogador no MongoDB)
Cada ação recebe uma lista "notes" (notificações) que volta ao cliente para exibir toasts.
"""
