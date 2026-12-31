"""2.16.1: nyomtatás a HA mobilappból – a lap a háttérben tárolva, aláírt címen a telefon böngészőjében nyílik."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import tests.conftest  # noqa: F401

from custom_components.hu_rezsi import panel

JS = Path(__file__).parent.parent / "custom_components" / "hu_rezsi" / "frontend" / "rezsi-panel-fo.js"
LAP = "<!doctype html><html><body><p>Mátrix</p></body></html>"


class Keres(dict):
    def __init__(self, hass, user, szoveg=""):
        super().__init__(hass_user=SimpleNamespace(id=user))
        self.app = {"hass": hass}
        self.content_length = len(szoveg.encode())
        self._szoveg = szoveg

    async def text(self):
        return self._szoveg


def _feltolt(hass, user="U1", szoveg=LAP):
    return asyncio.run(panel.Nyomtatas().post(Keres(hass, user, szoveg)))


def test_feltoltes_es_megnyitas_csak_a_feltoltonek():
    hass = SimpleNamespace(data={})
    v = _feltolt(hass)
    assert v.status == 200
    adat = json.loads(v.body)
    assert adat["url"] == f"/api/hu_rezsi/nyomtatas/{adat['azon']}"
    lap = asyncio.run(panel.NyomtatasLap().get(Keres(hass, "U1"), adat["azon"]))
    assert lap.status == 200 and "print()" in lap.text and lap.text.index("print()") < lap.text.index("</body>")
    assert "default-src 'none'" in lap.headers["Content-Security-Policy"]
    assert asyncio.run(panel.NyomtatasLap().get(Keres(hass, "U2"), adat["azon"])).status == 404
    assert asyncio.run(panel.NyomtatasLap().get(Keres(hass, "U1"), "nincs")).status == 404


def test_nem_html_es_tul_nagy_elutasitva():
    hass = SimpleNamespace(data={})
    assert _feltolt(hass, szoveg="szoveg").status == 400
    assert _feltolt(hass, szoveg="<!doctype html>" + "x" * (panel.NYOMTATAS_MAX + 1)).status == 413


def test_lejart_lap_torlodik(monkeypatch):
    import time

    hass = SimpleNamespace(data={})
    azon = json.loads(_feltolt(hass).body)["azon"]
    monkeypatch.setattr(time, "monotonic", lambda: 1e12)
    assert asyncio.run(panel.NyomtatasLap().get(Keres(hass, "U1"), azon)).status == 404


def test_panel_minden_nyomtatas_egy_helyen_mobilapp_aggal():
    s = JS.read_text(encoding="utf-8")
    assert s.count("contentWindow.print()") == 1 and s.count("this._nyomtatoKeretbe(") >= 4
    assert "window.externalApp || window.webkit?.messageHandlers?.externalBus" in s
    assert 'type: "auth/sign_path"' in s and '"/api/hu_rezsi/nyomtatas"' in s
