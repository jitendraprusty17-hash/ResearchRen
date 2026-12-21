from __future__ import annotations

from typing import Any

# Curated research domain taxonomy mapped to verified OpenAlex field/subfield IDs.
# Reference: https://api.openalex.org/fields and https://api.openalex.org/subfields
RESEARCH_DOMAINS: list[dict[str, Any]] = [
    {
        "id": "artificial-intelligence",
        "name": "Artificial Intelligence",
        "description": "Intelligent systems, machine learning, computer vision, and natural language understanding.",
        "subdomains": [
            "Machine Learning",
            "Natural Language Processing",
            "Computer Vision",
            "Explainable AI",
            "Reinforcement Learning",
        ],
        "openalex_field_ids": ["17"],
        "openalex_subfield_ids": ["1702", "1707"],
        "openalex_label": "Computer Science (AI & Vision subfields)",
    },
    {
        "id": "biology",
        "name": "Biology",
        "description": "Living organisms, genetics, molecular biology, neuroscience, and microbiology.",
        "subdomains": [
            "Molecular Biology",
            "Genetics & Genomics",
            "Neuroscience",
            "Microbiology",
            "Ecology & Evolution",
        ],
        "openalex_field_ids": ["11", "13", "24", "28"],
        "openalex_subfield_ids": [],
        "openalex_label": "Life Sciences (Biology, Genetics, Neuroscience, Microbiology)",
    },
    {
        "id": "business-economics",
        "name": "Business and Economics",
        "description": "Markets, organisational strategy, finance, management, and decision sciences.",
        "subdomains": [
            "Macroeconomics & Finance",
            "Management & Strategy",
            "Decision Sciences",
            "Supply Chain & Operations",
            "Innovation & Entrepreneurship",
        ],
        "openalex_field_ids": ["14", "20", "18"],
        "openalex_subfield_ids": [],
        "openalex_label": "Business, Economics & Decision Sciences",
    },
    {
        "id": "chemistry",
        "name": "Chemistry",
        "description": "Molecular structures, chemical reactions, materials synthesis, and chemical engineering.",
        "subdomains": [
            "Organic & Medicinal Chemistry",
            "Computational Chemistry",
            "Catalysis & Synthesis",
            "Chemical Engineering",
            "Analytical Chemistry",
        ],
        "openalex_field_ids": ["16", "15"],
        "openalex_subfield_ids": [],
        "openalex_label": "Chemistry & Chemical Engineering",
    },
    {
        "id": "computer-science",
        "name": "Computer Science",
        "description": "Algorithms, software engineering, distributed systems, security, and computing theory.",
        "subdomains": [
            "Software Engineering",
            "Computer Networks",
            "Cybersecurity",
            "Databases & Information Systems",
            "Human-Computer Interaction",
        ],
        "openalex_field_ids": ["17"],
        "openalex_subfield_ids": [],
        "openalex_label": "Computer Science",
    },
    {
        "id": "data-science",
        "name": "Data Science",
        "description": "Statistical modelling, data mining, forecasting, and large-scale analytics.",
        "subdomains": [
            "Statistical Learning",
            "Time Series Forecasting",
            "Data Mining & Visualisation",
            "Big Data Systems",
            "Predictive Analytics",
        ],
        "openalex_field_ids": ["17", "26", "18"],
        "openalex_subfield_ids": ["1710", "2613", "1802"],
        "openalex_label": "Information Systems, Statistics & Decision Analytics",
    },
    {
        "id": "engineering",
        "name": "Engineering",
        "description": "Design and optimisation of physical systems, materials, energy, and infrastructure.",
        "subdomains": [
            "Electrical & Electronic Engineering",
            "Mechanical & Aerospace",
            "Materials Science",
            "Renewable Energy Systems",
            "Civil & Structural Engineering",
        ],
        "openalex_field_ids": ["22", "25", "21"],
        "openalex_subfield_ids": [],
        "openalex_label": "Engineering, Materials Science & Energy",
    },
    {
        "id": "environmental-science",
        "name": "Environmental Science",
        "description": "Climate systems, sustainability, earth sciences, conservation, and pollution control.",
        "subdomains": [
            "Climate Change & Modelling",
            "Sustainability & Conservation",
            "Earth & Planetary Sciences",
            "Water & Soil Science",
            "Environmental Policy",
        ],
        "openalex_field_ids": ["23", "19"],
        "openalex_subfield_ids": [],
        "openalex_label": "Environmental, Earth & Planetary Sciences",
    },
    {
        "id": "healthcare",
        "name": "Healthcare",
        "description": "Clinical medicine, diagnostics, pharmacology, public health, and medical informatics.",
        "subdomains": [
            "Clinical Diagnostics",
            "Medical Imaging",
            "Pharmacology & Drug Discovery",
            "Public Health & Epidemiology",
            "Nursing & Health Professions",
        ],
        "openalex_field_ids": ["27", "29", "30", "35", "36"],
        "openalex_subfield_ids": [],
        "openalex_label": "Medicine, Pharmacology & Health Sciences",
    },
    {
        "id": "mathematics",
        "name": "Mathematics",
        "description": "Pure and applied mathematics, optimisation, probability, and numerical methods.",
        "subdomains": [
            "Applied Mathematics",
            "Optimisation & Control",
            "Probability & Statistics",
            "Graph Theory & Combinatorics",
            "Numerical Analysis",
        ],
        "openalex_field_ids": ["26"],
        "openalex_subfield_ids": [],
        "openalex_label": "Mathematics",
    },
    {
        "id": "physics",
        "name": "Physics",
        "description": "Quantum mechanics, condensed matter, optics, astrophysics, and computational physics.",
        "subdomains": [
            "Quantum Computing & Physics",
            "Condensed Matter",
            "Optics & Photonics",
            "Astrophysics",
            "Particle & Nuclear Physics",
        ],
        "openalex_field_ids": ["31"],
        "openalex_subfield_ids": [],
        "openalex_label": "Physics and Astronomy",
    },
    {
        "id": "robotics",
        "name": "Robotics",
        "description": "Autonomous machines, control systems, perception, motion planning, and human-robot interaction.",
        "subdomains": [
            "Autonomous Navigation",
            "Control & Systems Engineering",
            "Robotic Manipulation",
            "Sensor Fusion & SLAM",
            "Human-Robot Interaction",
        ],
        "openalex_field_ids": ["22", "17"],
        "openalex_subfield_ids": ["2207"],
        "openalex_label": "Control & Systems Engineering (Robotics)",
    },
    {
        "id": "social-sciences",
        "name": "Social Sciences",
        "description": "Human behaviour, psychology, education, sociology, law, and digital society.",
        "subdomains": [
            "Psychology & Cognitive Science",
            "Education & Learning",
            "Sociology & Communication",
            "Policy & Governance",
            "Digital Humanities",
        ],
        "openalex_field_ids": ["33", "32", "12"],
        "openalex_subfield_ids": [],
        "openalex_label": "Social Sciences, Psychology & Humanities",
    },
]

