"""Versioned extraction contracts. Source text cannot alter the schema."""
import hashlib
import json
from pathlib import Path

MODALITIES=("explicit_metadata","reported_activity","stated_mission","future_plan","third_party","negated","other")
BUILTINS={
    "general":{
        "description":"Extract only clearly attributed, relevant facts; leave unknowns absent.",
        "fields":{
            "title":"Title of this work, not a cited publication.",
            "author":"Named author of this work; do not infer from publisher.",
            "publication_date":"Date of publication, not crawl date or observation period.",
            "publisher":"Institution publishing the work.",
            "research_topic":"Topic actually investigated, not incidental mention.",
            "research_geography":"Location studied, not headquarters or incidental mention.",
            "research_activity":"Research actually conducted by the named subject.",
            "studies":"Research subject of the named institution.",
            "partnership":"Explicit partner; does not establish funding.",
            "funding":"Explicit funding relationship, with correct direction.",
            "methodology":"Stated research method.",
            "recommendation":"Recommendation attributed to its author."
        }},
    "publication":{
        "description":"Document the current publication. Exclude references and metadata of other works.",
        "fields":{
            "title":"Exact title of the current work.",
            "author":"Author of current work; one author per claim.",
            "affiliation":"Author's stated affiliation; subject is the author.",
            "publisher":"Publisher, distinct from funder.",
            "publication_date":"Publication date or year as stated.",
            "document_type":"Explicit type, e.g. working paper, policy brief, report.",
            "doi":"DOI of this work only; omit cited DOIs.",
            "research_topic":"Primary substantive research topic.",
            "research_geography":"Geography studied, not author affiliation.",
            "observation_period":"Period represented by data, distinct from publication date.",
            "methodology":"Research method actually used.",
            "data_source":"Dataset used, not merely mentioned.",
            "finding":"Finding attributed to this work; preserve hedging.",
            "recommendation":"Policy recommendation made by authors.",
            "funder":"Explicit funder of this work, not a partner."
        }},
    "institution":{
        "description":"Identify attributed institutional activities; separate observed activity, mission, future plans and third-party activities.",
        "fields":{
            "research_activity":"Research conducted by subject; distinguish participation from production.",
            "research_topic":"Substantive topic of subject's own research.",
            "research_geography":"Location researched by subject.",
            "training":"Training provided by subject.",
            "event":"Event organised by subject; do not equate attendance with organisation.",
            "partnership":"Explicit collaboration.",
            "funding_received":"Subject is recipient; value identifies funder.",
            "funding_provided":"Subject is funder; value identifies recipient.",
            "headquarters":"Location of subject's headquarters.",
            "legal_status":"Explicit legal or institutional status.",
            "institutional_dependence":"Explicit organisational dependence or affiliation.",
            "programme":"Programme operated by subject.",
            "mission":"Stated objective, not evidence of completed activities."
        }}
}

def load_profile(name="general"):
    if name in BUILTINS:
        data={"name":name,**BUILTINS[name]}
    else:
        data=json.loads(Path(name).read_text(encoding="utf-8"))
    if not isinstance(data,dict) or set(data)!={"name","description","fields"}:
        raise ValueError("Profile requires exactly name, description, fields")
    if not all(isinstance(data[k],str) and data[k].strip() for k in ("name","description")):
        raise ValueError("Invalid profile name or description")
    fields=data["fields"]
    if not isinstance(fields,dict) or not fields or len(fields)>100:
        raise ValueError("Profile needs 1–100 fields")
    if not all(isinstance(k,str) and k.isidentifier() and isinstance(v,str) and v.strip() for k,v in fields.items()):
        raise ValueError("Invalid predicate or description")
    return data

def fingerprint(profile):
    return hashlib.sha256(json.dumps(profile,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]

def validate_claim(claim,profile):
    if not isinstance(claim,dict) or set(claim)!={"subject","predicate","value","modality","quote"}:
        raise ValueError("Unexpected claim fields")
    if not all(isinstance(v,str) and v.strip() for v in claim.values()):
        raise ValueError("Claim fields must be nonempty strings")
    if claim["predicate"] not in profile["fields"]:
        raise ValueError("Predicate outside extraction profile")
    if claim["modality"] not in MODALITIES:
        raise ValueError("Invalid modality")
