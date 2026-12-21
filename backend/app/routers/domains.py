from __future__ import annotations

from fastapi import APIRouter

from app.domain_taxonomy import list_research_domains
from app.schemas import DomainSchema, DomainsResponse

router = APIRouter(tags=["domains"])


@router.get("/domains", response_model=DomainsResponse)
def get_research_domains() -> DomainsResponse:
    domains = [
        DomainSchema(
            id=d["id"],
            name=d["name"],
            description=d["description"],
            subdomains=d["subdomains"],
            openalex_label=d["openalex_label"],
        )
        for d in list_research_domains()
    ]
    return DomainsResponse(domains=domains)
