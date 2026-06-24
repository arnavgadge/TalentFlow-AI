"""
Seed script — creates demo users and sample data for development.
Run: python seed.py
"""
import asyncio
from app.core.database import AsyncSessionLocal, init_db
from app.models.user import User, UserRole
from app.models.job import Job, ExperienceLevel, JobStatus
from app.core.security import hash_password


DEMO_USERS = [
    {"email": "admin@talentflow.ai", "full_name": "Alex Admin", "password": "admin123", "role": UserRole.admin},
    {"email": "hr@talentflow.ai", "full_name": "Sarah HR", "password": "hr123", "role": UserRole.hr},
    {"email": "recruiter@talentflow.ai", "full_name": "Mike Recruiter", "password": "rec123", "role": UserRole.recruiter},
    {"email": "backend@talentflow.ai", "full_name": "Bob Backend", "password": "back123", "role": UserRole.backend_interviewer, "department": "Backend Engineering"},
    {"email": "frontend@talentflow.ai", "full_name": "Fiona Frontend", "password": "front123", "role": UserRole.frontend_interviewer, "department": "Frontend Engineering"},
]

DEMO_JOBS = [
    {
        "title": "Senior Backend Engineer",
        "department": "Backend Engineering",
        "description": "We are looking for a Senior Backend Engineer with expertise in Python, FastAPI, and microservices architecture. You will design and implement scalable APIs.",
        "requirements": "5+ years Python, Strong SQL skills, Experience with FastAPI or Django, Docker/Kubernetes",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "REST APIs"],
        "nice_to_have_skills": ["Kubernetes", "AWS", "GraphQL"],
        "experience_level": ExperienceLevel.senior,
        "min_experience_years": 5,
        "location": "San Francisco, CA",
        "remote_allowed": True,
    },
    {
        "title": "Frontend Engineer (React/Next.js)",
        "department": "Frontend Engineering",
        "description": "Join our frontend team to build world-class user interfaces using React, Next.js, and TypeScript.",
        "requirements": "3+ years React, TypeScript proficiency, Experience with state management (Redux/Zustand)",
        "required_skills": ["React", "TypeScript", "Next.js", "Tailwind CSS", "REST APIs"],
        "nice_to_have_skills": ["GraphQL", "Storybook", "Cypress"],
        "experience_level": ExperienceLevel.mid,
        "min_experience_years": 3,
        "location": "Remote",
        "remote_allowed": True,
    },
    {
        "title": "ML Engineer",
        "department": "AI/ML",
        "description": "Build and deploy machine learning models at scale. Work on LLM-powered features and recommendation systems.",
        "requirements": "Python, PyTorch or TensorFlow, MLOps experience, Statistical modeling",
        "required_skills": ["Python", "PyTorch", "TensorFlow", "scikit-learn", "SQL", "Docker"],
        "nice_to_have_skills": ["LLMs", "Hugging Face", "MLflow", "GCP"],
        "experience_level": ExperienceLevel.senior,
        "min_experience_years": 4,
        "location": "New York, NY",
        "remote_allowed": True,
    },
    {
        "title": "DevOps Engineer",
        "department": "DevOps",
        "description": "Manage our cloud infrastructure, CI/CD pipelines, and ensure platform reliability and scalability.",
        "requirements": "Kubernetes, Terraform, CI/CD expertise (GitHub Actions, Jenkins), Cloud experience (GCP/AWS)",
        "required_skills": ["Kubernetes", "Terraform", "Docker", "CI/CD", "GCP", "Linux"],
        "nice_to_have_skills": ["Helm", "Prometheus", "Grafana"],
        "experience_level": ExperienceLevel.mid,
        "min_experience_years": 3,
        "location": "Remote",
        "remote_allowed": True,
    },
]


async def seed():
    await init_db()
    print("Database initialized.")

    async with AsyncSessionLocal() as db:
        for u in DEMO_USERS:
            from sqlalchemy import select
            existing = (await db.execute(select(User).where(User.email == u["email"]))).scalar_one_or_none()
            if not existing:
                user = User(
                    email=u["email"],
                    full_name=u["full_name"],
                    hashed_password=hash_password(u["password"]),
                    role=u["role"],
                    department=u.get("department"),
                )
                db.add(user)
                print(f"Created user: {u['email']}")

        for j in DEMO_JOBS:
            job = Job(**j, status=JobStatus.open)
            db.add(job)
            print(f"Created job: {j['title']}")

        await db.commit()

    print("\nSeeding complete!")
    print("\nDemo credentials:")
    for u in DEMO_USERS:
        print(f"  {u['role'].value:<25} {u['email']:<35} password: {u['password']}")


if __name__ == "__main__":
    asyncio.run(seed())
