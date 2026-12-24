"""Outlook OAuth2 (2.8.2): Microsoft eszközkódos bejelentkezés, tokenfrissítés, XOAUTH2 IMAP-belépés, a token védelme
(mentés, diagnosztika, újratöltés-lenyomat). Hálózat nélkül, hamis válaszokkal; az azonosítók kitaláltak."""

import asyncio
import imaplib
import io
import json
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
import email_szamlak as es
import mentes
import outlook_oauth as oauth

UGYFEL = "11111111-2222-3333-4444-555555555555"


class Valasz:
    def __init__(self, adat):
        self._b = json.dumps(adat).encode()

    def read(self, n=-1):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _nyito(monkeypatch, valaszok, kuldott=None):
    """build_opener helyett: a soron következő választ adja (dict → 200, (kód, dict) → HTTPError)."""
    sor = list(valaszok)

    class Nyito:
        def open(self, req, timeout=None):
            if kuldott is not None:
                kuldott.append((req.full_url, req.data.decode()))
            v = sor.pop(0)
            if isinstance(v, tuple):
                kod, adat = v
                raise HTTPError(req.full_url, kod, "x", {}, io.BytesIO(json.dumps(adat).encode()))
            if isinstance(v, Exception):
                raise v
            return Valasz(v)

    monkeypatch.setattr(oauth, "build_opener", lambda *a: Nyito())


# --------------------------------------------------------------------------------------------- outlook_oauth


def test_start_ervenytelen_ugyfelazonosito():
    with pytest.raises(oauth.OAuthError, match="oauth_client"):
        oauth.start("nem-uuid")


def test_start_es_poll_sikeres(monkeypatch):
    kuldott = []
    _nyito(monkeypatch, [
        {"device_code": "DC", "user_code": "ABCD-EFGH", "expires_in": 900, "interval": 1},
        {"access_token": "AT", "refresh_token": "RT"},
    ], kuldott)
    kod = oauth.start(" " + UGYFEL.upper() + " ")
    assert kod.client_id == UGYFEL and kod.user_code == "ABCD-EFGH" and kod.interval == 5  # legalább 5 mp
    assert kuldott[0][0].endswith("/consumers/oauth2/v2.0/devicecode") and "IMAP.AccessAsUser.All" in kuldott[0][1]
    kod.next_poll = 0
    t = oauth.poll(kod)
    assert (t.access, t.refresh) == ("AT", "RT")
    assert "AT" not in repr(t) and "RT" not in repr(t) and "DC" not in repr(kod)


def test_poll_varakozas_lassitas_lejarat(monkeypatch):
    kod = oauth.DeviceCode(UGYFEL, "DC", "UC", expires_at=10**12, interval=5, next_poll=10**12)
    with pytest.raises(oauth.OAuthError, match="oauth_pending"):
        oauth.poll(kod)  # túl korán: hálózat nélkül vár
    kod.next_poll = 0
    _nyito(monkeypatch, [(400, {"error": "slow_down"})])
    with pytest.raises(oauth.OAuthError, match="oauth_slow_down"):
        oauth.poll(kod)
    assert kod.interval == 10
    kod.expires_at = 0
    with pytest.raises(oauth.OAuthError, match="oauth_expired"):
        oauth.poll(kod)


@pytest.mark.parametrize("hiba,kod", [
    ("authorization_pending", "oauth_pending"), ("authorization_declined", "oauth_declined"),
    ("invalid_grant", "oauth_reauth"), ("invalid_client", "oauth_client"), ("valami_uj", "oauth_failed"),
])
def test_hibakodok_lekepezese(monkeypatch, hiba, kod):
    _nyito(monkeypatch, [(400, {"error": hiba, "error_description": "SZEMELYES SZOVEG"})])
    with pytest.raises(oauth.OAuthError) as e:
        oauth.refresh(UGYFEL, "RT")
    assert str(e.value) == kod and "SZEMELYES" not in str(e.value)


