"""
Pacote do jogo AS SEIS ILHAS.

Organização (equivalente à estrutura sugerida para o Roblox Studio):
- game/config/   -> "ReplicatedStorage/Modules": tabelas de configuração compartilhadas
                    (peixes, ilhas, mutações, raridades, varas, oxigênio, missões, XP...).
                    O cliente recebe tudo via GET /api/config, então NÃO há duplicação.
- game/services/ -> "ServerScriptService/Services": regras autoritativas do servidor
                    (pesca, RNG, mutação, economia, XP, missões, oxigênio, afogamento...).
- routers/game.py -> "Remotes": endpoints HTTP que o cliente chama (FishRequest, SellRequest...).

Regra de ouro: o cliente NUNCA decide dinheiro, raridade, recompensa ou resultado de captura.
Ele apenas pede ações; o servidor sorteia, valida e grava.
"""
