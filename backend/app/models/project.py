from pydantic import BaseModel, ConfigDict


class Project(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str = ""
    collection_name: str
    created_at: str
    document_count: int = 0
    last_indexed_at: str | None = None