def test_kapcsolati_hibak(monkeypatch):
    _nyito(monkeypatch, [(503, {}), (429, {}), OSError("nincs net")])
    for _ in range(3):
        with pytest.raises(oauth.OAuthError, match="oauth_connection"):
            oauth.refresh(UGYFEL, "RT")


def test_refresh_megtartja_a_regi_tokent_ha_nincs_uj(monkeypatch):
    _nyito(monkeypatch, [{"access_token": "AT2"}, {"access_token": "AT3", "refresh_token": "RT3"}])
    assert oauth.refresh(UGYFEL, "RT").refresh == "RT"
    assert oauth.refresh(UGYFEL, "RT").refresh == "RT3"


def test_xoauth2_valasz_es_tiltott_karakterek():
    r = oauth.xoauth2("valaki@outlook.hu", "TOKEN")
    assert r(b"") == b"user=valaki@outlook.hu\x01auth=Bearer TOKEN\x01\x01"
    assert r(b"hiba") == b""  # második kihívásra üres válasz (a szerver hibát ad vissza)
    with pytest.raises(ValueError):
        oauth.xoauth2("a@b.hu\r\nX", "T")


# --------------------------------------------------------------------------------------------- IMAP-belépés


class OAuthImap:
    def __init__(self, ok=True):
        self.ok, self.hivasok, self.kilepett = ok, [], False

    def authenticate(self, mech, valaszolo):
        self.hivasok.append((mech, valaszolo(b"")))
        if not self.ok:
            raise imaplib.IMAP4.error(b"AUTHENTICATE failed. SZEMELYES")
        return "OK", [b"ok"]

    def login(self, *a):
        raise AssertionError("OAuth2-nél nincs jelszavas login")

    def logout(self):
        self.kilepett = True


def _opf(**kw):
    pf = es.Postafiok("PF", "Outlook", "valaki@outlook.hu", "", szerver=oauth.IMAP_HOST, port=993, ssl=True)
    pf.oauth_token = "AT"
    for k, v in kw.items():
        setattr(pf, k, v)
    return pf


def test_kapcsolodik_xoauth2_jelszo_nelkul():
    imap = OAuthImap()
    assert es.kapcsolodik(_opf(), gyar=lambda pf: imap) is imap
    assert imap.hivasok == [("XOAUTH2", b"user=valaki@outlook.hu\x01auth=Bearer AT\x01\x01")]


def test_kapcsolodik_token_csak_microsoft_szerverre():
    for kw in ({"szerver": "imap.gonosz.hu"}, {"port": 143}, {"ssl": False}):
        with pytest.raises(es.HitelesitesiHiba):
            es.kapcsolodik(_opf(**kw), gyar=lambda pf: pytest.fail("nem kapcsolódhat"))


def test_kapcsolodik_sikertelen_oauth_nem_szivarogtat():
    imap = OAuthImap(ok=False)
    with pytest.raises(es.HitelesitesiHiba) as e:
        es.kapcsolodik(_opf(), gyar=lambda pf: imap)
    assert "SZEMELYES" not in str(e.value) and imap.kilepett


def test_outlook_levelezo_oauth2_jelzessel():
    lv = es.levelezo("valaki@hotmail.com")
    assert lv["kulcs"] == "outlook" and lv["oauth2"] and lv["szerver"] == oauth.IMAP_HOST


# --------------------------------------------------------------------------------------------- token védelme


def test_mentesbe_nem_kerul_a_refresh_token():
    alar = [{"subentry_type": "postafiok", "title": "Outlook",
             "data": {"email_cim": "valaki@outlook.hu", "oauth_client_id": UGYFEL, "oauth_refresh_token": "RT"}},
            {"subentry_type": "postafiok", "title": "Gmail", "data": {"email_cim": "x@gmail.com", "jelszo": "j"}}]
    tiszta = mentes.titkok_nelkul(alar)
    assert "oauth_refresh_token" not in tiszta[0]["data"] and tiszta[0]["data"]["oauth_client_id"] == UGYFEL
    assert mentes.jelszo_nelkuli_postafiokok(alar) == []
    assert mentes.jelszo_nelkuli_postafiokok(tiszta) == ["Outlook", "Gmail"]


