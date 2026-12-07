"""
Catalogo de ataques especificos (fisicos y magicos) y de clases de personaje.
Cada clase se especializa: el Guerrero solo pelea cuerpo a cuerpo (con bonus de
ataque/defensa/critico), el Mago solo usa hechizos (con mucho mana), y el
Picaro es hibrido con la mayor probabilidad de critico y de provocar estados.
"""

# --- ataques fisicos (disponibles via el boton "Atacar") ---
ATAQUES_FISICOS = {
    "golpe": dict(id="golpe", nombre="Golpe", tipo="fisico", dano_mult=1.0, mana=0,
                  prob_sangrado=0.15, prob_veneno=0.0, prob_aturdir=0.0,
                  desc="Ataque basico y confiable, buen daño parejo."),
    "estocada_sangrante": dict(id="estocada_sangrante", nombre="Estocada Sangrante", tipo="fisico",
                                dano_mult=0.8, mana=0, prob_sangrado=0.55, prob_veneno=0.0, prob_aturdir=0.0,
                                desc="Menos daño directo, pero sangra casi seguro."),
    "golpe_aturdidor": dict(id="golpe_aturdidor", nombre="Golpe Aturdidor", tipo="fisico",
                             dano_mult=0.85, mana=0, prob_sangrado=0.0, prob_veneno=0.0, prob_aturdir=0.30,
                             desc="Golpe calculado: buena chance de aturdir al rival."),
    "golpe_debil": dict(id="golpe_debil", nombre="Golpe Debil", tipo="fisico",
                         dano_mult=0.5, mana=0, prob_sangrado=0.05, prob_veneno=0.0, prob_aturdir=0.0,
                         desc="Un mago no pelea bien cuerpo a cuerpo."),
}

# --- hechizos (disponibles via el boton "Especial") ---
ATAQUES_MAGICOS = {
    "bola_fuego": dict(id="bola_fuego", nombre="Bola de Fuego", tipo="magico", dano_mult=1.3, mana=4,
                        prob_sangrado=0.0, prob_veneno=0.0, prob_aturdir=0.0,
                        desc="El hechizo de mas daño directo."),
    "toque_venenoso": dict(id="toque_venenoso", nombre="Toque Venenoso", tipo="magico", dano_mult=0.6, mana=3,
                            prob_sangrado=0.0, prob_veneno=0.65, prob_aturdir=0.0,
                            desc="Poco daño, pero envenena casi seguro."),
    "onda_aturdidora": dict(id="onda_aturdidora", nombre="Onda Aturdidora", tipo="magico", dano_mult=0.7, mana=5,
                             prob_sangrado=0.0, prob_veneno=0.0, prob_aturdir=0.35,
                             desc="Puede dejar al rival sin su proximo turno."),
}

TODOS_LOS_ATAQUES = {**ATAQUES_FISICOS, **ATAQUES_MAGICOS}

# --- clases de personaje: especializacion en tipos de ataque + potenciadores pasivos ---
CLASES = {
    "guerrero": dict(
        id="guerrero", nombre="Guerrero",
        ataque_mult=1.25, defensa_mult=1.25, mana_mult=0.6, hp_mult=1.20, prob_critico=0.20,
        def_reduccion=0.50, def_evasion=0.0,   # Defender: -50% de daño
        fisicos=["golpe", "estocada_sangrante", "golpe_aturdidor"], magicos=[],
        desc="Fuerte y resistente (+25% ataque, +25% defensa, +20% HP). Solo pelea\n"
             "cuerpo a cuerpo, pero pega muy duro y casi nunca falla un critico (20%)."),
    "mago": dict(
        id="mago", nombre="Mago",
        ataque_mult=1.15, defensa_mult=1.1, mana_mult=2.4, hp_mult=1.1, prob_critico=0.05,
        def_reduccion=0.0, def_evasion=0.50,   # Defender: 50% de esquivar el golpe
        fisicos=["golpe_debil"], magicos=["bola_fuego", "toque_venenoso", "onda_aturdidora"],
        desc="Mucho mana (x2.4) y el catalogo mas variado: fuego, veneno y aturdimiento.\n"
             "Solo usa hechizos; sin mana apenas pega, asi que administralo bien."),
    "picaro": dict(
        id="picaro", nombre="Picaro",
        ataque_mult=1.05, defensa_mult=0.95, mana_mult=1.1, hp_mult=1.0, prob_critico=0.30,
        def_reduccion=0.30, def_evasion=0.30,  # Defender: ambos, pero mas suaves
        fisicos=["golpe", "estocada_sangrante"], magicos=["toque_venenoso"],
        desc="Equilibrado, con la MAYOR probabilidad de critico (30%). Combina\n"
             "ataques fisicos y un hechizo de veneno para un estilo versatil."),
}


def mult_critico(atacante_clase_id):
    return CLASES[atacante_clase_id]["prob_critico"]
