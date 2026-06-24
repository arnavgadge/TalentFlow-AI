"""
Full data seed — candidates, applications, interviews.
Run: python seed_data.py
"""
import asyncio
import random
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.core.database import AsyncSessionLocal, init_db
from app.models.user import User
from app.models.job import Job
from app.models.candidate import Candidate, CandidateStatus
from app.models.application import Application, ApplicationStatus
from app.models.interview import Interview, InterviewStatus, InterviewType


def utcnow():
    return datetime.now(timezone.utc)


CANDIDATES = [
    {
        "first_name": "Priya", "last_name": "Sharma",
        "email": "priya.sharma@gmail.com",
        "phone": "+1-415-555-0101",
        "department": "Backend Engineering",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "AWS"],
        "experience_years": 6,
        "summary": "Senior backend engineer with 6 years building scalable APIs and microservices. Led a team of 5 at a fintech startup.",
        "match_score": 92.0,
        "status": CandidateStatus.shortlisted,
        "current_company": "FinTech Corp",
        "current_role": "Senior Software Engineer",
        "education": "B.Tech Computer Science, IIT Delhi",
        "linkedin_url": "https://linkedin.com/in/priya-sharma",
        "location": "San Francisco, CA",
    },
    {
        "first_name": "James", "last_name": "Chen",
        "email": "james.chen@outlook.com",
        "phone": "+1-415-555-0102",
        "department": "Frontend Engineering",
        "skills": ["React", "TypeScript", "Next.js", "Tailwind CSS", "GraphQL", "Storybook"],
        "experience_years": 4,
        "summary": "Frontend engineer passionate about building accessible, performant web apps. Extensive Next.js and TypeScript experience.",
        "match_score": 88.0,
        "status": CandidateStatus.interview_scheduled,
        "current_company": "StartupXYZ",
        "current_role": "Frontend Engineer",
        "education": "BSc Computer Science, UC Berkeley",
        "location": "Remote",
    },
    {
        "first_name": "Aisha", "last_name": "Patel",
        "email": "aisha.patel@yahoo.com",
        "phone": "+1-212-555-0103",
        "department": "AI/ML",
        "skills": ["Python", "PyTorch", "TensorFlow", "scikit-learn", "LLMs", "Hugging Face", "MLflow"],
        "experience_years": 5,
        "summary": "ML Engineer specializing in LLM-powered products. Previously built recommendation systems at a top e-commerce company.",
        "match_score": 95.0,
        "status": CandidateStatus.interviewed,
        "current_company": "E-Commerce Giant",
        "current_role": "ML Engineer",
        "education": "MS Machine Learning, Carnegie Mellon",
        "location": "New York, NY",
    },
    {
        "first_name": "Carlos", "last_name": "Rivera",
        "email": "carlos.rivera@gmail.com",
        "phone": "+1-512-555-0104",
        "department": "DevOps",
        "skills": ["Kubernetes", "Terraform", "Docker", "CI/CD", "GCP", "Linux", "Helm", "Prometheus"],
        "experience_years": 7,
        "summary": "DevOps engineer with deep Kubernetes expertise. Managed infrastructure for 5M+ daily users.",
        "match_score": 91.0,
        "status": CandidateStatus.offer_sent,
        "current_company": "CloudScale Inc",
        "current_role": "Senior DevOps Engineer",
        "education": "B.Eng Computer Engineering, UT Austin",
        "location": "Remote",
    },
    {
        "first_name": "Sophie", "last_name": "Kim",
        "email": "sophie.kim@gmail.com",
        "phone": "+1-415-555-0105",
        "department": "Backend Engineering",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "REST APIs", "Docker"],
        "experience_years": 3,
        "summary": "Mid-level backend engineer with solid Python and FastAPI skills. Eager to grow in a senior role.",
        "match_score": 74.0,
        "status": CandidateStatus.screening,
        "current_company": "Agency Co.",
        "current_role": "Backend Developer",
        "education": "BSc Software Engineering, Stanford",
        "location": "San Francisco, CA",
    },
    {
        "first_name": "David", "last_name": "Okafor",
        "email": "david.okafor@gmail.com",
        "phone": "+1-347-555-0106",
        "department": "AI/ML",
        "skills": ["Python", "TensorFlow", "scikit-learn", "SQL", "Docker", "GCP"],
        "experience_years": 4,
        "summary": "ML engineer with 4 years deploying production models. Strong background in NLP and computer vision.",
        "match_score": 82.0,
        "status": CandidateStatus.shortlisted,
        "current_company": "Data Corp",
        "current_role": "Data Scientist",
        "education": "MS Data Science, NYU",
        "location": "New York, NY",
    },
    {
        "first_name": "Emma", "last_name": "Walsh",
        "email": "emma.walsh@proton.me",
        "phone": "+1-617-555-0107",
        "department": "Frontend Engineering",
        "skills": ["React", "TypeScript", "Next.js", "CSS", "Figma", "REST APIs"],
        "experience_years": 2,
        "summary": "Junior frontend engineer with strong UI instincts. Transitioned from design, brings excellent UX perspective.",
        "match_score": 66.0,
        "status": CandidateStatus.applied,
        "current_company": "Design Studio",
        "current_role": "Junior Frontend Developer",
        "education": "BA Graphic Design, RISD",
        "location": "Remote",
    },
    {
        "first_name": "Rahul", "last_name": "Gupta",
        "email": "rahul.gupta@gmail.com",
        "phone": "+1-415-555-0108",
        "department": "Backend Engineering",
        "skills": ["Python", "Django", "PostgreSQL", "AWS", "Docker", "Celery"],
        "experience_years": 8,
        "summary": "Staff engineer with 8 years building high-traffic backend systems. Led migrations from monolith to microservices.",
        "match_score": 89.0,
        "status": CandidateStatus.hired,
        "current_company": "SaaS Platform",
        "current_role": "Staff Engineer",
        "education": "B.Tech CS, NIT Trichy",
        "location": "San Francisco, CA",
    },
    {
        "first_name": "Yuki", "last_name": "Tanaka",
        "email": "yuki.tanaka@gmail.com",
        "phone": "+1-206-555-0109",
        "department": "DevOps",
        "skills": ["Kubernetes", "Docker", "CI/CD", "AWS", "Linux", "Ansible"],
        "experience_years": 3,
        "summary": "DevOps engineer specializing in cloud-native deployments and pipeline automation.",
        "match_score": 78.0,
        "status": CandidateStatus.screening,
        "current_company": "Cloud Startup",
        "current_role": "DevOps Engineer",
        "education": "BSc Computer Science, University of Washington",
        "location": "Seattle, WA",
    },
    {
        "first_name": "Fatima", "last_name": "Al-Hassan",
        "email": "fatima.alhassan@gmail.com",
        "phone": "+1-212-555-0110",
        "department": "AI/ML",
        "skills": ["Python", "PyTorch", "NLP", "Transformers", "Hugging Face", "Docker"],
        "experience_years": 6,
        "summary": "Research engineer with 6 years in NLP and large language models. Published at ACL and NeurIPS.",
        "match_score": 97.0,
        "status": CandidateStatus.interview_scheduled,
        "current_company": "AI Research Lab",
        "current_role": "Research Engineer",
        "education": "PhD Computer Science (NLP), MIT",
        "location": "Remote",
    },
    {
        "first_name": "Lucas", "last_name": "Martinez",
        "email": "lucas.martinez@gmail.com",
        "phone": "+1-512-555-0111",
        "department": "Frontend Engineering",
        "skills": ["React", "Vue.js", "TypeScript", "Node.js", "GraphQL"],
        "experience_years": 5,
        "summary": "Full-stack leaning frontend engineer. Strong React background, some Vue experience.",
        "match_score": 81.0,
        "status": CandidateStatus.interviewed,
        "current_company": "Tech Agency",
        "current_role": "Frontend Engineer",
        "education": "BSc Computer Science, UCLA",
        "location": "Los Angeles, CA",
    },
    {
        "first_name": "Nina", "last_name": "Petrov",
        "email": "nina.petrov@gmail.com",
        "phone": "+1-650-555-0112",
        "department": "Backend Engineering",
        "skills": ["Go", "Python", "gRPC", "PostgreSQL", "Kubernetes", "Redis"],
        "experience_years": 7,
        "summary": "Backend engineer with Go and Python expertise. Built gRPC services handling 100k+ RPS.",
        "match_score": 85.0,
        "status": CandidateStatus.rejected,
        "current_company": "Platform Corp",
        "current_role": "Senior Engineer",
        "education": "MS Computer Science, Moscow State",
        "location": "San Jose, CA",
    },
]

