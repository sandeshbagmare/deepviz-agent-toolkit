"""DASH design tokens (D-013): one colorblind-safe palette, theme colors that pass WCAG, ramps, font.

CVD simulation: Machado, Oliveira and Fernandes (2009), severity 1.0, applied in linear sRGB.
Color distance: CIEDE2000 on CIELAB (D65). Contrast: WCAG 2.x relative luminance ratio.
"""
from __future__ import annotations

import itertools
import math

import numpy as np
import pytest
from deepviz import engines
from deepviz.models import ChartSpec

MACHADO = {
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}
VISIONS = [None, "protan", "deutan", "tritan"]
THEMES = ["light", "dark"]


def _linear(color: str, vision: str | None = None) -> np.ndarray:
    srgb = np.array([int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    return linear if vision is None else np.clip(np.array(MACHADO[vision]) @ linear, 0, 1)


def _ratio(a: str, b: str) -> float:
    weights = np.array([0.2126, 0.7152, 0.0722])
    high, low = sorted([float(_linear(a) @ weights), float(_linear(b) @ weights)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def _lab(color: str, vision: str | None = None) -> tuple[float, float, float]:
    xyz = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750],
                    [0.0193339, 0.1191920, 0.9503041]]) @ _linear(color, vision)
    t = xyz / np.array([0.95047, 1.0, 1.08883])
    f = np.where(t > (6 / 29) ** 3, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def _de2000(first: tuple[float, float, float], second: tuple[float, float, float]) -> float:
    (l1, a1, b1), (l2, a2, b2) = first, second
    mean_c = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(mean_c ** 7 / (mean_c ** 7 + 25 ** 7)))
    a1, a2 = (1 + g) * a1, (1 + g) * a2
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1, h2 = math.degrees(math.atan2(b1, a1)) % 360, math.degrees(math.atan2(b2, a2)) % 360
    dh = 0.0 if c1 * c2 == 0 else (h2 - h1 if abs(h2 - h1) <= 180 else h2 - h1 - 360 if h2 > h1 else h2 - h1 + 360)
    big_dh = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2))
    mean_l, mean_cp = (l1 + l2) / 2, (c1 + c2) / 2
    if c1 * c2 == 0:
        mean_h = h1 + h2
    elif abs(h1 - h2) <= 180:
        mean_h = (h1 + h2) / 2
    else:
        mean_h = (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
    t = (1 - 0.17 * math.cos(math.radians(mean_h - 30)) + 0.24 * math.cos(math.radians(2 * mean_h))
         + 0.32 * math.cos(math.radians(3 * mean_h + 6)) - 0.20 * math.cos(math.radians(4 * mean_h - 63)))
    rotation = -math.sin(math.radians(60 * math.exp(-(((mean_h - 275) / 25) ** 2)))) * 2 * math.sqrt(
        mean_cp ** 7 / (mean_cp ** 7 + 25 ** 7))
    sl = 1 + 0.015 * (mean_l - 50) ** 2 / math.sqrt(20 + (mean_l - 50) ** 2)
    sc, sh = 1 + 0.045 * mean_cp, 1 + 0.015 * mean_cp * t
    return math.sqrt(((l2 - l1) / sl) ** 2 + ((c2 - c1) / sc) ** 2 + (big_dh / sh) ** 2
                     + rotation * ((c2 - c1) / sc) * (big_dh / sh))


def test_palette_keeps_its_first_three_slots() -> None:
    assert engines.PALETTE[:3] == ["#386cb0", "#b85c00", "#2a9d73"]
    assert len(engines.PALETTE) == len(set(engines.PALETTE)) == 6


@pytest.mark.parametrize("vision", VISIONS)
def test_palette_colors_stay_distinct_under_color_vision_deficiency(vision: str | None) -> None:
    labs = {color: _lab(color, vision) for color in engines.PALETTE}
    distance, first, second = min((_de2000(labs[a], labs[b]), a, b) for a, b in itertools.combinations(labs, 2))
    assert distance >= 10, f"{vision or 'normal'}: {first} vs {second} differ by only {distance:.1f} (CIEDE2000)"


@pytest.mark.parametrize("theme", THEMES)
def test_palette_marks_reach_three_to_one_on_the_chart_surface(theme: str) -> None:
    surface = engines.THEMES[theme]["surface"]
    assert {color: round(_ratio(color, surface), 2) for color in engines.PALETTE if _ratio(color, surface) < 3} == {}


@pytest.mark.parametrize("theme", THEMES)
def test_text_and_tick_label_colors_reach_four_and_a_half_to_one(theme: str) -> None:
    tokens = engines.THEMES[theme]
    for role, ground in itertools.product(["text", "muted"], ["surface", "canvas"]):
        assert _ratio(tokens[role], tokens[ground]) >= 4.5, (role, ground)
    assert _ratio(tokens["focus"], tokens["surface"]) >= 3
    ratios = [_ratio(tokens[role], tokens["surface"]) for role in ("grid", "border", "muted")]
    assert 1.1 <= ratios[0] < ratios[1] < ratios[2], "grid lines must stay quieter than borders and labels"


@pytest.mark.parametrize("theme", THEMES)
def test_theme_accessor_returns_copies_of_the_tokens(theme: str) -> None:
    spec = ChartSpec(kind="bar", x="region", y="requests", theme=theme)
    tokens = engines._theme(spec)
    assert {key: tokens[key] for key in engines.THEMES[theme]} == engines.THEMES[theme]
    assert engines._colors(spec) == (tokens["surface"], tokens["text"])
    assert tokens["palette"] == engines.PALETTE and tokens["palette"] is not engines.PALETTE
    assert tokens["font_family"] == engines.FONT_FAMILY
    ramp = tokens["sequential"]
    assert len(ramp) >= 6 and ramp == engines.SEQUENTIAL[len(engines.SEQUENTIAL) - len(ramp):]
    assert _ratio(ramp[0], tokens["surface"]) >= 3, "the lowest cells must not read as empty cells"
    assert min(_de2000(_lab(color), _lab(tokens["surface"])) for color in ramp) >= 25
    assert tokens["diverging"] == engines.DIVERGING[theme] and tokens["diverging"] is not engines.DIVERGING[theme]


@pytest.mark.parametrize("theme", THEMES)
def test_diverging_ramp_keeps_zero_and_both_ends_visible(theme: str) -> None:
    # D-027: dark has a neutral gray midpoint at 1.5:1 or more and RdBu's end hues, lightened to 3:1 or more.
    ramp, surface = engines.DIVERGING[theme], engines.THEMES[theme]["surface"]
    middle = ramp[len(ramp) // 2]
    assert len(ramp) == 9 and min(_ratio(ramp[0], surface), _ratio(ramp[-1], surface)) >= 3
    if theme == "light":
        assert ramp == ["#2166ac", "#4393c3", "#92c5de", "#d1e5f0", "#f7f7f7",
                        "#fddbc7", "#f4a582", "#d6604d", "#b2182b"], "light keeps ColorBrewer RdBu 9"
        return
    assert middle[1:3] == middle[3:5] == middle[5:7] and _ratio(middle, surface) >= 1.5, middle
    for end, rdbu in ((ramp[0], "#2166ac"), (ramp[-1], "#b2182b")):
        (lightness, a, b), (rdbu_lightness, rdbu_a, rdbu_b) = _lab(end), _lab(rdbu)
        turn = abs(math.degrees(math.atan2(b, a)) - math.degrees(math.atan2(rdbu_b, rdbu_a)))
        assert min(turn, 360 - turn) < 3 and lightness > rdbu_lightness, (end, rdbu)


def test_sequential_is_viridis() -> None:
    from matplotlib import colormaps
    from matplotlib.colors import to_hex

    assert engines.SEQUENTIAL == [to_hex(color) for color in colormaps["viridis"](np.linspace(0, 1, 9))]


@pytest.mark.parametrize("vision", VISIONS)
def test_ramps_keep_their_lightness_order_under_color_vision_deficiency(vision: str | None) -> None:
    sequential = [_lab(color, vision)[0] for color in engines.SEQUENTIAL]
    assert all(high - low >= 5 for low, high in itertools.pairwise(sequential)), sequential
    for theme, step in (("light", 5), ("dark", 3)):
        lightness = [_lab(color, vision)[0] for color in engines.DIVERGING[theme]]
        middle = len(lightness) // 2
        distance = [abs(value - lightness[middle]) for value in lightness]
        assert all(far - near >= step for near, far in itertools.pairwise(distance[middle:])), (theme, lightness)
        assert all(far - near >= step for near, far in itertools.pairwise(distance[middle::-1])), (theme, lightness)
        assert _lab(engines.DIVERGING[theme][0])[2] < 0 < _lab(engines.DIVERGING[theme][-1])[1], "blue below, red above"


def test_font_family_is_a_plain_css_stack() -> None:
    assert engines.FONT_FAMILY.endswith(", sans-serif")
    assert not set(engines.FONT_FAMILY) & set("<>;{}\\&")
