"""Offline TV strings. Never derive the TV language from a track or a client."""
from __future__ import annotations

import os
import re

LANGUAGES = ("fr", "en", "de", "es", "it", "nl", "pt")


def tv_locale(value: str | None = None) -> str:
    if value is None:
        value = os.environ.get("NBX_UI_LOCALE", "fr")
    lang = re.split(r"[-_.@]", value.strip().lower(), maxsplit=1)[0]
    return lang if lang in LANGUAGES else "fr"


def tr(key: str, locale: str | None = None, **fields) -> str:
    text = MESSAGES[key][tv_locale(locale)]
    return text.format(**fields) if fields else text


def _row(*values):
    if len(values) != len(LANGUAGES):
        raise ValueError(f"Incomplete TV translations for {values[0]}")
    return dict(zip(LANGUAGES, values))


# Each row follows LANGUAGES: FR, EN, DE, ES, IT, NL, PT.
MESSAGES = {
    # Menus and program information
    "art_guide": _row(
        "Guide TV", "TV Guide", "TV-Programm", "Guía de TV", "Guida TV", "Tv-gids", "Guia de TV",
    ),
    "mosaic": _row(
        "Mosaïque", "Mosaic", "Mosaik", "Mosaico", "Mosaico", "Mozaïek", "Mosaico",
    ),
    "teletext": _row(
        "Télétexte", "Teletext", "Videotext", "Teletexto", "Televideo", "Teletekst", "Teletexto",
    ),
    "text_keys": _row(
        "Haut / bas : chaîne", "Up / down: channel", "Auf / ab: Sender", "Arriba / abajo: canal",
        "Su / giù: canale", "Omhoog / omlaag: zender", "Cima / baixo: canal",
    ),
    "no_summary": _row(
        "Résumé indisponible", "No summary available", "Keine Beschreibung", "Sin resumen",
        "Riassunto non disponibile", "Geen samenvatting", "Sem resumo",
    ),
    "live_guide": _row(
        "À l’antenne", "On air", "Jetzt im TV", "En emisión", "In onda", "Nu op tv", "No ar",
    ),
    "episode_browser": _row(
        "Épisodes", "Episodes", "Folgen", "Episodios", "Episodi", "Afleveringen", "Episódios",
    ),
    "no_episodes": _row(
        "Aucun épisode", "No episodes", "Keine Folgen", "Sin episodios", "Nessun episodio",
        "Geen afleveringen", "Sem episódios",
    ),
    "no_program": _row(
        "Pas de programme", "No program", "Kein Programm", "Sin programación", "Nessun programma",
        "Geen programma", "Sem programa",
    ),
    "untitled": _row(
        "Sans titre", "Untitled", "Ohne Titel", "Sin título", "Senza titolo", "Zonder titel",
        "Sem título",
    ),
    "interlude": _row(
        "Interlude", "Intermission", "Pause", "Intermedio", "Intervallo", "Pauze", "Intervalo",
    ),
    "up_next": _row(
        "À suivre", "Up next", "Danach", "A continuación", "A seguire", "Hierna", "A seguir",
    ),
    "on_air": _row(
        "EN COURS", "ON AIR", "JETZT", "EN CURSO", "IN ONDA", "NU OP TV", "NO AR",
    ),
    "watch": _row(
        "OK : Regarder", "OK: Watch", "OK: Ansehen", "OK: Ver", "OK: Guarda", "OK: Kijken", "OK: Ver",
    ),
    "play": _row(
        "OK : Lire", "OK: Play", "OK: Abspielen", "OK: Reproducir", "OK: Riproduci", "OK: Afspelen",
        "OK: Reproduzir",
    ),
    "browse": _row(
        "Parcourir : Épisodes", "Browse: Episodes", "Stöbern: Folgen", "Explorar: Episodios",
        "Sfoglia: Episodi", "Bladeren: Afleveringen", "Explorar: Episódios",
    ),
    "back": _row(
        "Retour", "Back", "Zurück", "Atrás", "Indietro", "Terug", "Voltar",
    ),
    "arrows": _row(
        "Flèches : naviguer", "Arrows: navigate", "Pfeile: navigieren", "Flechas: navegar",
        "Frecce: naviga", "Pijlen: navigeren", "Setas: navegar",
    ),
    "pages": _row(
        "Gauche / droite : page", "Left / right: page", "Links / rechts: Seite", "Izq. / der.: página",
        "Sinistra / destra: pagina", "Links / rechts: pagina", "Esq. / dir.: página",
    ),
    "playback": _row(
        "LECTURE", "PLAYBACK", "WIEDERGABE", "REPRODUCIR", "RIPRODUCI", "AFSPELEN", "REPRODUZIR",
    ),
    "episode_missing": _row(
        "Épisode indisponible", "Episode unavailable", "Folge nicht verfügbar", "Episodio no disponible",
        "Episodio non disponibile", "Aflevering niet beschikbaar", "Episódio indisponível",
    ),
    # Two-line notices: labels up to 11 characters, descriptions up to 33.
    "now": _row(
        "EN COURS", "NOW", "JETZT", "AHORA", "ORA", "NU", "AGORA",
    ),
    "next": _row(
        "À SUIVRE", "NEXT", "DANACH", "DESPUÉS", "A SEGUIRE", "HIERNA", "A SEGUIR",
    ),
    "picture": _row(
        "IMAGE", "PICTURE", "BILD", "IMAGEN", "IMMAGINE", "BEELD", "IMAGEM",
    ),
    "studio": _row(
        "Studio", "Studio", "Studio", "Studio", "Studio", "Studio", "Studio",
    ),
    "soft_crt": _row(
        "Tube doux", "Soft CRT", "Sanfter Röhreneffekt", "CRT suave", "CRT attenuato",
        "Zacht beeldbuiseffect", "CRT suave",
    ),
    "vhs": _row(
        "VHS", "VHS", "VHS", "VHS", "VHS", "VHS", "VHS",
    ),
    "no_filter": _row(
        "Sans filtre", "No filter", "Ohne Filter", "Sin filtro", "Nessun filtro", "Zonder filter",
        "Sem filtro",
    ),
    "profile_missing": _row(
        "Profil indisponible", "Preset unavailable", "Profil nicht verfügbar", "Perfil no disponible",
        "Profilo non disponibile", "Profiel niet beschikbaar", "Perfil indisponível",
    ),
    "standby": _row(
        "VEILLE", "STANDBY", "STANDBY", "REPOSO", "STANDBY", "STAND-BY", "EM ESPERA",
    ),
    "cancel": _row(
        "ANNULER", "CANCEL", "ABBRECHEN", "CANCELAR", "ANNULLA", "ANNULEREN", "CANCELAR",
    ),
    "bedtime": _row(
        "COUCHER", "BEDTIME", "SCHLAFTIMER", "TEMPORIZ.", "TIMER", "BEDTIJD", "TEMPORIZ.",
    ),
    "cancelled": _row(
        "Mise en veille annulée", "Sleep timer cancelled", "Schlaftimer abgebrochen",
        "Temporizador cancelado", "Timer annullato", "Slaaptimer geannuleerd", "Temporizador cancelado",
    ),
    "at_end": _row(
        "À la fin du programme", "At the end of the program", "Am Ende der Sendung",
        "Al finalizar el programa", "Alla fine del programma", "Aan het einde van het programma",
        "No fim do programa",
    ),
    "within_15": _row(
        "Dans 15 min au plus", "Within 15 min", "In spätestens 15 min", "En 15 min como máximo",
        "Entro 15 min", "Binnen 15 min", "Dentro de 15 min, no máximo",
    ),
    "in_minutes": _row(
        "Dans {minutes} min", "In {minutes} min", "In {minutes} min", "En {minutes} min",
        "Tra {minutes} min", "Over {minutes} min", "Daqui a {minutes} min",
    ),
    "press_again": _row(
        "Rappuyez sur Coucher", "Press Bedtime again", "Schlafenszeit erneut drücken",
        "Pulsa de nuevo la misma tecla", "Premi di nuovo lo stesso tasto", "Druk opnieuw op Bedtijd",
        "Prima novamente a mesma tecla",
    ),
    # Playback, viewing time and audio
    "unavailable": _row(
        "LECTURE INDISPONIBLE", "PLAYBACK UNAVAILABLE", "WIEDERGABE NICHT MÖGLICH",
        "REPRODUCCIÓN NO DISPONIBLE", "RIPRODUZIONE NON DISPONIBILE", "AFSPELEN NIET MOGELIJK",
        "REPRODUÇÃO INDISPONÍVEL",
    ),
    "no_channel": _row(
        "CHAÎNE INCONNUE", "NO CHANNEL", "SENDER UNBEKANNT", "CANAL DESCONOCIDO", "CANALE SCONOSCIUTO",
        "ONBEKENDE ZENDER", "CANAL DESCONHECIDO",
    ),
    "no_signal": _row(
        "AUCUN SIGNAL", "NO SIGNAL", "KEIN SIGNAL", "SIN SEÑAL", "NESSUN SEGNALE", "GEEN SIGNAAL",
        "SEM SINAL",
    ),
    "skip": _row(
        "FICHIER IGNORÉ", "SKIPPING FILE", "DATEI ÜBERSPRUNGEN", "ARCHIVO OMITIDO", "FILE SALTATO",
        "BESTAND OVERGESLAGEN", "FICHEIRO IGNORADO",
    ),
    "standby_failed": _row(
        "VEILLE IMPOSSIBLE", "STANDBY UNAVAILABLE", "STANDBY NICHT MÖGLICH", "REPOSO NO DISPONIBLE",
        "STANDBY NON DISPONIBILE", "STAND-BY NIET MOGELIJK", "MODO DE ESPERA INDISPONÍVEL",
    ),
    "goodbye": _row(
        "AU REVOIR", "GOODBYE", "AUF WIEDERSEHEN", "ADIÓS", "ARRIVEDERCI", "TOT ZIENS", "ATÉ BREVE",
    ),
    "remaining": _row(
        "TEMPS RESTANT : {minutes} MIN", "TIME LEFT: {minutes} MIN", "RESTZEIT: {minutes} MIN",
        "TIEMPO RESTANTE: {minutes} MIN", "TEMPO RIMASTO: {minutes} MIN",
        "RESTERENDE TIJD: {minutes} MIN", "TEMPO RESTANTE: {minutes} MIN",
    ),
    "pause": _row(
        "PAUSE", "PAUSE", "PAUSE", "PAUSA", "PAUSA", "PAUZE", "PAUSA",
    ),
    "audio": _row(
        "AUDIO", "AUDIO", "TON", "AUDIO", "AUDIO", "GELUID", "ÁUDIO",
    ),
    "volume": _row(
        "Volume", "Volume", "Lautstärke", "Volumen", "Volume", "Volume", "Volume",
    ),
    "mute": _row(
        "Muet", "Mute", "Stumm", "Silencio", "Muto", "Gedempt", "Sem som",
    ),
    "tv_volume": _row(
        "VOL TV", "TV VOL", "TV-LAUTSTÄRKE", "VOL TV", "VOL TV", "TV-VOLUME", "VOL TV",
    ),
    "tv_mute": _row(
        "SON TV : MUET", "TV MUTE", "TV STUMM", "TV EN SILENCIO", "TV MUTA", "TV GELUID UIT",
        "TV SEM SOM",
    ),
    "no_tv_volume": _row(
        "VOLUME TV INDISPONIBLE", "NO TV VOLUME", "TV-LAUTSTÄRKE NICHT VERFÜGBAR",
        "VOLUMEN DE TV NO DISPONIBLE", "VOLUME TV NON DISPONIBILE", "TV-VOLUME NIET BESCHIKBAAR",
        "VOLUME DA TV INDISPONÍVEL",
    ),
    # POWER is the physical key printed on the remote.
    "power_question": _row(
        "ÉTEINDRE ?", "POWER OFF?", "ABSCHALTEN?", "¿APAGAR?", "SPEGNERE?", "UITZETTEN?", "DESLIGAR?",
    ),
    "power_cancel": _row(
        "Autre touche ou attente", "Press another key or wait", "Andere Taste drücken oder warten",
        "Pulsa otra tecla o espera", "Premi un altro tasto o attendi",
        "Druk op een andere toets of wacht", "Prima outra tecla ou aguarde",
    ),
    "power_press": _row(
        "Appui bref sur POWER · {seconds} s", "Tap POWER · {seconds} s",
        "POWER kurz drücken · {seconds} s", "Pulsa POWER brevemente · {seconds} s",
        "Premi brevemente POWER · {seconds} s", "Druk kort op POWER · {seconds} s",
        "Prima POWER brevemente · {seconds} s",
    ),
    "power_release": _row(
        "Relâchez POWER", "Release POWER", "POWER loslassen", "Suelta POWER", "Rilascia POWER",
        "Laat POWER los", "Solte POWER",
    ),
    "power_down": _row(
        "ARRÊT…", "SHUTTING DOWN…", "WIRD HERUNTERGEFAHREN…", "APAGANDO…", "SPEGNIMENTO…", "AFSLUITEN…",
        "A DESLIGAR…",
    ),
    "power_failed": _row(
        "ARRÊT NON CONFIRMÉ", "SHUTDOWN NOT CONFIRMED", "ABSCHALTEN NICHT BESTÄTIGT",
        "APAGADO NO CONFIRMADO", "SPEGNIMENTO NON CONFERMATO", "AFSLUITEN NIET BEVESTIGD",
        "ENCERRAMENTO NÃO CONFIRMADO",
    ),
    # Local pairing. Only labels are translated, never role IDs or codes.
    "pair_remote": _row(
        "Télécommande", "Remote control", "Fernbedienung", "Mando a distancia", "Telecomando",
        "Afstandsbediening", "Comando",
    ),
    "pair_admin": _row(
        "Administration", "Administration", "Verwaltung", "Administración", "Amministrazione", "Beheer",
        "Administração",
    ),
    "pair_cancel": _row(
        "Annuler", "Cancel", "Abbrechen", "Cancelar", "Annulla", "Annuleren", "Cancelar",
    ),
    "revoke": _row(
        "Révoquer tous les navigateurs", "Revoke access for all browsers", "Alle Browser trennen",
        "Desvincular todos los navegadores", "Scollega tutti i browser", "Alle browsers ontkoppelen",
        "Desassociar todos os navegadores",
    ),
    "revoke_question": _row(
        "Révoquer tous les navigateurs ?", "Revoke access for all browsers?", "Alle Browser trennen?",
        "¿Desvincular cada navegador?", "Scollegare tutti i browser?",
        "Alle browsers ontkoppelen?", "Desassociar todos os navegadores?",
    ),
    "revoked": _row(
        "Navigateurs révoqués", "Browser access revoked", "Alle Browser getrennt",
        "Navegadores desvinculados", "Browser scollegati", "Browsers ontkoppeld",
        "Navegadores desassociados",
    ),
    "revoke_failed": _row(
        "Échec de la révocation", "Could not revoke access", "Trennen fehlgeschlagen",
        "No se pudo revocar el acceso", "Revoca non riuscita", "Ontkoppelen mislukt",
        "Falha ao revogar o acesso",
    ),
    "pair_title": _row(
        "Studio · Associer un navigateur", "Studio · Pair a browser", "Studio · Browser koppeln",
        "Studio · Vincular un navegador", "Studio · Abbina un browser", "Studio · Browser koppelen",
        "Studio · Associar um navegador",
    ),
    "pair_short": _row(
        "Visible 5 s · Code unique valable 2 min", "Shown for 5 s · One-time code valid for 2 min",
        "5 s sichtbar · Einmalcode 2 min gültig", "Visible 5 s · Código de un solo uso válido 2 min",
        "Visibile per 5 s · Codice monouso valido 2 min", "5 s zichtbaar · Eenmalige code 2 min geldig",
        "Visível 5 s · Código de uso único válido por 2 min",
    ),
    "pair_code": _row(
        "Code unique · 2 min · Retour pour annuler", "One-time code · 2 min · Back to cancel",
        "Einmalcode · 2 min · Zurück zum Abbrechen", "Código de un solo uso · 2 min · Atrás: cancelar",
        "Codice monouso · 2 min · Indietro per annullare",
        "Eenmalige code · 2 min · Terug om te annuleren",
        "Código de uso único · 2 min · Voltar para cancelar",
    ),
    "pair_hold": _row(
        "Maintenez {seconds} s puis relâchez, ou utilisez Studio",
        "Hold for {seconds} s and release, or use Studio",
        "{seconds} s halten und loslassen oder Studio nutzen",
        "Mantén {seconds} s y suelta, o usa Studio",
        "Tieni premuto per {seconds} s e rilascia, o usa Studio",
        "Houd {seconds} s ingedrukt en laat los, of gebruik Studio",
        "Prima durante {seconds} s e solte, ou use o Studio",
    ),
    "pair_keys": _row(
        "↑ ↓ ou P+ P− · Retour pour annuler", "↑ ↓ or P+ P− · Back to cancel",
        "↑ ↓ oder P+ P− · Zurück zum Abbrechen", "↑ ↓ o P+ P− · Atrás para cancelar",
        "↑ ↓ o P+ P− · Indietro per annullare", "↑ ↓ of P+ P− · Terug om te annuleren",
        "↑ ↓ ou P+ P− · Voltar para cancelar",
    ),
    "pair_keys_shortcut": _row(
        "↑ ↓ ou P+ P− · Annuler : Retour ou {key_name} bref",
        "↑ ↓ or P+ P− · Cancel: Back or tap {key_name}",
        "↑ ↓ oder P+ P− · Abbruch: Zurück / {key_name} kurz",
        "↑ ↓ o P+ P− · Cancelar: Atrás o toque en {key_name}",
        "↑ ↓ o P+ P− · Annulla: Indietro o tocca {key_name}",
        "↑ ↓ of P+ P− · Annuleren: Terug / kort {key_name}",
        "↑ ↓ ou P+ P− · Cancelar: Voltar ou toque em {key_name}",
    ),
    "pair_ok": _row(
        "Valider : OK", "Confirm: OK", "Bestätigen: OK", "Confirmar: OK", "Conferma: OK",
        "Bevestigen: OK", "Confirmar: OK",
    ),
    "pair_shortcut": _row(
        "Valider : OK ou {key_name} {seconds} s, puis relâcher",
        "Confirm: OK or hold {key_name} for {seconds} s and release",
        "OK oder {key_name} {seconds} s halten und loslassen",
        "OK o mantén {key_name} {seconds} s y suelta",
        "OK o tieni premuto {key_name} per {seconds} s e rilascia",
        "OK of houd {key_name} {seconds} s ingedrukt en laat los",
        "OK ou prima {key_name} durante {seconds} s e solte",
    ),
    "mute_key": _row(
        "Muet", "Mute", "Stumm", "Silencio", "Muto", "Dempen", "Sem som",
    ),
}
