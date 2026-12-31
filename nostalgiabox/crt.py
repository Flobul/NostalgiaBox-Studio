"""Generate the CRT picture effect as an mpv GLSL user shader.

Old kids' shows were made for 4:3 tube TVs, so to sell the nostalgia we bend the
picture the way a real CRT did: a gentle barrel "bulge", rounded corners, a soft
vignette toward the edges, and faint scanlines. mpv applies this as a GLSL user
shader on the video plane (the 4:3 image stays pillar-boxed inside the frame).

The shader is written out with the numbers from :class:`~nostalgiabox.config.CrtConfig`
baked in, so it is fully tunable from ``config.yaml`` without editing GLSL. If the
shader ever fails to compile on a given GPU, mpv simply logs it and keeps
playing - the effect is cosmetic and never blocks playback.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from .config import CrtConfig

log = logging.getLogger(__name__)

# mpv/libplacebo user-shader ("hook") template. Hooks the MAIN video plane and
# remaps texture coordinates for the curvature, then masks/rounds/shades.
_SHADER_TEMPLATE = """//!HOOK MAIN
//!BIND HOOKED
//!DESC nostalgiabox CRT (curvature + rounded corners + vignette + scanlines)

// Tunables baked in from config.yaml
#define CURVATURE {curvature:.5f}
#define CORNER_RADIUS {corner_radius:.5f}
#define VIGNETTE {vignette:.5f}
#define SCANLINES {scanlines}
#define SCAN_INTENSITY {scanline_intensity:.5f}
#define NBX_PHOSPHOR {phosphor:.5f}
#define NBX_NOISE {noise:.5f}
#define NBX_BLUR {blur:.5f}
#define NBX_GLOW {glow:.5f}
#define NBX_SHIFT {shift:.5f}

vec4 hook() {{
    vec2 uv = HOOKED_pos;
    vec2 cc = uv - 0.5;
    float dist2 = dot(cc, cc);

    // Barrel distortion: push pixels outward with distance from centre.
    vec2 warped = uv + cc * dist2 * CURVATURE;

    // Rounded-rectangle mask over the (warped) frame, anti-aliased at the edge.
    vec2 p = warped - 0.5;
    vec2 d = abs(p) - (vec2(0.5) - CORNER_RADIUS);
    float outside = length(max(d, vec2(0.0))) - CORNER_RADIUS;
    float aa = 1.5 / max(HOOKED_size.x, HOOKED_size.y);
    float mask = 1.0 - smoothstep(0.0, aa, outside);
    if (mask <= 0.0)
        return vec4(0.0, 0.0, 0.0, 1.0);

    vec4 col = HOOKED_tex(clamp(warped, 0.0, 1.0));

    if (NBX_SHIFT > 0.0) {{
        vec2 shift = vec2(NBX_SHIFT,0.0);
        col.r = HOOKED_tex(clamp(warped+shift,0.0,1.0)).r;
        col.b = HOOKED_tex(clamp(warped-shift,0.0,1.0)).b;
    }}
    if (NBX_BLUR + NBX_GLOW > 0.0) {{
        vec2 px = 1.25 / HOOKED_size;
        vec3 soft = 0.25 * (HOOKED_tex(warped+vec2(px.x,0.0)).rgb +
            HOOKED_tex(warped-vec2(px.x,0.0)).rgb + HOOKED_tex(warped+vec2(0.0,px.y)).rgb +
            HOOKED_tex(warped-vec2(0.0,px.y)).rgb);
        col.rgb = mix(col.rgb,soft,NBX_BLUR) + NBX_GLOW*soft*soft;
    }}
    if (NBX_NOISE > 0.0) {{
        vec3 rnd = fract(vec3(gl_FragCoord.xyx) * vec3(0.1031,0.1030,0.0973));
        rnd += dot(rnd, rnd.yzx + 33.33);
        col.rgb += vec3(NBX_NOISE*(fract((rnd.x+rnd.y)*rnd.z)-0.5));
    }}
    if (NBX_PHOSPHOR > 0.0) {{
        float dotId=mod(floor(gl_FragCoord.x),3.0);
        vec3 stripe=dotId<1.0?vec3(1.0,0.0,0.0):(dotId<2.0?vec3(0.0,1.0,0.0):vec3(0.0,0.0,1.0));
        col.rgb *= mix(vec3(1.0),stripe,NBX_PHOSPHOR);
    }}
    // Vignette: darken toward the edges/corners.
    float vig = clamp(1.0 - VIGNETTE * dist2 * 4.0, 0.0, 1.0);
    col.rgb *= vig;

    // Scanlines: subtle horizontal darkening at the source line pitch.
    if (SCANLINES > 0) {{
        float s = 0.5 + 0.5 * cos(warped.y * HOOKED_size.y * 3.14159265);
        col.rgb *= 1.0 - SCAN_INTENSITY * s;
    }}

    col.rgb *= mask;
    return col;
}}
"""


def render_shader(crt: CrtConfig, effects=None) -> str:
    effects = effects or {}
    return _SHADER_TEMPLATE.format(
        curvature=crt.curvature,
        corner_radius=crt.corner_radius,
        vignette=crt.vignette,
        scanlines=1 if crt.scanlines else 0,
        scanline_intensity=crt.scanline_intensity,
        phosphor=effects["crt_phosphor_intensity"]
        if effects.get("crt_phosphor_mask")
        else 0,
        blur=effects.get("crt_blur", 0),
        glow=effects.get("crt_glow", 0),
        noise=effects.get("crt_noise", 0),
        shift=effects.get("crt_chromatic_aberration", 0),
    )


def default_shader_path() -> Path:
    """A stable, writable location to cache the generated shader."""
    cache_home = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return Path(cache_home) / "nostalgiabox" / "crt.glsl"


def write_shader(crt: CrtConfig, out_path: Path | None = None) -> Path | None:
    """Write the shader for ``crt`` and return its path (or None if disabled)."""
    if not crt.enabled:
        return None
    out_path = out_path or default_shader_path()
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_shader(crt), encoding="utf-8")
        return out_path
    except OSError:
        log.warning("could not write CRT shader; continuing without it", exc_info=True)
        return None


__all__ = ["render_shader", "write_shader", "default_shader_path"]