DOMAIN_BY_ID: dict[str, dict[str, Any]] = {d["id"]: d for d in RESEARCH_DOMAINS}


def list_research_domains() -> list[dict[str, Any]]:
    """Return all supported research domains sorted alphabetically by name."""
    return sorted(RESEARCH_DOMAINS, key=lambda d: d["name"].lower())


def normalize_domain_ids(domain_ids: list[str] | None) -> list[str]:
    """Validate, deduplicate, and sort requested domain IDs."""
    if not domain_ids:
        return []
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in domain_ids:
        key = raw.strip().lower()
        if not key:
            continue
        if key not in DOMAIN_BY_ID:
            raise ValueError(f"Unsupported research domain: '{raw}'.")
        if key not in seen:
            seen.add(key)
            cleaned.append(key)
    return sorted(cleaned)


def resolve_openalex_domain_filters(domain_ids: list[str] | None) -> list[str]:
    """Map selected domain IDs to OpenAlex primary_topic filter expressions.

    When all selected domains specify exact subfields (e.g., Artificial Intelligence,
    Robotics, Data Science), use ``primary_topic.subfield.id:...``.
    When any selected domain is field-level (or a mix of field-level and subfield-level
    domains is selected), use ``primary_topic.field.id:...`` across the union of mapped
    OpenAlex field IDs so OpenAlex treats the multi-domain selection as an OR filter.
    """
    normalized = normalize_domain_ids(domain_ids)
    if not normalized:
        return []

    selected = [DOMAIN_BY_ID[did] for did in normalized]
    all_have_subfields = all(bool(d["openalex_subfield_ids"]) for d in selected)

    if all_have_subfields:
        subfield_ids: list[str] = []
        for d in selected:
            for sid in d["openalex_subfield_ids"]:
                if sid not in subfield_ids:
                    subfield_ids.append(sid)
        return [f"primary_topic.subfield.id:{'|'.join(subfield_ids)}"]

    field_ids: list[str] = []
    for d in selected:
        for fid in d["openalex_field_ids"]:
            if fid not in field_ids:
                field_ids.append(fid)
    return [f"primary_topic.field.id:{'|'.join(field_ids)}"]
