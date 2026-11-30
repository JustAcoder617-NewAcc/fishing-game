"""
IslandService — descobre em qual ilha/habitat/zona uma posição do mundo está.

É a base da REGRA FUNDAMENTAL: a ilha de pesca é determinada pelo servidor a partir da posição,
não pelo cliente. Fora de qualquer zona não há ecossistema (nenhum peixe).
"""
import math

from game.config.island_config import ISLANDS


def distance(ax: float, az: float, bx: float, bz: float) -> float:
    """Distância no plano XZ."""
    return math.hypot(ax - bx, az - bz)


def island_at(x: float, z: float):
    """Retorna a ilha cuja zona contém o ponto (a mais próxima, se houver sobreposição)."""
    best, best_d = None, float("inf")
    for isl in ISLANDS:
        d = distance(x, z, isl["x"], isl["z"])
        if d <= isl["zone_radius"] and d < best_d:
            best, best_d = isl, d
    return best


def habitat_at(island: dict, x: float, z: float) -> str:
    """Sub-habitat (ex.: rio/lago/mangue/oculto nas Florestas). Padrão: 'mar'."""
    for hab in island.get("habitats", []):
        if distance(x, z, island["x"] + hab["x"], island["z"] + hab["z"]) <= hab["r"]:
            return hab["id"]
    return "mar"


def in_crater(island: dict, x: float, z: float) -> bool:
    """True se o ponto está dentro da cratera da Ilha dos 7 Abismos."""
    return island.get("inner_radius") is not None and distance(x, z, island["x"], island["z"]) < island["inner_radius"]


def world_pos(island: dict, rel) -> tuple:
    """Converte coordenadas relativas da ilha em coordenadas do mundo."""
    return island["x"] + rel[0], island["z"] + rel[1]
