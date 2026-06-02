"""Database seed script — Phase 3c.

Non-destructive by default: aborts (status="skipped") if the catalog already
has apps. Pass --force (CLI) or force=True to wipe the catalog + files first.
Usage: `python seed.py` or `python seed.py --force`.
"""
from __future__ import annotations

import argparse
import os
import uuid

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import App, AppVersion, Category, Review, Screenshot, User
from app.services import file_service, review_service
from app.utils.security import hash_password
from app.utils.slug import slugify

_CATEGORIES = [
    {"name": "Productivity", "icon": "list-checks", "description": "Get things done"},
    {"name": "Games", "icon": "gamepad", "description": "Play and have fun"},
    {"name": "Developer Tools", "icon": "wrench", "description": "For builders"},
    {"name": "Utilities", "icon": "tool", "description": "Handy helpers"},
    {"name": "Media", "icon": "clapperboard", "description": "Audio and video"},
    {"name": "Education", "icon": "book", "description": "Learn something new"},
]

# (name, tagline, category_index, [ratings...])
_APPS = [
    ("Calculator Plus", "A better calculator", 3, [5, 4]),
    ("TaskFlow", "Kanban for one", 0, [4, 5, 4]),
    ("PixelQuest", "Retro platformer", 1, [5]),
    ("GitDash", "Your repos at a glance", 2, [4, 3]),
    ("NoteNest", "Markdown notes that sync", 0, [5, 5]),
    ("SoundWave", "Lightweight audio player", 4, [3, 4]),
    ("FlashLearn", "Spaced-repetition flashcards", 5, [5, 4, 5]),
    ("ConvertIt", "Unit & file converter", 3, [4]),
]

_PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
_ZIP = b"PK\x03\x04" + b"0" * 64


def _write_placeholder(kind: str, original: str, data: bytes) -> str:
    """Write placeholder bytes under UPLOAD_DIR/<kind>/ and return its public URL."""
    settings = get_settings()
    dest_dir = os.path.join(settings.UPLOAD_DIR, kind)
    os.makedirs(dest_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}_{original}"
    with open(os.path.join(dest_dir, filename), "wb") as out:
        out.write(data)
    return f"/uploads/{kind}/{filename}"


def _wipe(db: Session) -> None:
    """Delete every app (cascades to versions/screenshots/reviews/downloads),
    all categories, and all seeded demo users, then wipe their uploaded files."""
    for app in db.query(App).all():
        file_service.delete_file(app.icon_url)
        for v in app.versions:
            file_service.delete_file(v.file_path)
        for s in app.screenshots:
            file_service.delete_file(s.file_path)
        db.delete(app)
    for cat in db.query(Category).all():
        db.delete(cat)
    settings = get_settings()
    for email in [settings.SEED_ADMIN_EMAIL] + [f"demo{i}@iyash.local" for i in range(1, 4)]:
        u = db.query(User).filter(User.email == email).first()
        if u is not None:
            db.delete(u)
    db.commit()


def run_seed(db: Session, *, force: bool = False) -> dict:
    """Seed the catalog. Returns a dict with status="seeded"|"skipped" and counts."""
    existing = db.query(App).count()
    if existing and not force:
        return {"status": "skipped", "reason": f"{existing} apps already exist; pass --force to wipe"}
    if existing and force:
        _wipe(db)

    settings = get_settings()
    # Match on username OR email so a pre-existing account that already owns the
    # "admin" username (e.g. the first registered user) is reused, not duplicated.
    admin = (
        db.query(User)
        .filter(
            (User.email == settings.SEED_ADMIN_EMAIL)
            | (User.username == settings.SEED_ADMIN_USERNAME)
        )
        .first()
    )
    if admin is None:
        admin = User(
            username=settings.SEED_ADMIN_USERNAME,
            email=settings.SEED_ADMIN_EMAIL,
            hashed_password=hash_password(settings.SEED_ADMIN_PASSWORD),
            is_admin=True,
        )
        db.add(admin)

    reviewers = []
    for i in range(1, 4):
        u = db.query(User).filter(User.username == f"demo{i}").first()
        if u is None:
            u = User(
                username=f"demo{i}",
                email=f"demo{i}@iyash.local",
                hashed_password=hash_password("demopass123"),
                is_admin=False,
            )
            db.add(u)
        reviewers.append(u)
    db.flush()

    categories = []
    for c in _CATEGORIES:
        cat = Category(name=c["name"], slug=slugify(c["name"]), icon=c["icon"], description=c["description"])
        db.add(cat)
        categories.append(cat)
    db.flush()

    apps = []
    for name, tagline, cat_idx, ratings in _APPS:
        app = App(
            name=name,
            slug=slugify(name),
            tagline=tagline,
            description=f"{name} — {tagline}. Seeded demo app.",
            category_id=categories[cat_idx].id,
            icon_url=_write_placeholder("icons", "icon.png", _PNG),
            is_published=True,
            is_featured=(cat_idx == 0),
            created_by=admin.id,
        )
        db.add(app)
        db.flush()
        db.add(Screenshot(
            app_id=app.id,
            file_path=_write_placeholder("screenshots", "shot.png", _PNG),
            caption="Main screen",
            sort_order=0,
        ))
        db.add(AppVersion(
            app_id=app.id,
            version_string="1.0.0",
            changelog="Initial release",
            platform="web",
            file_path=_write_placeholder("releases", f"{slugify(name)}.zip", _ZIP),
            file_size=len(_ZIP),
            sha256_hash="0" * 64,
        ))
        for rating, reviewer in zip(ratings, reviewers):
            db.add(Review(app_id=app.id, user_id=reviewer.id, rating=rating, body="Great app!"))
        db.flush()
        review_service.recalculate_rating(db, app)
        apps.append(app)

    db.commit()
    return {
        "status": "seeded",
        "users": 1 + len(reviewers),
        "categories": len(categories),
        "apps": len(apps),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the iYash catalog.")
    parser.add_argument("--force", action="store_true", help="Wipe existing catalog first")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        print(run_seed(db, force=args.force))
    finally:
        db.close()


if __name__ == "__main__":
    main()
