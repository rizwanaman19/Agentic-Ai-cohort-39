"""The three tools our job-hunting agent can use.

A tool is just a Python function plus a description the model can read.
The model never runs these itself. It asks us to run them (see agent.py).
"""
import csv
import re
from datetime import date
from pathlib import Path

import requests

FOLDER = Path("applications")  # drafts and the tracker are saved here


def read_profile() -> str:
    """Who am I? Skills and experience from profile.md."""
    return Path("profile.md").read_text(encoding="utf-8")


def search_jobs(keyword: str) -> str:
    """Find live remote jobs open to people in Pakistan. Source: himalayas.app, free, no key needed."""
    r = requests.get("https://himalayas.app/jobs/api/search",
                     params={"q": keyword, "country": "PK"}, timeout=30)
    r.raise_for_status()
    jobs = [j for j in r.json()["jobs"] if "18+" not in j["title"]][:15]  # few, to fit free model limits
    if not jobs:
        return "No jobs found. Try a shorter or more general keyword."
    lines = []
    for j in jobs:
        level = ", ".join(j.get("seniority") or ["not stated"])
        lines.append(f"- {j['title']} at {j['companyName']} | level: {level} | {j['guid']}\n"
                     f"  {(j.get('excerpt') or '')[:300]}")
    return "Jobs open to Pakistan, from himalayas.app:\n" + "\n".join(lines)


def save_application(company: str, job_title: str, url: str, letter: str) -> str:
    """Save a draft letter and add a row to the tracker. It does NOT send anything."""
    FOLDER.mkdir(exist_ok=True)
    name = re.sub(r"[^a-z0-9]+", "-", f"{company} {job_title}".lower()).strip("-")[:80]
    (FOLDER / f"{name}.md").write_text(letter, encoding="utf-8")
    tracker = FOLDER / "tracker.csv"
    is_new = not tracker.exists()
    with tracker.open("a", newline="", encoding="utf-8") as f:
        row = csv.writer(f)
        if is_new:
            row.writerow(["date", "company", "job", "url", "status"])
        row.writerow([date.today(), company, job_title, url, "draft"])
    return f"Saved applications/{name}.md and updated the tracker."


# Name -> function. The agent looks tools up here.
FUNCTIONS = {"read_profile": read_profile, "search_jobs": search_jobs, "save_application": save_application}


def describe(name, description, **arguments):
    """Build the description of one tool that the model sees."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object",
                       "properties": {k: {"type": "string", "description": v} for k, v in arguments.items()},
                       "required": list(arguments)}}}


TOOLS = [
    describe("read_profile", "Read the user's skills, experience and what job they want."),
    describe("search_jobs", "Search live remote jobs that are open to people in Pakistan.", keyword="One or two words, e.g. 'python'"),
    describe("save_application", "Save a draft application letter and add it to the tracker. Does not send it.",
             company="Company name", job_title="Job title", url="Link to the job", letter="The full draft letter"),
]
