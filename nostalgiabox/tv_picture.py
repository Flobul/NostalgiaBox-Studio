"""Transient picture presets. Studio remains the only settings writer."""

from __future__ import annotations

import logging
from dataclasses import replace

from .tv_i18n import tr

log = logging.getLogger(__name__)

_PROFILES = (
    ("studio", {}),
    ("soft_crt", dict(
        crt_enabled=True, crt_curvature=0.08, crt_corner_radius=0.05,
        crt_vignette=0.18, crt_scanlines=True, crt_scanline_intensity=0.11,
        crt_phosphor_mask=True, crt_phosphor_intensity=0.09, crt_blur=0.06,
        crt_noise=0.0, crt_glow=0.05, crt_chromatic_aberration=0.0,
    )),
    ("vhs", dict(
        crt_enabled=True, crt_curvature=0.16, crt_corner_radius=0.08,
        crt_vignette=0.32, crt_scanlines=True, crt_scanline_intensity=0.18,
        crt_phosphor_mask=False, crt_blur=0.26, crt_noise=0.045,
        crt_glow=0.08, crt_chromatic_aberration=0.0016,
    )),
    ("no_filter", {"crt_enabled": False}),
)


class Picture:
    def __init__(self, local):
        self.local = local
        self._profile = 0
        self._source = None

    def _apply(self, index):
        app = self.local.app
        options = getattr(self.local.studio, "options", None)
        configure = getattr(app.player, "configure_tv", None)
        if not options or not configure:
            return False
        # Rebase BOTH sets on current options. Even on restore this must never
        # revert an audio device, language, calibration, etc. changed in Studio.
        old = {**options, **_PROFILES[self._profile][1]}
        new = {**options, **_PROFILES[index][1]}
        try:
            crt = app.config.crt
            values = {k: new["crt_" + k] for k in vars(crt)}
            cfg = replace(app.config, crt=replace(crt, **values))
            configure(old, new, cfg, self.local.folder)
        except Exception:
            log.warning("Picture preset unavailable", exc_info=True)
            return False
        self._profile = index
        self._source = options if index else None
        return True

    def sync(self, enabled: bool) -> None:
        # Studio.apply replaces its option dictionary. Its own delta can have
        # no CRT changes, so do not assume it has cleared the temporary shader.
        if self._profile and (not enabled or self._source is not self.local.studio.options):
            if not self._apply(0):
                # Never retry a broken shader/disk every 100 ms.
                self._profile = 0
                self._source = None

    def cycle(self) -> str:
        self.sync(True)
        index = (self._profile + 1) % len(_PROFILES)
        return tr(_PROFILES[index][0] if self._apply(index) else "profile_missing")
