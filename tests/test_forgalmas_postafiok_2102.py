"""2.10.2 – forgalmas, nem Gmail postafiók (#9): a tartalom szerinti keresés a visszatekintés minden levelét adja, és
mappánként csak a legújabb MAX_LEVEL került sorra – sok hírlevél mellett a néhány napos szolgáltatói számla kimaradt.
Az ismert feladók leveleit külön keresés hozza. Minden adat kitalált."""

from email.message import EmailMessage

import tests.conftest  # noqa: F401 – a csomag mappáját a path-ra teszi
from tests.test_email_felderites import _auto, _pf
from tests.test_email_szamlak import HamisImap
from tests.test_uzemanyag_290 import MA, ketheti_level

from custom_components.hu_rezsi import email_szamlak as es

INBOX_LIST = [b'(\\HasNoChildren) "/" "INBOX"', b'(\\HasNoChildren \\Trash) "/" "Deleted"']
TERKEP = {"dkv-mobility.com": {"dkv"}}


class SimaImap(HamisImap):
    """Nem Gmail szerver: a FROM nélküli (csak SINCE) keresés a mappa minden levelét adja; a szerkezet-lekérés
    (BODYSTRUCTURE) a hírlevelekre melléklet nélküli választ ad."""

    def __init__(self, mappak):
        super().__init__(mappak, INBOX_LIST, gmail=False)

    def uid(self, parancs, *args):
        if parancs == "SEARCH" and "from" not in " ".join(args).lower():
            self.hivasok.append(("uid", parancs, *args))
            return "OK", [b" ".join(self.mappak[self.kivalasztott])]
        if parancs == "FETCH" and "BODYSTRUCTURE" in args[1]:
            return "OK", [b"1 (UID " + args[0] + b' BODYSTRUCTURE ("text" "plain" ("charset" "utf-8") NIL NIL "7bit" 10 1))']
        return super().uid(parancs, *args)


def _hirlevel(i: int) -> bytes:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Message-ID"] = "hirlevel@example.org", "v@example.com", f"Akció {i}", f"<h{i}@x>"
    m["Date"] = "Mon, 07 Dec 2026 10:00:00 +0100"
    m.set_content("x")
    return m.as_bytes()


def _postafiok(hirlevel_db: int) -> SimaImap:
    lev = {b"1": ketheti_level("<a@x>", "20261201", "26/000000001/996", "30.11.2026", "26-111")}
    for i in range(hirlevel_db):
        lev[str(2 + i).encode()] = _hirlevel(i)
    lev[str(2 + hirlevel_db).encode()] = ketheti_level("<b@x>", "20261215", "26/000000002/996", "15.12.2026", "26-222")
    return SimaImap({"INBOX": lev, "Deleted": {}})


def test_forgalmas_postafiokban_a_regebbi_szamla_is_bekerul(tmp_path, monkeypatch):
    monkeypatch.setattr(es, "LEVEL_SZUNET", 0)
    imap = _postafiok(es.MAX_LEVEL + 50)
    dkv = _auto("DKV", "uzemanyag", "dkv", mappa=tmp_path / "DKV", feladok=("dkv-mobility.com",))
    er = es.atnez(_pf(), [], set(), {}, MA, gyar=lambda pf: imap, auto=[dkv], felado_terkep=TERKEP, napok=180)
    assert sorted(m["sorszam"] for m in er.mentett) == ["26/000000001/996", "26/000000002/996"]
    # a hírlevelekből továbbra is csak a legújabb MAX_LEVEL kerül sorra (a régebbiek fejlécét sem kérjük le)
    fejlec = [h for h in imap.hivasok if h[:2] == ("uid", "FETCH") and "HEADER" in h[3]]
    assert len(fejlec) == es.MAX_LEVEL + 1


def test_keresett_uidok_gmailnel_es_ismert_feladok_nelkul_valtozatlan():
    class Egyszeru:
        def uid(self, parancs, *args):
            return "OK", [b" ".join(str(i).encode() for i in range(1, 301))]
    assert es.keresett_uidok(Egyszeru(), ("X",), ["dkv-mobility.com"], 45, MA, True, 200) == [str(i).encode() for i in range(101, 301)]
    assert es.keresett_uidok(Egyszeru(), ("X",), [], 45, MA, False, 200) == [str(i).encode() for i in range(101, 301)]


def test_felderites_forgalmas_postafiokban_is_megtalalja(monkeypatch):
    monkeypatch.setattr(es, "LEVEL_SZUNET", 0)
    monkeypatch.setattr(es, "FELDERITES_MAX", 20)
    jelek = es.felderit(_pf(), MA, TERKEP, gyar=lambda pf: _postafiok(40))
    assert sorted(j.sorszam for j in jelek) == ["26/000000001/996", "26/000000002/996"]
