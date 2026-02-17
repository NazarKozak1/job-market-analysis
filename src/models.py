# src/models.py
from typing import Optional
from dataclasses import dataclass, asdict, field
from datetime import datetime


@dataclass
class JobItem:
    """Represents a single job posting entity with its metadata."""
    job_title: Optional[str] = None
    job_description: Optional[str] = None
    company_name: Optional[str] = None
    source: Optional[str] = None
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self):
        return asdict(self)