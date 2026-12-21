export const FALLBACK_DOMAINS = [
  {
    id: "artificial-intelligence",
    name: "Artificial Intelligence",
    description:
      "Intelligent systems, machine learning, computer vision, and natural language understanding.",
    subdomains: [
      "Machine Learning",
      "Natural Language Processing",
      "Computer Vision",
      "Explainable AI",
      "Reinforcement Learning",
    ],
    openalex_label: "Computer Science (AI & Vision subfields)",
  },
  {
    id: "biology",
    name: "Biology",
    description:
      "Living organisms, genetics, molecular biology, neuroscience, and microbiology.",
    subdomains: [
      "Molecular Biology",
      "Genetics & Genomics",
      "Neuroscience",
      "Microbiology",
      "Ecology & Evolution",
    ],
    openalex_label: "Life Sciences (Biology, Genetics, Neuroscience, Microbiology)",
  },
  {
    id: "business-economics",
    name: "Business and Economics",
    description:
      "Markets, organisational strategy, finance, management, and decision sciences.",
    subdomains: [
      "Macroeconomics & Finance",
      "Management & Strategy",
      "Decision Sciences",
      "Supply Chain & Operations",
      "Innovation & Entrepreneurship",
    ],
    openalex_label: "Business, Economics & Decision Sciences",
  },
  {
    id: "chemistry",
    name: "Chemistry",
    description:
      "Molecular structures, chemical reactions, materials synthesis, and chemical engineering.",
    subdomains: [
      "Organic & Medicinal Chemistry",
      "Computational Chemistry",
      "Catalysis & Synthesis",
      "Chemical Engineering",
      "Analytical Chemistry",
    ],
    openalex_label: "Chemistry & Chemical Engineering",
  },
  {
    id: "computer-science",
    name: "Computer Science",
    description:
      "Algorithms, software engineering, distributed systems, security, and computing theory.",
    subdomains: [
      "Software Engineering",
      "Computer Networks",
      "Cybersecurity",
      "Databases & Information Systems",
      "Human-Computer Interaction",
    ],
    openalex_label: "Computer Science",
  },
  {
    id: "data-science",
    name: "Data Science",
    description:
      "Statistical modelling, data mining, forecasting, and large-scale analytics.",
    subdomains: [
      "Statistical Learning",
      "Time Series Forecasting",
      "Data Mining & Visualisation",
      "Big Data Systems",
      "Predictive Analytics",
    ],
    openalex_label: "Information Systems, Statistics & Decision Analytics",
  },
  {
    id: "engineering",
    name: "Engineering",
    description:
      "Design and optimisation of physical systems, materials, energy, and infrastructure.",
    subdomains: [
      "Electrical & Electronic Engineering",
      "Mechanical & Aerospace",
      "Materials Science",
      "Renewable Energy Systems",
      "Civil & Structural Engineering",
    ],
    openalex_label: "Engineering, Materials Science & Energy",
  },
  {
    id: "environmental-science",
    name: "Environmental Science",
    description:
      "Climate systems, sustainability, earth sciences, conservation, and pollution control.",
    subdomains: [
      "Climate Change & Modelling",
      "Sustainability & Conservation",
      "Earth & Planetary Sciences",
      "Water & Soil Science",
      "Environmental Policy",
    ],
    openalex_label: "Environmental, Earth & Planetary Sciences",
  },
  {
    id: "healthcare",
    name: "Healthcare",
    description:
      "Clinical medicine, diagnostics, pharmacology, public health, and medical informatics.",
    subdomains: [
      "Clinical Diagnostics",
      "Medical Imaging",
      "Pharmacology & Drug Discovery",
      "Public Health & Epidemiology",
      "Nursing & Health Professions",
    ],
    openalex_label: "Medicine, Pharmacology & Health Sciences",
  },
  {
    id: "mathematics",
    name: "Mathematics",
    description:
      "Pure and applied mathematics, optimisation, probability, and numerical methods.",
    subdomains: [
      "Applied Mathematics",
      "Optimisation & Control",
      "Probability & Statistics",
      "Graph Theory & Combinatorics",
      "Numerical Analysis",
    ],
    openalex_label: "Mathematics",
  },
  {
    id: "physics",
    name: "Physics",
    description:
      "Quantum mechanics, condensed matter, optics, astrophysics, and computational physics.",
    subdomains: [
      "Quantum Computing & Physics",
      "Condensed Matter",
      "Optics & Photonics",
      "Astrophysics",
      "Particle & Nuclear Physics",
    ],
    openalex_label: "Physics and Astronomy",
  },
  {
    id: "robotics",
    name: "Robotics",
    description:
      "Autonomous machines, control systems, perception, motion planning, and human-robot interaction.",
    subdomains: [
      "Autonomous Navigation",
      "Control & Systems Engineering",
      "Robotic Manipulation",
      "Sensor Fusion & SLAM",
      "Human-Robot Interaction",
    ],
    openalex_label: "Control & Systems Engineering (Robotics)",
  },
  {
    id: "social-sciences",
    name: "Social Sciences",
    description:
      "Human behaviour, psychology, education, sociology, law, and digital society.",
    subdomains: [
      "Psychology & Cognitive Science",
      "Education & Learning",
      "Sociology & Communication",
      "Policy & Governance",
      "Digital Humanities",
    ],
    openalex_label: "Social Sciences, Psychology & Humanities",
  },
];

