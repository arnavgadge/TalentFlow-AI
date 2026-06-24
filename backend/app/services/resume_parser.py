"""
Rule-based resume parser — extracts structured data from raw resume text
without requiring an AI/LLM. Used as fallback when Gemini is not configured.
"""
import re
from typing import Any

# ── Skill taxonomy ──────────────────────────────────────────────────────────
SKILL_KEYWORDS = {
    # Languages
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "Go", "Rust",
    "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "MATLAB", "Bash", "SQL",
    "HTML", "CSS", "Dart", "Lua",
    # Frontend
    "React", "Next.js", "Vue", "Angular", "Svelte", "Redux", "Tailwind CSS",
    "Bootstrap", "Sass", "Webpack", "Vite", "GraphQL", "REST", "jQuery",
    # Backend
    "FastAPI", "Django", "Flask", "Node.js", "Express", "Spring Boot",
    "Laravel", "Rails", "NestJS", "Gin", "Fiber",
    # Databases
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "Cassandra",
    "DynamoDB", "Elasticsearch", "Firebase", "Supabase", "Prisma",
    # Cloud / DevOps
    "AWS", "GCP", "Azure", "Docker", "Kubernetes", "Terraform", "CI/CD",
    "GitHub Actions", "Jenkins", "Ansible", "Linux", "Nginx",
    # AI / ML / Data
    "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy", "Keras",
    "OpenCV", "Hugging Face", "LangChain", "Gemini", "OpenAI", "LLM",
    "Machine Learning", "Deep Learning", "NLP", "Computer Vision",
    "Data Science", "Data Analysis", "Power BI", "Tableau", "Spark",
    # Tools
    "Git", "GitHub", "GitLab", "Jira", "Figma", "Postman", "VS Code",
    # Mobile
    "React Native", "Flutter", "Android", "iOS", "Expo",
}

DEPT_SIGNALS = {
    "Backend Engineering": {
        "FastAPI", "Django", "Flask", "Spring Boot", "Node.js", "PostgreSQL",
        "MySQL", "MongoDB", "Redis", "REST", "GraphQL", "Go", "Rust", "Java",
    },
    "Frontend Engineering": {
        "React", "Next.js", "Vue", "Angular", "TypeScript", "JavaScript",
        "CSS", "Tailwind CSS", "Redux", "Svelte", "HTML",
    },
    "AI/ML": {
        "TensorFlow", "PyTorch", "Scikit-learn", "Machine Learning",
        "Deep Learning", "NLP", "Computer Vision", "Keras", "Hugging Face",
        "LLM", "Gemini", "OpenAI", "LangChain",
    },
    "Data Science": {
        "Pandas", "NumPy", "Spark", "Power BI", "Tableau", "R", "MATLAB",
        "Data Science", "Data Analysis", "Elasticsearch",
    },
    "DevOps": {
        "Docker", "Kubernetes", "Terraform", "AWS", "GCP", "Azure",
        "CI/CD", "Jenkins", "Ansible", "Linux", "Nginx", "GitHub Actions",
    },
    "QA": {"testing", "selenium", "cypress", "pytest", "jest", "qa", "quality"},
}

DEGREE_KEYWORDS = [
    r"\b(B\.?Tech|B\.?E\.?|Bachelor of (Technology|Engineering|Science|Arts|Commerce))\b",
    r"\b(M\.?Tech|M\.?E\.?|Master of (Technology|Engineering|Science|Arts))\b",
    r"\b(MBA|MCA|BCA|B\.?Sc\.?|M\.?Sc\.?|Ph\.?D\.?)\b",
    r"\b(Bachelor|Master|Doctorate|Diploma|Associate)\b",
]

SCHOOL_INDICATORS = [
    "university", "college", "institute", "school", "iit", "nit",
    "iiit", "bits", "vit", "manipal", "mit",
]


def extract_skills(text: str) -> list[str]:
    found = set()
    text_lower = text.lower()
    for skill in SKILL_KEYWORDS:
        pattern = r"\b" + re.escape(skill.lower()) + r"\b"
        if re.search(pattern, text_lower):
            found.add(skill)
    return sorted(found)


def classify_department(skills: list[str]) -> str:
    skill_set = {s.lower() for s in skills}
    scores: dict[str, int] = {}
    for dept, signals in DEPT_SIGNALS.items():
        scores[dept] = sum(1 for s in signals if s.lower() in skill_set)
    best = max(scores, key=lambda d: scores[d])
    return best if scores[best] > 0 else "Unknown"


def extract_experience_years(text: str) -> float:
    patterns = [
        r"(\d+\.?\d*)\+?\s*years?\s+of\s+(work\s+)?experience",
        r"(\d+\.?\d*)\+?\s*years?\s+experience",
        r"experience\s+of\s+(\d+\.?\d*)\+?\s*years?",
        r"(\d+\.?\d*)\+?\s*yrs?\s+(of\s+)?experience",
    ]
    for pattern in patterns:
        m = re.search(pattern, text.lower())
        if m:
            return float(m.group(1))

    # Estimate from work history year ranges (e.g. 2019–2023)
    year_ranges = re.findall(r"\b(20\d\d|19\d\d)\s*[-–—]\s*(20\d\d|present|current|now)\b", text.lower())
    if year_ranges:
        total = 0.0
        import datetime
        current_year = datetime.datetime.now().year
        for start, end in year_ranges:
            s = int(start)
            e = current_year if end in ("present", "current", "now") else int(end)
            total += max(0, e - s)
        return round(min(total, 40), 1)

    return 0.0


