from pydantic import BaseModel, ConfigDict


class ModeloContrato(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        serialize_by_alias=True,
        from_attributes=True,
    )