export const DOMAIN_QUESTIONS = [
  {
    id: "intelligent_apps",
    question: "Do you enjoy building intelligent applications?",
    hint: "Software that learns patterns, makes recommendations, or adapts to users.",
    weights: { "artificial-intelligence": 3, "computer-science": 2, "data-science": 1 },
  },
  {
    id: "vision",
    question: "Are you interested in images and computer vision?",
    hint: "Visual recognition, medical scans, or understanding scenes.",
    weights: { "artificial-intelligence": 2, "computer-science": 1, robotics: 1 },
  },
  {
    id: "language",
    question: "Do you want to understand human language?",
    hint: "Text analysis, translation, search, or how people communicate.",
    weights: { "artificial-intelligence": 2, "social-sciences": 2, "computer-science": 1 },
  },
  {
    id: "forecasting",
    question: "Are you interested in predicting future events using data?",
    hint: "Forecasting trends, statistical modelling, and quantitative analysis.",
    weights: { "data-science": 3, "business-economics": 2, mathematics: 2 },
  },
  {
    id: "healthcare",
    question: "Are you interested in healthcare applications?",
    hint: "Medical diagnostics, drug discovery, biology, or patient care.",
    weights: { healthcare: 3, biology: 2, chemistry: 1 },
  },
  {
    id: "robotics",
    question: "Do you enjoy robotics and automation?",
    hint: "Autonomous systems, sensors, control theory, and physical machines.",
    weights: { robotics: 3, engineering: 2, "artificial-intelligence": 1 },
  },
  {
    id: "environment",
    question: "Are you curious about climate, energy, or the natural environment?",
    hint: "Sustainability, earth systems, conservation, and clean energy.",
    weights: { "environmental-science": 3, engineering: 1, biology: 1 },
  },
  {
    id: "materials_physics",
    question: "Are you drawn to molecules, materials, or physical sciences?",
    hint: "Chemistry, physics, quantum systems, or molecular design.",
    weights: { chemistry: 2, physics: 2, mathematics: 1 },
  },
];

export function recommendDomainsFromAnswers(answers, availableDomains = FALLBACK_DOMAINS) {
  const scores = new Map();
  for (const q of DOMAIN_QUESTIONS) {
    if (!answers[q.id]) continue;
    for (const [domainId, weight] of Object.entries(q.weights)) {
      scores.set(domainId, (scores.get(domainId) || 0) + weight);
    }
  }

  return Array.from(scores.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([domainId, score]) => {
      const domain = availableDomains.find((d) => d.id === domainId);
      return domain ? { ...domain, matchScore: score } : null;
    })
    .filter(Boolean);
}
