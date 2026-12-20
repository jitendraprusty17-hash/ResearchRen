from app.nlp.ranking import rank_papers


def _make_paper(pid: str, title: str, abstract: str | None) -> dict:
    return {
        "id": pid,
        "doi": None,
        "title": title,
        "abstract": abstract,
        "has_abstract": abstract is not None,
        "abstract_source": "openalex" if abstract is not None else None,
        "authors": ["Test Author"],
        "year": 2024,
        "venue": "Test Venue",
        "url": f"https://openalex.org/{pid}",
        "citation_count": 10,
    }


def test_relevant_paper_ranks_above_unrelated_and_is_deterministic() -> None:
    papers = [
        _make_paper("W_off", "Astrophysics of Exoplanets", "Telescope observations of distant stars."),
        _make_paper("W_mid", "Neural Networks in Vision", "Convolutional layers for image recognition."),
        _make_paper(
            "W_on",
            "Graph Neural Networks for Molecular Property Prediction",
            "Graph neural networks predict molecular properties accurately.",
        ),
        _make_paper("W_bio", "Marine Biology Survey", "Coral reef biodiversity in tropical oceans."),
        _make_paper("W_econ", "Macroeconomic Inflation", "Monetary policy and interest rate dynamics."),
    ]

    ranked_1 = rank_papers("graph neural networks molecular property", papers)
    ranked_2 = rank_papers("graph neural networks molecular property", papers)

    assert [p["id"] for p in ranked_1] == [p["id"] for p in ranked_2]
    assert ranked_1[0]["id"] == "W_on"
    scores = [p["score"] for p in ranked_1]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 <= s <= 1.0 for s in scores)
    assert ranked_1[0]["score_components"]["embedding"] is None


def test_stable_tie_handling_preserves_input_order() -> None:
    papers = [
        _make_paper("W_first", "Quantum Chemistry Basics", "Hamiltonian operators."),
        _make_paper("W_second", "Quantum Chemistry Basics", "Hamiltonian operators."),
    ]
    ranked = rank_papers("quantum chemistry", papers)
    assert ranked[0]["score"] == ranked[1]["score"]
    assert [p["id"] for p in ranked] == ["W_first", "W_second"]


def test_empty_query_assigns_zero_scores_stably() -> None:
    papers = [
        _make_paper("W1", "Alpha Paper", "First abstract."),
        _make_paper("W2", "Beta Paper", "Second abstract."),
    ]
    ranked = rank_papers("", papers)
    assert [p["id"] for p in ranked] == ["W1", "W2"]
    assert all(p["score"] == 0.0 for p in ranked)


def test_missing_abstract_with_valid_title_and_empty_paper() -> None:
    papers = [
        _make_paper("W_empty", "", None),
        _make_paper("W_title_only", "Graph Neural Networks for Molecules", None),
        _make_paper("W_unrelated", "History of Medieval Europe", "Feudal systems and trade."),
    ]
    ranked = rank_papers("graph neural networks", papers)
    assert ranked[0]["id"] == "W_title_only"
    assert ranked[0]["has_abstract"] is False
    empty_entry = next(p for p in ranked if p["id"] == "W_empty")
    assert empty_entry["score"] == 0.0
