# SPDX-License-Identifier: GPL-3.0-only
"""Binomial names for organisms: a genus from the role, an epithet from the species."""
from __future__ import annotations

import random

GENERA = {
    "ritmo": ["Pulsaria", "Tympania", "Crotalia", "Batteria", "Ictus", "Cadentia", "Percussa", "Rhythmia"],
    "basso": ["Radix", "Gravisia", "Profunda", "Fundamenta", "Bassula", "Tellura", "Rhizoma", "Grevia"],
    "accordi": ["Corolla", "Harmonia", "Triadea", "Corymba", "Umbella", "Consona", "Accordia", "Racemia"],
    "melodia": ["Cantilla", "Melisma", "Volucra", "Aria", "Lirica", "Fistula", "Tropaea", "Cantharia"],
    "tappeto": ["Muscosa", "Nebula", "Velaria", "Lichena", "Bruma", "Stratia", "Caligia", "Pratia"],
}
EPITHETS = {
    "deep_house": ["profunda", "nocturna", "velutina"], "house": ["chicagoensis", "domestica", "gaudens"],
    "tech_house": ["machinalis", "rotans"], "afro_house": ["africana", "tribalis"],
    "amapiano": ["pianensis", "lignea", "pretoriana"], "gqom": ["durbanensis", "fracta", "tenebrosa"],
    "techno": ["ferrea", "detroitensis", "industrialis"], "hard_techno": ["durissima", "furens"],
    "trance": ["ascendens", "hypnotica", "extatica"], "uk_garage": ["londinensis", "claudicans"],
    "drum_and_bass": ["celeris", "fluens"], "jungle": ["silvestris", "amenica"],
    "dubstep": ["oscillans", "gravissima"], "trap": ["atlantica", "tremula"], "footwork": ["saltans", "chicagoana"],
    "jersey_club": ["newarkensis", "elastica"], "breakbeat": ["fracticosa", "funkosa"], "electro": ["robotica", "electrica"],
    "hardcore": ["rotterdamensis", "furiosa"], "happy_hardcore": ["laeta", "rapidissima"], "hardstyle": ["clamans", "dura"],
    "reggaeton": ["dembowii", "boricua", "caribaea"], "moombahton": ["lenta", "tropicalis"],
    "dancehall": ["jamaicensis", "kingstonia"], "baile_funk": ["carioca", "favelae"],
    "afrobeats": ["lagosiana", "festiva"], "hip_hop": ["urbana", "bronxiana"], "phonk": ["memphisiana", "derapans"],
    "selvatico": ["sylvatica", "erratica", "vagans", "incerta", "spontanea"], "ambient": ["eterea", "immobilis", "aerea"],
    "glitch": ["fracta", "vitiosa", "digitalis"], "minimal": ["minima", "subtilis"],
}


def make(species_id: str, role: str, rng: random.Random) -> str:
    genus = rng.choice(GENERA.get(role, GENERA["ritmo"]))
    epithet = rng.choice(EPITHETS.get(species_id, EPITHETS["selvatico"]))
    return f"{genus} {epithet}"


def offspring(name: str, rng: random.Random) -> str:
    """A child keeps the genus and gets a variety suffix."""
    parts = name.split()
    genus = parts[0] if parts else "Planta"
    epithet = parts[1] if len(parts) > 1 else "nova"
    var = rng.choice(["minor", "major", "nova", "fertilis", "rubra", "alba", "nigra", "viridis", "aurea", "lenta"])
    return f"{genus} {epithet} {var}"
