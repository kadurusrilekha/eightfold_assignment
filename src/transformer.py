import re
from typing import Any, Dict, List, Optional


class CandidateTransformer:
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self._source_priority = {
            "recruiter_csv": 3,
            "ats_json": 3,
            "github_api": 2,
            "linkedin_profile": 2,
            "resume_text": 1,
            "recruiter_notes": 1,
        }

    def transform(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        canonical = self._build_canonical(inputs)
        return self._project(canonical)

    def _build_canonical(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(inputs, dict):
            inputs = {}

        record: Dict[str, Any] = {
            "candidate_id": inputs.get("candidate_id"),
            "full_name": None,
            "emails": [],
            "phones": [],
            "location": {"city": None, "region": None, "country": None},
            "links": {"linkedin": None, "github": None, "portfolio": None, "other": []},
            "headline": None,
            "years_experience": None,
            "skills": [],
            "experience": [],
            "education": [],
            "provenance": [],
            "overall_confidence": 0.0,
        }

        for source_name, source_data in inputs.items():
            if source_name == "candidate_id":
                continue
            if source_name == "recruiter_csv":
                self._merge_recruiter_csv(record, source_data, source_name)
            elif source_name == "ats_json":
                self._merge_ats_json(record, source_data, source_name)
            elif source_name == "github_api":
                self._merge_github_api(record, source_data, source_name)
            elif source_name == "linkedin_profile":
                self._merge_linkedin(record, source_data, source_name)
            elif source_name == "resume_text":
                self._merge_resume_text(record, source_data, source_name)
            elif source_name == "recruiter_notes":
                self._merge_recruiter_notes(record, source_data, source_name)

        self._finalize(record)
        return record

    def _merge_recruiter_csv(self, record: Dict[str, Any], data: Any, source_name: str) -> None:
        if not isinstance(data, dict):
            return
        self._set_scalar(record, "full_name", data.get("name"), source_name)
        self._add_email(record, data.get("email"), source_name)
        self._add_phone(record, data.get("phone"), source_name)
        self._set_scalar(record, "headline", data.get("title"), source_name)
        self._set_scalar(record, "years_experience", data.get("years_experience"), source_name)

    def _merge_ats_json(self, record: Dict[str, Any], data: Any, source_name: str) -> None:
        if not isinstance(data, dict):
            return
        self._set_scalar(record, "full_name", data.get("candidateName"), source_name)
        self._add_email(record, data.get("emailAddress"), source_name)
        self._add_phone(record, data.get("phoneNumber"), source_name)
        self._set_scalar(record, "headline", data.get("jobTitle"), source_name)
        self._set_location(record, data.get("city"), None, data.get("country"), source_name)

    def _merge_github_api(self, record: Dict[str, Any], data: Any, source_name: str) -> None:
        if not isinstance(data, dict):
            return
        self._set_scalar(record, "full_name", data.get("name"), source_name)
        self._add_link(record, "github", data.get("github_url"), source_name)
        if data.get("bio"):
            self._set_scalar(record, "headline", data.get("bio"), source_name)
        for skill in data.get("languages", []) or []:
            self._add_skill(record, skill, 0.72, source_name)

    def _merge_linkedin(self, record: Dict[str, Any], data: Any, source_name: str) -> None:
        if not isinstance(data, dict):
            return
        self._set_scalar(record, "full_name", data.get("name"), source_name)
        self._add_link(record, "linkedin", data.get("linkedin_url"), source_name)
        self._set_scalar(record, "headline", data.get("headline"), source_name)
        location = data.get("location") or {}
        self._set_location(record, location.get("city"), location.get("region"), location.get("country"), source_name)
        for exp in data.get("experience", []) or []:
            self._add_experience(record, exp, source_name)
        for edu in data.get("education", []) or []:
            self._add_education(record, edu, source_name)

    def _merge_resume_text(self, record: Dict[str, Any], data: Any, source_name: str) -> None:
        if isinstance(data, dict):
            text = data.get("text") or ""
        elif isinstance(data, str):
            text = data
        else:
            return
        self._parse_text(record, text, source_name)

    def _merge_recruiter_notes(self, record: Dict[str, Any], data: Any, source_name: str) -> None:
        if isinstance(data, dict):
            text = data.get("text") or ""
        elif isinstance(data, str):
            text = data
        else:
            return
        self._parse_text(record, text, source_name)

    def _parse_text(self, record: Dict[str, Any], text: str, source_name: str) -> None:
        if not text:
            return
        name_match = re.search(r"\b([A-Z][a-z]+)\s+([A-Z][a-z]+)\b", text)
        if name_match and not record["full_name"]:
            self._set_scalar(record, "full_name", f"{name_match.group(1)} {name_match.group(2)}", source_name)
        for email in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text):
            self._add_email(record, email, source_name)
        for phone in re.findall(r"\+?[0-9][0-9 .()-]{7,}[0-9]", text):
            self._add_phone(record, phone, source_name)
        for skill in ["Python", "SQL", "AWS", "Docker", "React", "Machine Learning", "Java"]:
            if skill.lower() in text.lower():
                self._add_skill(record, skill, 0.6, source_name)

    def _finalize(self, record: Dict[str, Any]) -> None:
        if record.get("full_name") is None:
            record["full_name"] = None
        record["emails"] = [email for email in record.get("emails", []) if email]
        record["phones"] = [phone for phone in record.get("phones", []) if phone]
        record["experience"] = sorted(record.get("experience", []), key=lambda item: item.get("start") or "")
        record["education"] = sorted(record.get("education", []), key=lambda item: item.get("end") or "")
        if record["location"].get("country"):
            record["location"]["country"] = self._canonical_country(record["location"]["country"])
        if not record.get("years_experience"):
            record["years_experience"] = None
        record["overall_confidence"] = self._compute_overall_confidence(record)

    def _project(self, canonical: Dict[str, Any]) -> Dict[str, Any]:
        config = self.config or {}
        fields = config.get("fields", [])
        if not fields:
            return canonical

        projected: Dict[str, Any] = {}
        for field in fields:
            path = field.get("path")
            from_path = field.get("from")
            value = self._resolve_path(canonical, from_path or path)
            if value is None and field.get("required"):
                if config.get("on_missing") == "error":
                    raise ValueError(f"Missing required field: {path}")
                if config.get("on_missing") == "omit":
                    continue
            if value is None:
                projected[path] = None
            else:
                projected[path] = self._normalize_value(value, field.get("normalize"))

        self._validate_projection(projected, fields)
        if config.get("include_confidence"):
            projected["_confidence"] = canonical.get("overall_confidence")
        if config.get("include_provenance"):
            projected["_provenance"] = canonical.get("provenance")
        return projected

    def _validate_projection(self, projected: Dict[str, Any], fields: List[Dict[str, Any]]) -> None:
        for field in fields:
            path = field.get("path")
            value = projected.get(path)
            if value is None:
                continue
            type_name = field.get("type")
            if type_name == "string" and not isinstance(value, str):
                raise ValueError(f"Expected string for {path}")
            if type_name == "string[]" and not isinstance(value, list):
                raise ValueError(f"Expected list for {path}")
            if type_name == "string[]" and any(not isinstance(item, str) for item in value):
                raise ValueError(f"Expected string items for {path}")
            if type_name == "object" and not isinstance(value, dict):
                raise ValueError(f"Expected object for {path}")
            if type_name == "object[]" and not isinstance(value, list):
                raise ValueError(f"Expected object list for {path}")

    def _resolve_path(self, data: Any, path: Optional[str]) -> Any:
        if not path:
            return None

        def resolve(current: Any, tokens: List[str]) -> Any:
            if not tokens:
                return current
            token = tokens[0]
            if token.endswith("[]"):
                key = token[:-2]
                if isinstance(current, dict):
                    current = current.get(key)
                elif not isinstance(current, list):
                    return None
                if not isinstance(current, list):
                    return None
                if not current:
                    return []
                return [resolve(item, tokens[1:]) for item in current]

            if "[" in token and token.endswith("]"):
                base, index_text = token[:-1].split("[", 1)
                if isinstance(current, dict):
                    current = current.get(base)
                else:
                    current = None
                if not isinstance(current, list):
                    return None
                index = int(index_text) if index_text.isdigit() else None
                if index is None or not 0 <= index < len(current):
                    return None
                return resolve(current[index], tokens[1:])

            if isinstance(current, dict):
                return resolve(current.get(token), tokens[1:])
            return None

        return resolve(data, path.split("."))

    def _normalize_value(self, value: Any, normalize: Optional[str]) -> Any:
        if normalize == "E164" and isinstance(value, str):
            return self._normalize_phone(value)
        if normalize == "canonical" and isinstance(value, list):
            return [self._canonical_skill_name(item) for item in value]
        return value

    def _set_scalar(self, record: Dict[str, Any], field: str, value: Any, source_name: str) -> None:
        if not value:
            return
        priority = self._source_priority.get(source_name, 0)
        current_value = record.get(field)
        current_priority = self._field_priority(record, field)
        if current_value is None or priority > current_priority:
            record[field] = value
            self._record_provenance(record, field, source_name, "value")
        elif priority == current_priority and not current_value and field in {"full_name", "headline"}:
            record[field] = value
            self._record_provenance(record, field, source_name, "value")

    def _set_location(self, record: Dict[str, Any], city: Any, region: Any, country: Any, source_name: str) -> None:
        location = record["location"]
        if city and not location.get("city"):
            location["city"] = city
            self._record_provenance(record, "location.city", source_name, "value")
        if region and not location.get("region"):
            location["region"] = region
            self._record_provenance(record, "location.region", source_name, "value")
        if country and not location.get("country"):
            location["country"] = country
            self._record_provenance(record, "location.country", source_name, "value")

    def _field_priority(self, record: Dict[str, Any], field: str) -> int:
        for item in record.get("provenance", []):
            if item.get("field") == field:
                return self._source_priority.get(item.get("source"), 0)
        return 0

    def _add_email(self, record: Dict[str, Any], value: Any, source_name: str) -> None:
        normalized = (value or "").strip().lower()
        if not normalized:
            return
        if normalized not in record["emails"]:
            record["emails"].append(normalized)
            self._record_provenance(record, "emails", source_name, "value")

    def _add_phone(self, record: Dict[str, Any], value: Any, source_name: str) -> None:
        normalized = self._normalize_phone(value)
        if not normalized:
            return
        if normalized not in record["phones"]:
            record["phones"].append(normalized)
            self._record_provenance(record, "phones", source_name, "value")

    def _add_link(self, record: Dict[str, Any], kind: str, value: Any, source_name: str) -> None:
        if not value:
            return
        links = record["links"]
        if kind == "linkedin" and not links.get("linkedin"):
            links["linkedin"] = value
        elif kind == "github" and not links.get("github"):
            links["github"] = value
        elif kind == "portfolio" and not links.get("portfolio"):
            links["portfolio"] = value
        else:
            if value not in links["other"]:
                links["other"].append(value)
        self._record_provenance(record, f"links.{kind}", source_name, "value")

    def _add_skill(self, record: Dict[str, Any], skill_name: str, confidence: float, source_name: str) -> None:
        name = self._canonical_skill_name(skill_name)
        if any(item["name"] == name for item in record.get("skills", [])):
            return
        record["skills"].append({"name": name, "confidence": confidence, "sources": [source_name]})
        self._record_provenance(record, "skills", source_name, "value")

    def _add_experience(self, record: Dict[str, Any], exp: Dict[str, Any], source_name: str) -> None:
        if not exp:
            return
        record_exp = {
            "company": exp.get("company") or exp.get("organization") or None,
            "title": exp.get("title") or exp.get("role") or None,
            "start": self._normalize_date(exp.get("start")),
            "end": self._normalize_date(exp.get("end")),
            "summary": exp.get("summary") or None,
        }
        record["experience"].append(record_exp)
        self._record_provenance(record, "experience", source_name, "value")

    def _add_education(self, record: Dict[str, Any], edu: Dict[str, Any], source_name: str) -> None:
        if not edu:
            return
        record_edu = {
            "institution": edu.get("institution") or edu.get("school") or None,
            "degree": edu.get("degree") or None,
            "field": edu.get("field") or None,
            "end_year": edu.get("end_year") or None,
        }
        record["education"].append(record_edu)
        self._record_provenance(record, "education", source_name, "value")

    def _normalize_phone(self, value: Any) -> Optional[str]:
        if not value:
            return None
        digits = re.sub(r"\D", "", str(value))
        if len(digits) == 10:
            return f"+1{digits}"
        if len(digits) == 11 and digits.startswith("1"):
            return f"+{digits}"
        if len(digits) > 10:
            return f"+{digits}"
        return None

    def _normalize_date(self, value: Any) -> Optional[str]:
        if not value:
            return None
        if isinstance(value, str):
            value = value.strip()
            if re.fullmatch(r"\d{4}-\d{2}", value):
                return value
            if re.fullmatch(r"\d{4}", value):
                return f"{value}-01"
        return None

    def _canonical_country(self, value: Any) -> str:
        country = (value or "").strip().upper()
        mapping = {"UNITED STATES": "US", "USA": "US", "U.S.": "US", "CANADA": "CA", "GB": "GB", "UK": "GB"}
        return mapping.get(country, country[:2] if len(country) > 1 else country)

    def _canonical_skill_name(self, name: str) -> str:
        mapping = {
            "python": "Python",
            "java": "Java",
            "sql": "SQL",
            "aws": "AWS",
            "docker": "Docker",
            "react": "React",
            "machine learning": "Machine Learning",
        }
        return mapping.get((name or "").strip().lower(), (name or "").strip().title())

    def _record_provenance(self, record: Dict[str, Any], field: str, source_name: str, method: str) -> None:
        if not field:
            return
        record.setdefault("provenance", []).append({"field": field, "source": source_name, "method": method})

    def _compute_overall_confidence(self, record: Dict[str, Any]) -> float:
        if record.get("provenance"):
            score = 0.0
            for item in record["provenance"]:
                source_name = item.get("source")
                if source_name in {"recruiter_csv", "ats_json"}:
                    score += 0.95
                elif source_name in {"github_api", "linkedin_profile"}:
                    score += 0.8
                else:
                    score += 0.6
            return round(score / len(record["provenance"]), 2)
        return 0.0