def extract_education(text: str) -> list[dict]:
    results = []
    lines = text.split("\n")

    for i, line in enumerate(lines):
        line_lower = line.lower()
        has_degree = any(re.search(p, line, re.IGNORECASE) for p in DEGREE_KEYWORDS)
        has_school = any(kw in line_lower for kw in SCHOOL_INDICATORS)

        if has_degree or has_school:
            # Try to get institution from surrounding lines
            institution = ""
            degree = ""

            degree_match = None
            for p in DEGREE_KEYWORDS:
                m = re.search(p, line, re.IGNORECASE)
                if m:
                    degree_match = m
                    degree = m.group(0).strip()
                    break

            # Look for institution in same or adjacent lines
            for offset in [0, 1, -1]:
                idx = i + offset
                if 0 <= idx < len(lines):
                    candidate = lines[idx].strip()
                    if any(kw in candidate.lower() for kw in SCHOOL_INDICATORS):
                        institution = candidate
                        break

            if not institution:
                institution = line.strip()

            # Extract year
            year_match = re.search(r"\b(20\d\d|19\d\d)\b", line)
            year = int(year_match.group(1)) if year_match else None

            if institution or degree:
                results.append({
                    "institution": institution[:100],
                    "degree": degree or "Degree",
                    "field": "",
                    "year": year,
                })

    # Deduplicate
    seen = set()
    unique = []
    for e in results:
        key = e["institution"][:30]
        if key not in seen:
            seen.add(key)
            unique.append(e)
    return unique[:3]


def extract_work_experience(text: str) -> list[dict]:
    results = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    job_title_keywords = [
        "engineer", "developer", "architect", "analyst", "scientist",
        "manager", "lead", "intern", "consultant", "designer",
        "specialist", "associate", "director", "officer", "head",
    ]

    i = 0
    while i < len(lines):
        line = lines[i]
        line_lower = line.lower()

        if any(kw in line_lower for kw in job_title_keywords) and len(line) < 100:
            title = line.strip()
            company = ""
            duration = ""

            # Look for company and date in next few lines
            for j in range(i + 1, min(i + 4, len(lines))):
                next_line = lines[j]
                date_match = re.search(
                    r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d{4})",
                    next_line.lower()
                )
                if date_match and not duration:
                    duration = next_line.strip()
                elif not company and len(next_line) < 80:
                    company = next_line.strip()

            # Extract year range for dates
            year_range = re.search(
                r"(20\d\d|19\d\d)\s*[-–—]\s*(20\d\d|present|current|now)",
                (duration + " " + title).lower()
            )

            results.append({
                "company": company or "Company",
                "title": title,
                "start_date": year_range.group(1) if year_range else "",
                "end_date": year_range.group(2) if year_range else "",
                "responsibilities": [],
            })
            i += 2
            continue
        i += 1

    return results[:5]


def extract_contact_info(text: str) -> dict:
    info = {}

    phone = re.search(
        r"(\+?\d[\d\s\-\(\)]{8,14}\d)", text
    )
    if phone:
        info["phone"] = phone.group(1).strip()

    linkedin = re.search(
        r"linkedin\.com/in/([\w\-]+)", text, re.IGNORECASE
    )
    if linkedin:
        info["linkedin_url"] = f"https://linkedin.com/in/{linkedin.group(1)}"

    github = re.search(
        r"github\.com/([\w\-]+)", text, re.IGNORECASE
    )
    if github:
        info["github_url"] = f"https://github.com/{github.group(1)}"

    return info


def build_summary(first_name: str, skills: list[str], exp_years: float, department: str) -> str:
    skill_str = ", ".join(skills[:5]) if skills else "various technologies"
    if exp_years > 0:
        exp_str = f"has {exp_years:.0f} year{'s' if exp_years != 1 else ''} of experience"
    else:
        exp_str = "is a fresher"
    return (
        f"{first_name} {exp_str} in {department}, skilled in {skill_str}. "
        f"Applied via email with a submitted resume."
    )


def parse_resume(text: str, first_name: str = "") -> dict[str, Any]:
    """Extract all structured fields from raw resume text."""
    skills = extract_skills(text)
    department = classify_department(skills)
    exp_years = extract_experience_years(text)
    education = extract_education(text)
    work_exp = extract_work_experience(text)
    contact = extract_contact_info(text)
    summary = build_summary(first_name, skills, exp_years, department)

    return {
        "skills": skills,
        "department": department,
        "experience_years": exp_years,
        "education": education,
        "work_experience": work_exp,
        "ai_summary": summary,
        "phone": contact.get("phone"),
        "linkedin_url": contact.get("linkedin_url"),
        "github_url": contact.get("github_url"),
    }
