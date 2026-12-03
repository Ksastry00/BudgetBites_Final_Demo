"""Render the production shopping template with synthetic data, without API I/O."""
import sys
from pathlib import Path
from types import SimpleNamespace

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.services.kroger_display import ingredient_icon

products = [dict(name=name, upc=str(index), brand="Test listing", size="16 oz",
                 price=3.99, available=True, image_url=None) for index, name in enumerate([
    "Plain whole-milk Greek yogurt with no added sugar",
    "Organic unsweetened plain Greek yogurt family-size tub",
    "Lactose-free plain yogurt with live cultures"])]
environment = Environment(loader=FileSystemLoader(ROOT / "app/templates"), autoescape=select_autoescape())
html = environment.get_template("kroger_shop.html").render(
    request=SimpleNamespace(url=SimpleNamespace(path="/grocery/kroger")),
    user=SimpleNamespace(email="mobile@example.test"), csrf_token="test-fixture-only",
    offline_mode=True, configured=True, connected=True, blocked=False, message=None, last_transfer=None,
    store=dict(name="Synthetic layout test store", address="Charlottesville, VA", modality="PICKUP"),
    locations=[], location_search_done=False, plan=SimpleNamespace(id=1), ingredient_icon=ingredient_icon,
    draft=dict(id="layout-fixture", state="editing", rows=[dict(name="yogurt", quantity=2, unit="cup",
        selection=None, searched=True, candidates=products)]),
    progress=dict(total=1, remaining=1, selected=0, products=0, known_total=0, unknown_prices=0, preview=[], more=0))
sys.stdout.buffer.write(html.encode("utf-8"))
