"""Dusk-to-dawn night hours by latitude and month (v2.3.0)."""
import pytest

from street_lighting_calculator import PRELIMINARY_LABEL, dimming_preset, night_hours
from street_lighting_calculator.__main__ import main


def hours(r):
    return [m["night_hours"] for m in r["months"]]


def test_equator_is_about_12_hours_all_year():
    r = night_hours(0)
    assert all(11.8 < h < 12.0 for h in hours(r))   # sunset threshold -0.833 deg shortens the day-to-night split
    assert r["annual_mean_night_hours"] == pytest.approx(11.884, abs=0.01)


def test_northern_seasons_and_symmetry():
    n = night_hours(40)
    assert n["longest_month"]["name"] == "Dec" and n["shortest_month"]["name"] == "Jun"
    assert hours(n)[11] == pytest.approx(14.66, abs=0.05)
    assert hours(n)[5] == pytest.approx(9.0, abs=0.05)
    s = night_hours(-40)
    assert s["longest_month"]["name"] == "Jun"
    assert hours(s)[5] == pytest.approx(hours(n)[11], abs=0.2)


def test_threshold_order_and_selected_month():
    a, b, c = (night_hours(35, t)["annual_mean_night_hours"] for t in ("sunset", "civil", "nautical"))
    assert a > b > c  # lower sun threshold = later switch-on = shorter night
    r = night_hours(35, "civil", 6)
    assert r["selected_month"]["name"] == "Jun"
    assert r["suggested_dimming_night_hours"] == pytest.approx(r["selected_month"]["night_hours"], abs=0.006)
    assert night_hours(35)["suggested_dimming_night_hours"] == pytest.approx(night_hours(35)["annual_mean_night_hours"], abs=0.006)


def test_high_latitude_extremes_are_clamped():
    r = night_hours(66, "nautical")
    assert all(0.0 <= h <= 24.0 for h in hours(r))
    assert 0.0 in hours(r)


def test_feeds_dimming_preset():
    h = night_hours(40, month=12)["suggested_dimming_night_hours"]
    plan = dimming_preset("midnight_50", h)
    assert isinstance(plan, dict) and plan


def test_validation():
    for bad in (70, -67, "x", None):
        with pytest.raises(ValueError):
            night_hours(bad)
    with pytest.raises(ValueError):
        night_hours(10, "moonlight")
    for bad in (0, 13, 1.5, True):
        with pytest.raises(ValueError):
            night_hours(10, month=bad)


def test_links_label_and_no_prices():
    r = night_hours(25)
    assert r["preliminary_note"] == PRELIMINARY_LABEL
    urls = [m["url"] for m in r["matching_product_categories"]] + [g["url"] for g in r["engineering_guides"]]
    assert urls and all(u.startswith(("https://solartodo.com/", "https://mall.solartodo.com/")) for u in urls)
    assert "price" not in str(r).lower().replace("no prices", "")


def test_cli(capsys):
    assert main(["nighthours", "--latitude", "30", "--month", "12"]) == 0
    assert '"mode": "night_hours"' in capsys.readouterr().out
    assert main(["nighthours", "--latitude", "80"]) != 0
