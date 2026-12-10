"""The version rules, with the file names of the PPGNano cases in `guides/pdf_extraction/versions.md`."""
import pytest

from core.corpus.versions import Candidate, choose, name_signal


@pytest.mark.parametrize(("name", "signal"), [
    ("Tese_IsabelRoggia_parcial.pdf", "partial"),
    ("Dissertacao_PatriciaFerreiraSchopf_VersaoParcial.pdf", "partial"),
    ("TESE_Katianne_incompleta.pdf", "partial"),
    ("ramosdarcieli_ppgnano_vp.pdf", "partial"),
    ("pamelavezzosi_ppgnano_vi.pdf", "full"),
    ("danieldruzian_ppgnano_via (1).pdf", "full"),
    ("Tese_ThiagoDurandMussoi_Completa.pdf", "full"),
    ("Dissertação FINAL sem ass.pdf", "full"),
    ("Dissertacao_MarianaFernandesRibeiro_SemAssinaturas.pdf", "full"),
    ("Tese_JosianeFontouradosAnjos_TEDE.pdf", "neutral"),
    ("Dissertacao_Vinicius.pdf", "neutral"),
])
def test_name_signal(name, signal):
    assert name_signal(name) == signal


def test_one_non_partial_file_is_chosen_over_a_partial():
    choice = choose([Candidate(1, "Tese_X.pdf", "on_disk", 2, 300_000),
                     Candidate(2, "Tese_X_VersaoParcial.pdf", "on_disk", 2, 200_000)])
    assert (choice.file_id, choice.reason, choice.text_status, choice.needs_review) == (
        1, "only_non_partial", "full", False)


def test_two_non_partial_files_keep_the_most_complete():
    """Record 1217: `_TEDE.pdf` 41 pages against `_SemAssinaturas.pdf` 59."""
    choice = choose([Candidate(1, "Dissertacao_JulianoIbaldo_TEDE.pdf", "on_disk", 2, 90_000),
                     Candidate(2, "Dissertacao_JulianoMartinuzziIbaldo_SemAssinaturas.pdf", "on_disk", 2, 130_000)])
    assert (choice.file_id, choice.reason, choice.needs_review) == (2, "most_complete_non_partial", False)


def test_sections_found_outweigh_text_size():
    choice = choose([Candidate(1, "a.pdf", "on_disk", 1, 500_000), Candidate(2, "b.pdf", "on_disk", 2, 100_000)])
    assert choice.file_id == 2
    assert choice.needs_review


def test_partial_only_when_the_full_version_is_embargoed():
    choice = choose([Candidate(1, "pamelavezzosi_ppgnano_vi.pdf", "embargoed"),
                     Candidate(2, "pamelavezzosi_ppgnano_vp.pdf", "on_disk", 2, 80_000)])
    assert (choice.file_id, choice.reason, choice.text_status) == (2, "partial_only_full_embargoed", "partial_only")


def test_partial_only_when_tede_holds_only_a_partial():
    choice = choose([Candidate(1, "Tese_walterpaixao_ppgnano_vp.pdf", "on_disk", 2, 300_000)])
    assert (choice.reason, choice.text_status) == ("partial_only", "partial_only")


def test_a_larger_partial_never_sends_the_choice_to_review():
    choice = choose([Candidate(1, "x.pdf", "on_disk", 2, 100_000),
                     Candidate(2, "x_parcial.pdf", "on_disk", 2, 200_000)])
    assert not choice.needs_review


def test_no_readable_pdf():
    choice = choose([Candidate(1, "x.pdf", "embargoed"), Candidate(2, "y.pdf", "missing")])
    assert (choice.file_id, choice.reason, choice.text_status) == (None, "no_readable_pdf", "none")
