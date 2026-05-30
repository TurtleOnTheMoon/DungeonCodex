grammar: dict[str, list[str]] = {
    # ── Descripción de habitaciones ───────────────────────────────────────────
    "room": ["#mood# #space#. #detail#"],
    "mood": [
        "Húmedo y frío,",
        "Tenuemente iluminado,",
        "Con olor a putrefacción,",
        "En un silencio inquietante,",
        "Envuelto en sombras,",
        "Con aire viciado,",
    ],
    "space": [
        "una cámara de piedra baja forrada con #wall#",
        "un salón abovedado con #ceiling# sobre tu cabeza",
        "un corredor derrumbado que da a #floor_feature#",
        "un pasaje estrecho tallado en roca viva",
        "una amplia caverna que refleja tenuemente la luz de las antorchas",
    ],
    "wall": [
        "apliques de hierro oxidado",
        "murales de batalla desvanecidos",
        "cadenas empernadas en la piedra",
        "estantes toscos de madera desmoronada",
        "arañazos dejados por algo enorme",
    ],
    "ceiling": [
        "arcos desmoronados",
        "estalactitas colgantes",
        "vigas de madera ennegrecidas",
        "telarañas tan densas que bloquean la luz",
    ],
    "floor_feature": [
        "un altar de piedra destrozado",
        "huesos esparcidos y armadura oxidada",
        "una fuente seca tallada en forma de calavera",
        "una puerta de hierro rota colgando de un gozne",
    ],
    "detail": [
        "#enemy_present#",
        "El silencio te presiona por todos lados.",
        "#atmosphere#",
        "Escuchas algo moverse en la oscuridad.",
        "Una brisa tenue trae olor a sangre.",
    ],
    "enemy_present": [
        "Un #enemy# acecha cerca de la pared del fondo.",
        "Dos #enemy#s bloquean la salida.",
        "Tres #enemy#s emergen de las sombras.",
        "Un #enemy# se gira para enfrentarte.",
    ],
    "enemy": [
        "esqueleto", "goblin", "rata gigante", "cultista oscuro",
        "espectro", "zombi", "explorador orco", "kobold",
    ],
    "atmosphere": [
        "En algún lugar, el agua gotea sin parar.",
        "El aire huele levemente a azufre.",
        "La luz de una antorcha parpadea desde una fuente invisible.",
        "Las paredes están resbaladizas por la humedad.",
    ],
    # ── Combate ──────────────────────────────────────────────────────────────
    "combat_hit": [
        "Tu golpe da en el blanco. #damage_flavor#",
        "Conectas limpiamente. #damage_flavor#",
        "Un golpe sólido. #damage_flavor#",
    ],
    "combat_miss": [
        "Tu ataque roza sin causar daño.",
        "El enemigo esquiva tu golpe.",
        "Fallas el swing — el golpe cae en el aire.",
        "Por poco. El enemigo apenas se inmuta.",
    ],
    "damage_flavor": [
        "El enemigo tambalea.",
        "Aparece sangre donde antes no había nada.",
        "Un hueso cruje bajo el impacto.",
        "La criatura retrocede.",
    ],
    # ── Botín ────────────────────────────────────────────────────────────────
    "loot_found": [
        "Encuentras #loot_item# entre los escombros.",
        "Bajo el polvo: #loot_item#.",
        "Medio escondido entre los restos — #loot_item#.",
    ],
    "loot_item": [
        "una poción de salud agrietada",
        "un pergamino de origen incierto",
        "un puñado de monedas de oro",
        "una daga oxidada aún afilada en el filo",
        "un anillo deslucido",
    ],
    # ── Descanso ─────────────────────────────────────────────────────────────
    "rest": [
        "Apoyas la espalda en la fría piedra y cierras los ojos. El silencio se mantiene.",
        "Un breve descanso. Tu respiración se estabiliza.",
        "Te sientas entre las ruinas y dejas que el dolor ceda.",
    ],
    # ── Transición de piso ────────────────────────────────────────────────────
    "floor_descend": [
        "Desciendes más profundo. El aire se vuelve más pesado.",
        "Las escaleras bajan hacia una oscuridad que devora el sonido.",
        "Otro nivel. Las paredes se sienten más cercanas aquí.",
    ],
}
