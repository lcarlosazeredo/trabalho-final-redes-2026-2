"""Testes das metricas (bonus B4) e dos detectores de perda.  Rode com:  python3 -m pytest -q"""

import numpy as np

from ig_metrics import (detect_backoffs, group_events, inefficiency, itakura_saito, optimum,
                        sync_estimate, unfairness)


def _identidade(mu):
    rng = np.random.default_rng(42)
    mu = np.asarray(mu, float)
    for _ in range(1000):
        x = rng.uniform(0.05, 50.0, size=mu.size)
        c = rng.uniform(1.0, 100.0)
        d = itakura_saito(x, optimum(mu, c))
        assert abs(d - unfairness(x, mu) - inefficiency(x, mu, c)) < 1e-10


def test_identidade_mu_1():
    _identidade(np.ones(3))


def test_identidade_mu_rtts():
    _identidade([1.0, 1 / 4, 1 / 9])


def test_U_invariante_por_escala():
    rng = np.random.default_rng(7)
    for _ in range(1000):
        x = rng.uniform(0.1, 10.0, size=3)
        mu = rng.uniform(0.1, 1.0, size=3)
        lam = rng.uniform(0.01, 100.0)
        assert abs(unfairness(lam * x, mu) - unfairness(x, mu)) < 1e-10


def test_exemplo_secao3():
    assert abs(unfairness([8, 2], [1, 1]) - 2 * np.log(1.25)) < 1e-12
    assert abs(inefficiency([8, 2], [1, 1], 10.0)) < 1e-12
    assert abs(inefficiency([4, 1], [1, 1], 10.0) - 2 * (0.5 - np.log(0.5) - 1)) < 1e-12


def test_detect_backoffs_ssthresh_e_timeout():
    t = np.arange(10) * 0.01
    cwnd = np.array([10, 20, 40, 40, 30, 22, 21, 22, 1, 2], float)
    ss = np.array([np.nan, np.nan, np.nan, 20, 20, 20, 20, 20, 11, 11], float)
    red, to = detect_backoffs(t, cwnd, ss)
    assert np.allclose(red, [0.03])
    assert np.allclose(to, [0.08])


def test_detect_backoffs_ignora_undo():
    t = np.arange(6) * 0.01
    cwnd = np.array([40, 40, 30, 41, 42, 43], float)
    ss = np.array([np.nan, 20, 20, 40, 40, 40], float)  # 20 -> 40 com cwnd 30: undo
    red, _ = detect_backoffs(t, cwnd, ss)
    assert np.allclose(red, [0.01])


def test_sync_estimate_exemplo_enunciado():
    # n = 3, quatro eventos que atingem 1, 3, 1 e 2 fluxos: m_bar = 1,75, s = 0,375
    b = [(0.0, "a"), (1.0, "a"), (1.05, "b"), (1.1, "c"), (2.0, "b"), (3.0, "a"), (3.02, "c")]
    s, m = sync_estimate(b, 3, delta=0.2)
    assert abs(m - 1.75) < 1e-12 and abs(s - 0.375) < 1e-12
    assert len(group_events(b, 0.2)) == 4
