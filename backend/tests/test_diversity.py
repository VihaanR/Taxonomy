from __future__ import annotations

import math

import pytest

from pipeline.diversity import chao1, observed_richness, pielou, shannon, simpson


def test_hand_computed_metrics():
    abundances = [4, 2, 2, 1]
    total = 9
    expected_shannon = -(
        (4 / total) * math.log(4 / total)
        + 2 * (2 / total) * math.log(2 / total)
        + (1 / total) * math.log(1 / total)
    )

    assert observed_richness(abundances) == 4
    assert shannon(abundances) == pytest.approx(expected_shannon)
    assert simpson(abundances) == pytest.approx(56 / 81)
    assert chao1(abundances) == pytest.approx(4.0)  # 4 + 1*0 / (2 * 3)
    assert pielou(abundances, expected_shannon) == pytest.approx(expected_shannon / math.log(4))


def test_chao1_bias_corrected_when_no_doubletons():
    # S=3, F1=2, F2=0 -> 3 + 2*1/(2*1) = 4.0
    assert chao1([3, 1, 1]) == pytest.approx(4.0)


def test_single_otu_case():
    assert chao1([5]) == pytest.approx(1.0)
    assert shannon([5]) == 0.0
    assert simpson([5]) == 0.0
    assert pielou([5], 0.0) is None


def test_empty_input():
    assert observed_richness([]) == 0
    assert shannon([]) == 0.0
    assert simpson([]) == 0.0
    assert chao1([]) == 0.0
    assert pielou([], 0.0) is None


def test_chao1_bias_corrected_with_doubletons():
    # S=4, F1=3, F2=1 -> 4 + 3*2/(2*2) = 5.5
    assert chao1([1, 1, 1, 2]) == pytest.approx(5.5)
