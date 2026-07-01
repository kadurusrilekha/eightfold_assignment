import json
from pathlib import Path

from src.transformer import CandidateTransformer


def load_json(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_default_pipeline_normalizes_and_merges():
    inputs = {
        "recruiter_csv": {
            "name": "Alicia Chen",
            "email": "alicia.chen@example.com",
            "phone": "(415) 555-0142",
            "title": "Senior Software Engineer"
        },
        "github_api": {
            "name": "Alicia C.",
            "github_url": "https://github.com/alicia",
            "bio": "Building AI products",
            "languages": ["python", "sql", "docker"]
        },
        "resume_text": {
            "text": "Alicia Chen has experience with Python, SQL, AWS, and Docker. Contact: alicia.chen@example.com"
        }
    }

    result = CandidateTransformer().transform(inputs)

    assert result["full_name"] == "Alicia Chen"
    assert result["emails"] == ["alicia.chen@example.com"]
    assert result["phones"] == ["+14155550142"]
    assert any(skill["name"] == "Python" for skill in result["skills"])
    assert any(skill["name"] == "SQL" for skill in result["skills"])
    assert result["provenance"]
    assert result["overall_confidence"]


def test_custom_projection_renames_and_normalizes():
    inputs = {
        "recruiter_csv": {
            "name": "Alicia Chen",
            "email": "alicia.chen@example.com",
            "phone": "(415) 555-0142",
            "title": "Senior Software Engineer"
        },
        "github_api": {
            "name": "Alicia C.",
            "github_url": "https://github.com/alicia",
            "languages": ["python", "java"]
        }
    }
    config = {
        "fields": [
            {"path": "full_name", "type": "string", "required": True},
            {"path": "primary_email", "from": "emails[0]", "type": "string", "required": True},
            {"path": "phone", "from": "phones[0]", "type": "string", "normalize": "E164"},
            {"path": "skills", "from": "skills[].name", "type": "string[]", "normalize": "canonical"}
        ],
        "include_confidence": True,
        "on_missing": "null"
    }

    result = CandidateTransformer(config).transform(inputs)

    assert result["full_name"] == "Alicia Chen"
    assert result["primary_email"] == "alicia.chen@example.com"
    assert result["phone"] == "+14155550142"
    assert result["skills"] == ["Python", "Java"]
    assert "_confidence" in result
