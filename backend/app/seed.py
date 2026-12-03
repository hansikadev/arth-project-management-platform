"""Seed demo data for reviewers:  python -m app.seed

Creates three demo users (password: Demo12345), two projects and a spread of tasks.
Safe to run repeatedly: it does nothing if the demo users already exist.
"""
import logging
from datetime import date, timedelta

from sqlalchemy import select

from app.core.logging_config import configure_logging
from app.core.security import hash_password
from app.database.connection import SessionLocal
from app.models import Project, ProjectMember, Task, TaskPriority, TaskStatus, User

configure_logging()
log = logging.getLogger("app.seed")

DEMO_PASSWORD = "Demo12345"
USERS = [("Ada Lovelace", "ada@demo.arth"), ("Grace Hopper", "grace@demo.arth"), ("Alan Turing", "alan@demo.arth")]


def run() -> None:
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == USERS[0][1])):
            log.info("Demo data already present; nothing to do.")
            return
        pw = hash_password(DEMO_PASSWORD)
        ada, grace, alan = (User(name=n, email=e, password_hash=pw) for n, e in USERS)
        db.add_all([ada, grace, alan])
        db.flush()

        today = date.today()
        web = Project(name="Website Relaunch", owner_id=ada.id,
                      description="Rebuild the marketing site with the new brand system and a faster stack.")
        web.members += [ProjectMember(user_id=ada.id), ProjectMember(user_id=grace.id), ProjectMember(user_id=alan.id)]
        api = Project(name="Billing API v2", owner_id=grace.id,
                      description="Usage-based billing, invoices and the customer self-serve portal.")
        api.members += [ProjectMember(user_id=grace.id), ProjectMember(user_id=ada.id)]
        db.add_all([web, api])
        db.flush()

        def t(project, title, creator, assignee=None, status=TaskStatus.TODO, priority=TaskPriority.MEDIUM, due=None, desc=None):
            return Task(project_id=project.id, title=title, description=desc, created_by=creator.id,
                        assignee_id=assignee.id if assignee else None, status=status, priority=priority,
                        due_date=today + timedelta(days=due) if due is not None else None)

        db.add_all([
            t(web, "Design new landing page hero", ada, grace, TaskStatus.IN_PROGRESS, TaskPriority.HIGH, 3,
              "Three variants of the hero section using the new type scale."),
            t(web, "Migrate blog to static generation", grace, alan, TaskStatus.TODO, TaskPriority.MEDIUM, 10,
              "Move the CMS-backed blog to build-time rendering."),
            t(web, "Set up analytics events", alan, alan, TaskStatus.COMPLETED, TaskPriority.LOW, 1,
              "Page views, CTA clicks and signup funnel."),
            t(web, "Write copy for pricing page", ada, None, TaskStatus.TODO, TaskPriority.HIGH, 5),
            t(web, "Accessibility audit", grace, ada, TaskStatus.TODO, TaskPriority.MEDIUM, 14,
              "WCAG 2.1 AA pass on all templates."),
            t(web, "Compress hero images", alan, None, TaskStatus.TODO, TaskPriority.LOW),
            t(api, "Design invoice data model", grace, grace, TaskStatus.COMPLETED, TaskPriority.HIGH, 0,
              "Invoices, line items, credit notes."),
            t(api, "Stripe webhook handler", grace, ada, TaskStatus.IN_PROGRESS, TaskPriority.HIGH, 2,
              "Idempotent processing of payment events."),
            t(api, "Self-serve plan switching", ada, None, TaskStatus.TODO, TaskPriority.MEDIUM, 21),
        ])
        db.commit()
        log.info("Seeded demo users %s (password %s)", ", ".join(e for _, e in USERS), DEMO_PASSWORD)


if __name__ == "__main__":
    run()
