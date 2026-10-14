"""The SHAB parser, against notices recorded from the live register.

This parser is the only officer source the tool has, so its failure modes are
asymmetric. Missing a person costs a prospect. Inventing one, or naming an
officer who has left, puts a wrong human in a drafted email with the federal
register cited as the authority. The tests below weight accordingly: the
false-positive cases are asserted individually, recall is asserted in bulk.

Every string here is real text from the corpus in fixtures, not invented.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from arpenteur.sources import shab

FIXTURE = Path(__file__).parent / "fixtures" / "shab_publications.json"


@pytest.fixture(scope="module")
def corpus() -> list[dict]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def parse(company: dict) -> list[shab.Officer]:
    return shab.from_publications(
        [{"message": p["message"], "sogcDate": p["sogcDate"]} for p in company["sogcPub"]]
    )


# --- the traps ---------------------------------------------------------------


def test_communication_clause_yields_no_people() -> None:
    """The trap that shaped the design.

    "Communication aux associés: par lettre, téléfax ou email" is a role label
    followed by a delivery method. It appeared 42 times against 92 real name
    clauses in the corpus, so keying on the label alone would have made a
    third of the output fictional.
    """
    notice = (
        "Organe de publication: Feuille officielle suisse du Commerce. "
        "Communication aux associés: par lettre, téléfax ou email."
    )
    assert shab.officers(notice) == []


def test_struck_off_officers_are_not_recorded() -> None:
    """"Personnes radiées" lists people who have left the company.

    Recording them is worse than missing them: it would name the wrong person
    to approach and cite the register as the source.
    """
    notice = (
        "Personnes radiées: Hautechamp Arbenit, gérant, signature collective à deux."
    )
    assert shab.officers(notice) == []


def test_departing_officer_is_not_recorded_as_current() -> None:
    """A notice names both the arrivals and the departure, in the same prose.

    Real text. Marfort Carlos "n'est plus associé ni gérant" while Sapinfort and
    Beaufort are current. Before this was handled the parser recorded him as a
    sitting associé, which is the worst failure available here: a drafted email
    addressed to someone who left, citing the federal register as authority.
    """
    notice = (
        "Associés: Sapinfort Sabine, de Genève, à Satigny, pour 6 parts de "
        "CHF 1'000 et Beaufort Gilbert pour 6 parts de CHF 1'000. "
        "Marfort Carlos n'est plus associé ni gérant; ses pouvoirs sont radiés."
    )
    names = {o.full_name for o in shab.officers(notice)}
    assert names == {"Sapinfort Sabine", "Beaufort Gilbert"}


def test_a_later_departure_overrides_an_earlier_appointment() -> None:
    """Merging across notices has to respect the mutation order.

    The 2021 notice appoints; the 2022 notice removes. Walking newest first
    and accumulating departures suppresses the stale appointment.
    """
    appointed = {
        "sogcDate": "2021-06-15",
        "message": "Associé: Rochefort Andriy, de Versoix, à Versoix, pour 200 parts de CHF 100.",
    }
    removed = {
        "sogcDate": "2022-01-07",
        "message": "Rochefort Andriy n'est plus associé, ses 200 parts ont été cédées.",
    }
    assert shab.from_publications([appointed, removed]) == []


def test_role_change_stated_without_a_label() -> None:
    """The register records role changes as prose, not as a labelled clause.

    11 of 139 notices used this form. Missing it lost officers who had been
    removed and reinstated in adjacent notices, which is the common shape of
    a role change.
    """
    assert [(o.full_name, o.role) for o in shab.officers(
        "au gérant Rochefort Andriy maintenant associé pour 100 parts de CHF 100"
    )] == [("Rochefort Andriy", "associé")]
    # The copula must not end up inside the name.
    assert [o.full_name for o in shab.officers(
        "Laccourt Sarina est maintenant associée"
    )] == ["Laccourt Sarina"]
    # A company reinstated as shareholder is still not a person.
    assert shab.officers(
        "Business Innovation Group SA ( CHE-113.588.997 ) est maintenant associée"
    ) == []


def test_reinstatement_cancels_a_departure_in_the_same_notice() -> None:
    """A role change removes and re-adds the same person in one notice.

    Treating the removal alone would drop a sitting officer.
    """
    notice = (
        "Dupont Marie n'est plus gérante. "
        "Dupont Marie est maintenant associée pour 50 parts de CHF 100."
    )
    assert [o.full_name for o in shab.officers(notice)] == ["Dupont Marie"]


def test_upstream_mojibake_is_repaired() -> None:
    """Some archived notices arrive with double-encoded accents.

    Corruption is partial: "AdminTech SÃ rl" carries a broken byte beside a
    correct one, so a blanket latin-1 round trip raises on the valid half.
    Repair is per known sequence for that reason.
    """
    assert "Sàrl" in shab.plain_text("<FT>AdminTech SÃ rl</FT>")
    assert "société" in shab.plain_text("sociÃ©tÃ©")
    # A clean string must pass through untouched.
    assert shab.repair_encoding("Société Sàrl à Genève") == "Société Sàrl à Genève"


def test_a_company_shareholder_is_not_a_person() -> None:
    """A legal entity can hold shares; `person` is for humans.

    Real notice text: a Sàrl holding 100 parts alongside a human gérant. The
    human must survive, the company must not.
    """
    notice = (
        "Personnes inscrites: SiBois Sàrl ( CHE-363.257.204 ), associée, "
        "100 parts de CHF 100; Hautechamp Arbenit, gérant, signature collective à deux."
    )
    names = {o.full_name for o in shab.officers(notice)}
    assert "Hautechamp Arbenit" in names
    assert not any("Sàrl" in n for n in names)


# --- the grammar -------------------------------------------------------------


def test_compound_role_is_not_truncated_to_its_prefix() -> None:
    """Regex alternation is first-match-wins.

    Listing "associé" before "associé-gérant" matches the shorter form and
    strands "-gérant:", losing the role. This asserts the ordering holds.
    """
    notice = (
        "Associé-gérant: Beaupré Christian, de France, à Genève, pour 200 parts "
        "de CHF 100, avec signature individuelle."
    )
    officer = shab.officers(notice)[0]
    assert officer.full_name == "Beaupré Christian"
    assert officer.role == "associé-gérant"
    assert officer.signature == "individuelle"
    assert officer.origin == "France"
    assert officer.domicile == "Genève"


def test_plural_and_gendered_labels_reduce_to_one_role() -> None:
    """The register writes six surface forms for one role.

    Keeping them apart would fragment every later count and filter.
    """
    for label in ("Gérant", "Gérants", "gérante", "Nouveaux gérants", "Nouveau gérant"):
        assert shab.normalise_role(label) == "gérant"
    assert shab.normalise_role("Associées-gérantes") == "associé-gérant"


def test_several_people_in_one_clause() -> None:
    notice = (
        "Nouveaux gérants: Pierremont Dimitri Marcourt Gérard, de France, à "
        "Saint-Laurent-de-Mure, FRA et Pierrefort Patissier Léa, de France, à Mions, FRA."
    )
    names = {o.full_name for o in shab.officers(notice)}
    assert "Pierremont Dimitri Marcourt Gérard" in names
    assert "Pierrefort Patissier Léa" in names


def test_clause_signature_applies_to_everyone_in_it() -> None:
    """"tous deux avec signature individuelle" is written once for the pair."""
    notice = (
        "Nouveaux gérants: l'associé Lacval Marval Pedro Jorge, président, "
        "et Sapinchamp Rosa, d'Italie, à Vernier, tous deux avec signature individuelle."
    )
    found = shab.officers(notice)
    assert len(found) == 2
    assert all(o.signature == "individuelle" for o in found)


def test_de_et_a_sets_origin_and_domicile_together() -> None:
    notice = "Associé-gérant: Rochebrun Hugo Emilio, de et à Genève, président."
    officer = shab.officers(notice)[0]
    assert officer.origin == "Genève"
    assert officer.domicile == "Genève"


def test_html_is_stripped_and_entities_unescaped() -> None:
    assert "<FT>" not in shab.plain_text('<FT TYPE="N">Associé</FT>')
    assert shab.plain_text("Soci&eacute;t&eacute;") == "Société"


# --- deduplication -----------------------------------------------------------


def test_a_person_holding_two_roles_is_two_rows() -> None:
    """Associé and gérant are different facts about the same human.

    Both matter when deciding whom to approach, so the key is (name, role).
    """
    notice = (
        "Associé: Neuvechamp Aurélien, de France, à Brenthonne, FRA, pour 20 parts "
        "de CHF 1'000. Gérants: l'associé Neuvechamp Aurélien, président, et "
        "Lacbrun Marc, de Plan-les-Ouates, à Lancy, tous deux avec signature individuelle."
    )
    roles = {(o.full_name, o.role) for o in shab.officers(notice)}
    assert ("Neuvechamp Aurélien", "associé") in roles
    assert ("Neuvechamp Aurélien", "gérant") in roles


def test_accent_variants_fold_to_one_person() -> None:
    assert shab.fold("Beaupré Christian") == shab.fold("BEAUPRE CHRISTIAN")


def test_newest_notice_wins_across_publications() -> None:
    """Officers change. The most recent statement is the current one."""
    old = {
        "sogcDate": "2019-01-01",
        "message": "Gérant: Ancien Pierre, de Genève, à Genève, avec signature collective à deux.",
    }
    new = {
        "sogcDate": "2026-01-01",
        "message": "Gérant: Ancien Pierre, de Genève, à Genève, avec signature individuelle.",
    }
    merged = shab.from_publications([old, new])
    assert [o.signature for o in merged] == ["individuelle"]


# --- the corpus as a whole ---------------------------------------------------


def test_corpus_yields_officers_without_junk(corpus: list[dict]) -> None:
    """Bulk recall and precision over 120 recorded notices.

    Roughly half the companies have a notice naming someone; the rest are
    address or capital changes that genuinely name nobody, which is why the
    bar is not higher.
    """
    officers = [o for company in corpus for o in parse(company)]
    assert len(officers) >= 50

    with_people = sum(1 for company in corpus if parse(company))
    assert with_people >= len(corpus) // 3

    for officer in officers:
        assert len(officer.full_name.split()) >= 2
        assert not any(ch.isdigit() for ch in officer.full_name)
        assert not shab.LEGAL_ENTITY.search(officer.full_name)
        assert officer.role


def test_every_role_is_in_the_known_vocabulary(corpus: list[dict]) -> None:
    """A role outside this set means the register used wording we have not seen.

    Worth failing on: it is the signal to go and read the new notice, rather
    than let an unrecognised role reach the database silently.
    """
    known = {
        "associé", "gérant", "associé-gérant", "administrateur", "liquidateur",
        "président", "directeur", "secrétaire", "réviseur", "personne inscrite",
    }
    seen = {o.role for company in corpus for o in parse(company)}
    assert seen <= known, f"unrecognised roles: {seen - known}"


# --- places are not people ----------------------------------------------------
#
# Both of these were found while building party resolution on top of this
# parser, which is the point at which a wrong officer stops being a cosmetic
# error: a relationship graph is only as good as the edges under it, and both
# of these produced edges that looked exactly like the valuable kind.


def test_a_domicile_is_not_a_second_officer() -> None:
    """`Carouge GE` is a capitalised run of two words, like any surname and
    first name. Read as a person it accumulated across the survey onto
    twenty-three boards: the shape of a well-connected director, and it would
    have been the most valuable node in the graph."""
    found = shab.officers(
        "Associée-gérante: Pierrecourt Arzu, de Turquie, à Carouge GE, "
        "pour 20 parts de CHF 1'000, avec signature individuelle."
    )
    assert [o.full_name for o in found] == ["Pierrecourt Arzu"]
    assert found[0].origin == "Turquie" and found[0].domicile == "Carouge GE"


def test_a_country_with_an_elided_article_is_an_origin() -> None:
    """Half the countries take one: d'Ethiopie, d'Arabie Saoudite, d'Italie.
    Unmatched as an origin, the country was read as a person's name."""
    found = shab.officers(
        "Gérant: Neuvecourt Abdulaziz Fahad, d'Arabie Saoudite, à Jeddah, "
        "avec signature individuelle."
    )
    assert [o.full_name for o in found] == ["Neuvecourt Abdulaziz Fahad"]
    assert found[0].origin == "Arabie Saoudite" and found[0].domicile == "Jeddah"