INTERVIEW_TYPES = [
    InterviewType.phone_screen,
    InterviewType.technical,
    InterviewType.system_design,
    InterviewType.behavioral,
]

MEETING_LINKS = [
    "https://meet.google.com/abc-defg-hij",
    "https://zoom.us/j/1234567890",
    "https://teams.microsoft.com/l/meetup-join/abc",
]


async def seed_data():
    await init_db()
    async with AsyncSessionLocal() as db:
        # Get existing jobs and users
        jobs = (await db.execute(select(Job))).scalars().all()
        users = (await db.execute(select(User))).scalars().all()
        if not jobs:
            print("No jobs found — run seed.py first.")
            return

        dept_job_map = {j.department: j for j in jobs}
        interviewers = [u for u in users if "interviewer" in u.role.value]
        recruiter = next((u for u in users if u.role.value == "recruiter"), users[0])

        created_candidates = []
        for c_data in CANDIDATES:
            # Skip if already exists
            existing = (await db.execute(
                select(Candidate).where(Candidate.email == c_data["email"])
            )).scalar_one_or_none()
            if existing:
                created_candidates.append(existing)
                continue

            candidate = Candidate(
                first_name=c_data["first_name"],
                last_name=c_data["last_name"],
                email=c_data["email"],
                phone=c_data.get("phone"),
                department=c_data["department"],
                skills=c_data["skills"],
                experience_years=c_data["experience_years"],
                summary=c_data["summary"],
                match_score=c_data["match_score"],
                status=c_data["status"],
                current_company=c_data.get("current_company"),
                current_role=c_data.get("current_role"),
                education=c_data.get("education"),
                linkedin_url=c_data.get("linkedin_url"),
                location=c_data.get("location"),
                resume_text=f"Resume for {c_data['first_name']} {c_data['last_name']}. {c_data['summary']}",
            )
            db.add(candidate)
            await db.flush()
            created_candidates.append(candidate)
            print(f"  Created candidate: {c_data['first_name']} {c_data['last_name']}")

        await db.flush()

        # Create applications
        status_map = {
            CandidateStatus.applied: ApplicationStatus.submitted,
            CandidateStatus.screening: ApplicationStatus.under_review,
            CandidateStatus.shortlisted: ApplicationStatus.shortlisted,
            CandidateStatus.interview_scheduled: ApplicationStatus.interview_scheduled,
            CandidateStatus.interviewed: ApplicationStatus.interviewed,
            CandidateStatus.offer_sent: ApplicationStatus.offer_extended,
            CandidateStatus.hired: ApplicationStatus.hired,
            CandidateStatus.rejected: ApplicationStatus.rejected,
        }

        apps_created = []
        for candidate in created_candidates:
            dept = candidate.department
            job = dept_job_map.get(dept) or random.choice(jobs)

            existing_app = (await db.execute(
                select(Application).where(
                    Application.candidate_id == candidate.id,
                    Application.job_id == job.id
                )
            )).scalar_one_or_none()
            if existing_app:
                apps_created.append(existing_app)
                continue

            app_status = status_map.get(candidate.status, ApplicationStatus.submitted)
            app = Application(
                candidate_id=candidate.id,
                job_id=job.id,
                status=app_status,
                match_score=candidate.match_score,
                cover_letter=f"I am excited to apply for the {job.title} role.",
                recruiter_notes=f"Strong candidate, {candidate.experience_years} years exp.",
                applied_at=utcnow() - timedelta(days=random.randint(1, 30)),
            )
            db.add(app)
            await db.flush()
            apps_created.append(app)

        await db.flush()

        # Create interviews for scheduled/interviewed candidates
        interview_statuses = {
            CandidateStatus.interview_scheduled: InterviewStatus.scheduled,
            CandidateStatus.interviewed: InterviewStatus.completed,
            CandidateStatus.offer_sent: InterviewStatus.completed,
            CandidateStatus.hired: InterviewStatus.completed,
        }

        for idx, candidate in enumerate(created_candidates):
            if candidate.status not in interview_statuses:
                continue

            existing_iv = (await db.execute(
                select(Interview).where(Interview.candidate_id == candidate.id)
            )).scalar_one_or_none()
            if existing_iv:
                continue

            iv_status = interview_statuses[candidate.status]
            interviewer = interviewers[idx % len(interviewers)] if interviewers else None

            # Past interview for completed, future for scheduled
            if iv_status == InterviewStatus.completed:
                scheduled_at = utcnow() - timedelta(days=random.randint(1, 14))
                feedback = f"Solid candidate. Strong technical skills, good communication. Score: {random.randint(3, 5)}/5."
                rating = random.randint(3, 5)
                outcome = random.choice(["pass", "pass", "hold"])
            else:
                scheduled_at = utcnow() + timedelta(days=random.randint(1, 7))
                feedback = None
                rating = None
                outcome = None

            app = next((a for a in apps_created if a.candidate_id == candidate.id), None)
            iv_type = random.choice(INTERVIEW_TYPES)

            interview = Interview(
                candidate_id=candidate.id,
                application_id=app.id if app else None,
                job_id=app.job_id if app else jobs[0].id,
                interviewer_id=interviewer.id if interviewer else None,
                interview_type=iv_type,
                status=iv_status,
                scheduled_at=scheduled_at,
                duration_minutes=60,
                location="Remote",
                meeting_link=random.choice(MEETING_LINKS),
                preparation_brief=f"Candidate has {candidate.experience_years} years of experience. Focus on {candidate.skills[0]} depth.",
                suggested_questions=[
                    f"Describe your experience with {candidate.skills[0]}",
                    "Walk me through your most complex project",
                    "How do you handle technical disagreements with teammates?",
                ],
                feedback=feedback,
                rating=rating,
                outcome=outcome,
            )
            db.add(interview)
            print(f"  Created interview: {candidate.first_name} {candidate.last_name} ({iv_status.value})")

        # ── Recruiter workflow demo data ─────────────────────────────────────
        # Mark specific candidates as forwarded to recruiter with full pipeline data
        recruiter_pipeline_data = [
            # Priya Sharma → forwarded (newly assigned)
            {
                "email": "priya.sharma@gmail.com",
                "app_status": ApplicationStatus.forwarded_to_recruiter,
                "candidate_status": CandidateStatus.screening,
            },
            # David Okafor → interview scheduled
            {
                "email": "david.okafor@gmail.com",
                "app_status": ApplicationStatus.interview_scheduled,
                "candidate_status": CandidateStatus.interview_scheduled,
                "interview_date": "2026-06-28",
                "interview_time": "11:00 AM",
                "interview_mode": "online",
                "interview_link": "https://meet.google.com/abc-defg-hij",
            },
            # Aisha Patel → interview completed, feedback submitted, returned to HR
            {
                "email": "aisha.patel@yahoo.com",
                "app_status": ApplicationStatus.recommended,
                "candidate_status": CandidateStatus.shortlisted,
                "interview_date": "2026-06-15",
                "interview_time": "10:00 AM",
                "interview_mode": "online",
                "technical_rating": 9,
                "communication_rating": 8,
                "problem_solving_rating": 9,
                "overall_recommendation": "strongly_recommend",
                "interview_notes": "Excellent ML fundamentals. Deep LLM expertise. Strong communicator. Highly recommend.",
                "recruiter_decision": "proceed",
                "returned_to_hr": True,
            },
            # Fatima Al-Hassan → interview completed, feedback pending (returned to HR)
            {
                "email": "fatima.alhassan@gmail.com",
                "app_status": ApplicationStatus.interview_completed,
                "candidate_status": CandidateStatus.interviewed,
                "interview_date": "2026-06-18",
                "interview_time": "2:00 PM",
                "interview_mode": "offline",
                "technical_rating": 8,
                "communication_rating": 9,
                "problem_solving_rating": 8,
                "overall_recommendation": "recommend",
                "interview_notes": "Strong NLP background, published researcher. Good cultural fit.",
                "recruiter_decision": "proceed",
                "returned_to_hr": True,
            },
        ]

        for pipeline_item in recruiter_pipeline_data:
            candidate = next((c for c in created_candidates if c.email == pipeline_item["email"]), None)
            if not candidate:
                continue

            app = next((a for a in apps_created if a.candidate_id == candidate.id), None)
            if not app:
                continue

            app.status = pipeline_item["app_status"]
            app.assigned_recruiter_id = recruiter.id
            app.forwarded_at = utcnow() - timedelta(days=random.randint(1, 10))
            candidate.status = pipeline_item["candidate_status"]

            if "interview_date" in pipeline_item:
                app.interview_date = pipeline_item["interview_date"]
                app.interview_time = pipeline_item["interview_time"]
                app.interview_mode = pipeline_item["interview_mode"]
                app.interview_link = pipeline_item.get("interview_link")
            if "technical_rating" in pipeline_item:
                app.technical_rating = pipeline_item["technical_rating"]
                app.communication_rating = pipeline_item["communication_rating"]
                app.problem_solving_rating = pipeline_item["problem_solving_rating"]
                app.overall_recommendation = pipeline_item["overall_recommendation"]
                app.interview_notes = pipeline_item["interview_notes"]
                app.recruiter_decision = pipeline_item["recruiter_decision"]
                app.returned_to_hr = pipeline_item["returned_to_hr"]

            print(f"  Recruiter pipeline: {candidate.first_name} -> {pipeline_item['app_status'].value}")

        await db.commit()
        print("\nData seeding complete!")

        # Summary
        total_c = (await db.execute(select(Candidate))).scalars().all()
        total_a = (await db.execute(select(Application))).scalars().all()
        total_i = (await db.execute(select(Interview))).scalars().all()
        print(f"  Candidates: {len(total_c)}")
        print(f"  Applications: {len(total_a)}")
        print(f"  Interviews: {len(total_i)}")


if __name__ == "__main__":
    asyncio.run(seed_data())
