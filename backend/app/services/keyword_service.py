"""Keyword normalization, stemming, synonym matching, and JD skill/keyword extraction."""
import re
from collections import Counter

_SKILLS = (
    "amazon web services", "google cloud platform", "machine learning",
    "data analysis", "data analytics", "project management", "customer service",
    "artificial intelligence", "natural language processing", "user experience",
    "rest api", "ci/cd", "javascript", "typescript", "python", "java", "c++",
    "c#", "golang", "ruby", "php", "sql", "postgresql", "mysql", "mongodb",
    "react", "next.js", "vue", "angular", "node.js", "fastapi", "django",
    "flask", "spring boot", "express.js", "html", "css", "tailwind",
    "docker", "kubernetes", "terraform", "aws", "azure", "gcp", "linux",
    "git", "github", "gitlab", "jenkins", "graphql", "redis", "pandas",
    "numpy", "scikit-learn", "tensorflow", "pytorch", "excel", "tableau",
    "power bi", "communication", "leadership", "agile", "scrum", "figma",
    "testing", "automation", "salesforce", "security", "pytest", "vitest",
    "sqlalchemy", "alembic", "langchain", "gemini", "stripe", "oauth", "jwt",
)

# Synonym groups: if any alias appears in resume, any canonical/alias term in the group matches
SYNONYM_GROUPS: tuple[set[str], ...] = (
    {"javascript", "js", "ecmascript"},
    {"typescript", "ts"},
    {"python", "py"},
    {"postgresql", "postgres", "psql"},
    {"kubernetes", "k8s"},
    {"node.js", "nodejs", "node"},
    {"react", "reactjs", "react.js"},
    {"next.js", "nextjs"},
    {"vue", "vuejs", "vue.js"},
    {"express.js", "expressjs", "express"},
    {"amazon web services", "aws"},
    {"google cloud platform", "gcp", "google cloud"},
    {"machine learning", "ml"},
    {"artificial intelligence", "ai"},
    {"natural language processing", "nlp"},
    {"rest api", "restful api", "rest apis", "restful"},
    {"ci/cd", "continuous integration", "cicd"},
    {"tailwind", "tailwindcss", "tailwind css"},
    {"golang", "go"},
    {"c#", "csharp"},
    {"c++", "cpp"},
    {"user experience", "ux"},
    {"testing", "qa", "unit testing", "automated testing"},
)

_SYNONYM_LOOKUP: dict[str, set[str]] = {}
for _group in SYNONYM_GROUPS:
    for _term in _group:
        _SYNONYM_LOOKUP[_term] = _group

_STOP_WORDS = frozenset(
    "a an and are as at be by for from in into is it of on or that the to with "
    "will within across about all also any both can do each every have including "
    "its must our their this you your we they who which while work working "
    "role candidate team experience years required preferred responsibilities "
    "requirements skills ability strong excellent looking seek seeking join".split()
)

_WORD_RE = re.compile(r"[a-z0-9+#./-]+", re.IGNORECASE)


def stem_token(word: str) -> str:
    """Lightweight deterministic suffix stemmer for English technical/resume terms."""
    w = word.casefold().strip(".,;:!?()[]{}\"'")
    if len(w) <= 3:
        return w
    for suffix in ("ation", "ment", "ness", "ing", "ied", "ies", "ers", "ed", "es", "s"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3:
            if suffix == "ies":
                return w[:-3] + "y"
            if suffix == "ied":
                return w[:-3] + "y"
            return w[: -len(suffix)]
    return w


def _contains_exact_phrase(normalized_text: str, phrase: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", normalized_text) is not None


def term_matches_resume(resume_lower: str, resume_stems: set[str], term: str) -> bool:
    """Match a skill/keyword using exact phrase, synonym equivalence, or stem match."""
    t = term.casefold().strip()
    if not t:
        return False
    variants = _SYNONYM_LOOKUP.get(t, {t})
    for variant in variants:
        if _contains_exact_phrase(resume_lower, variant):
            return True
    # Stem fallback for single-word terms
    if " " not in t and "/" not in t and len(t) >= 4:
        if stem_token(t) in resume_stems:
            return True
    return False


def extract_skills(text: str) -> list[str]:
    normalized = text.casefold()
    stems = {stem_token(tok) for tok in _WORD_RE.findall(normalized)}
    found: set[str] = set()
    for skill in _SKILLS:
        if term_matches_resume(normalized, stems, skill):
            found.add(skill)
    return sorted(found, key=lambda s: (s.casefold(), s))


def extract_keywords(text: str, excluded: set[str], limit: int = 20) -> list[str]:
    words = [w.casefold().strip(".") for w in _WORD_RE.findall(text)]
    words = [w for w in words if len(w) > 2 and w not in _STOP_WORDS and w not in excluded]
    counts = Counter(words)
    first_pos: dict[str, int] = {}
    for pos, w in enumerate(words):
        if w in counts and w not in first_pos:
            first_pos[w] = pos
    ranked = sorted(counts, key=lambda w: (-counts[w], first_pos[w], w))
    return ranked[:limit]


def extract_jd_terms(job_description: str, custom_keywords: list[str] | None = None) -> dict:
    """Extract skills and ranked keywords from a job description."""
    skills = extract_skills(job_description)
    skill_words = {w for skill in skills for w in _WORD_RE.findall(skill)}
    keywords = extract_keywords(job_description, skill_words, limit=20)
    for kw in custom_keywords or []:
        norm = kw.strip().casefold()
        if norm and norm not in keywords and norm not in skills:
            keywords.append(norm)
    return {"skills": skills, "keywords": keywords}