def test_a_place_belongs_to_the_person_it_follows() -> None:
    """The register introduces someone once and then refers to them without
    repeating their place. Reading a fixed window past a name gave the first
    man the second man's origin and domicile, and identity resolution keyed on
    those would split one person in two or merge two into one."""
    found = shab.officers(
        "Gérants: l'associé Clairfort Christian, président et Neuvefort "
        "Christophe, d'Onsernone, à Thônex, tous deux avec signature "
        "individuelle."
    )
    by_name = {o.full_name: o for o in found}
    assert by_name["Clairfort Christian"].domicile is None
    assert by_name["Neuvefort Christophe"].domicile == "Thônex"


def test_a_domicile_ends_before_the_signature() -> None:
    """Written without a comma: "à Carouge GE avec signature individuelle"."""
    found = shab.officers(
        "Gérant: Lacfort Farid, de Genève, à Carouge GE avec signature individuelle."
    )
    assert found[0].domicile == "Carouge GE"


# --- the parser's own traps ----------------------------------------------------


def _one(message: str) -> list[shab.Officer]:
    return shab.from_publications([{"message": message, "sogcDate": "2026-08-11"}])


def test_a_departure_is_read_only_from_a_capitalised_name() -> None:
    """Case-insensitive matching let "la société n'est plus" read as a person
    called "la société" leaving."""
    found = _one("Nouveau gérant: Dupont Jean, de Genève, avec signature individuelle; "
                 "la société n'est plus soumise à révision.")
    assert [o.full_name for o in found] == ["Dupont Jean"]
    assert found[0].left_on is None


def test_a_particle_stays_part_of_the_name() -> None:
    (officer,) = _one("Nouveau gérant: de Rham Pierre, de Lausanne, avec signature individuelle.")
    assert officer.full_name == "de Rham Pierre"


def test_a_vice_president_is_not_a_president() -> None:
    (officer,) = _one("Vice-présidente: Martin Anne, de Berne, avec signature collective à deux.")
    assert officer.role == "vice-président"


def test_the_feminine_labels_are_read() -> None:
    found = _one("Directrice: Hautefort Claire, de Sion; liquidatrice: Clairpré Eva, de Nyon.")
    assert {o.full_name: o.role for o in found} == {"Hautefort Claire": "directeur",
                                                     "Clairpré Eva": "liquidateur"}