def test_diagnosztika_kitakarja_a_tokent():
    from custom_components.hu_rezsi.diagnostics import REDACT
    assert "oauth_refresh_token" in REDACT


def test_lenyomat_nem_valtozik_tokencserekor():
    from custom_components.hu_rezsi import _lenyomat

    def entry(rt):
        sub = SimpleNamespace(subentry_type="postafiok", title="O", data={"email_cim": "a@outlook.hu", "oauth_refresh_token": rt})
        return SimpleNamespace(title="Otthon", data={}, subentries={"S": sub})

    assert _lenyomat(entry("RT1")) == _lenyomat(entry("RT2"))


# --------------------------------------------------------------------------------------------- aktualis_postafiok


class HamisHass:
    def __init__(self):
        self.data = {}
        self.frissitesek = []
        self.config_entries = SimpleNamespace(async_update_subentry=self._frissit)
        self.entry = None

    def _frissit(self, entry, sub, data):
        self.frissitesek.append(data)
        entry.subentries[sub.subentry_id] = SimpleNamespace(**{**vars(sub), "data": data})

    async def async_add_executor_job(self, f, *a):
        return f(*a)


def _oentry(**adat):
    data = {"email_cim": "valaki@outlook.hu", "jelszo": "", "imap_szerver": oauth.IMAP_HOST, "imap_port": 993,
            "imap_ssl": True, "oauth_client_id": UGYFEL, "oauth_refresh_token": "RT", **adat}
    sub = SimpleNamespace(subentry_id="S", subentry_type="postafiok", title="Outlook", data=data)
    return SimpleNamespace(entry_id="E", subentries={"S": sub}), sub


def test_aktualis_postafiok_friss_token_es_forgatas(monkeypatch):
    from custom_components.hu_rezsi import email_ha
    hass = HamisHass()
    entry, sub = _oentry()
    monkeypatch.setattr(email_ha.oauth, "refresh", lambda cid, rt: email_ha.oauth.Tokens("AT", "RT2"))
    pf = asyncio.run(email_ha.aktualis_postafiok(hass, entry, "S", sub))
    assert pf.oauth_token == "AT" and pf.szerver == oauth.IMAP_HOST
    assert hass.frissitesek[0]["oauth_refresh_token"] == "RT2"  # az új refresh tokent elmenti


def test_aktualis_postafiok_jelszavas_fiok_valtozatlan():
    from custom_components.hu_rezsi import email_ha
    sub = SimpleNamespace(subentry_id="S", title="Gmail", data={"email_cim": "x@gmail.com", "jelszo": "j", "imap_szerver": "imap.gmail.com"})
    pf = asyncio.run(email_ha.aktualis_postafiok(HamisHass(), SimpleNamespace(entry_id="E", subentries={"S": sub}), "S", sub))
    assert pf.jelszo == "j" and not pf.oauth_token


def test_aktualis_postafiok_hibak(monkeypatch):
    from custom_components.hu_rezsi import email_ha
    from custom_components.hu_rezsi import email_szamlak as pes
    hass = HamisHass()
    entry, sub = _oentry(imap_szerver="imap.gonosz.hu")
    with pytest.raises(pes.HitelesitesiHiba):
        asyncio.run(email_ha.aktualis_postafiok(hass, entry, "S", sub))

    def hiba(kod):
        def f(cid, rt):
            raise email_ha.oauth.OAuthError(kod)
        return f

    entry, sub = _oentry()
    monkeypatch.setattr(email_ha.oauth, "refresh", hiba("oauth_connection"))
    with pytest.raises(pes.KapcsolatiHiba):
        asyncio.run(email_ha.aktualis_postafiok(hass, entry, "S", sub))
    monkeypatch.setattr(email_ha.oauth, "refresh", hiba("oauth_reauth"))
    with pytest.raises(pes.HitelesitesiHiba):
        asyncio.run(email_ha.aktualis_postafiok(hass, entry, "S", sub))
    assert hass.frissitesek == []
