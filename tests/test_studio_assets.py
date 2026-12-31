"""The installer must work with a distribution's minimal FFmpeg build."""
import subprocess
from pathlib import Path

import pytest

from nostalgiabox import static_gen


@pytest.mark.parametrize('render', [static_gen.generate_static, static_gen.generate_glitch,
                                    static_gen.generate_color_bars])
def test_assets_when_x264_unavailable(render, tmp_path, monkeypatch):
    calls = []

    def ffmpeg(args, **kwargs):
        calls.append(args.copy())
        if 'libx264' in args:
            raise subprocess.CalledProcessError(8, args, stderr="Unknown encoder 'libx264'")
        assert args[args.index('-c:v') + 1] == 'mpeg4'
        assert '-preset' not in args
        Path(args[-1]).write_bytes(b'rendered')

    monkeypatch.setattr(subprocess, 'run', ffmpeg)
    target = tmp_path / 'effect.mp4'
    assert render(target) == target and target.read_bytes() == b'rendered'
    assert len(calls) == 2
    assert ('-c:a' in calls[-1]) == (render == static_gen.generate_color_bars)


def test_broken_asset_is_not_cached_or_retried_with_another_codec(tmp_path, monkeypatch):
    calls = []

    def ffmpeg(args, **kwargs):
        calls.append(args.copy())
        Path(args[-1]).write_bytes(b'partial')
        raise subprocess.CalledProcessError(1, args, stderr='No space left on device')

    monkeypatch.setattr(subprocess, 'run', ffmpeg)
    target = tmp_path / 'test.mp4'
    target.write_bytes(b'old')
    with pytest.raises(subprocess.CalledProcessError):
        static_gen.generate_static(target)
    assert target.read_bytes() == b'old' and len(calls) == 1
    assert list(tmp_path.iterdir()) == [target]
