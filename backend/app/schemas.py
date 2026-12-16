from datetime import datetime
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, computed_field, field_validator


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


# ---------- Fields ----------


class FieldBase(BaseModel):
    name: str
    acres: Optional[Decimal] = None
    soil_type: Optional[str] = None
    notes: Optional[str] = None


class FieldCreate(FieldBase):
    pass


class FieldUpdate(BaseModel):
    name: Optional[str] = None
    acres: Optional[Decimal] = None
    soil_type: Optional[str] = None
    notes: Optional[str] = None


class FieldOut(FieldBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Machines ----------


class MachineBase(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    name: str
    model_year: Optional[int] = None
    serial_number: Optional[str] = None
    hours: Optional[Decimal] = None


class MachineCreate(MachineBase):
    pass


class MachineUpdate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    name: Optional[str] = None
    model_year: Optional[int] = None
    serial_number: Optional[str] = None
    hours: Optional[Decimal] = None


class MachineOut(MachineBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Crops ----------


class CropBase(BaseModel):
    field_id: Optional[int] = None
    year: int
    crop: Optional[str] = None
    variety: Optional[str] = None
    seeded_date: Optional[str] = None
    harvested_date: Optional[str] = None
    bushels_per_acre: Optional[Decimal] = None
    total_bushels: Optional[Decimal] = None
    notes: Optional[str] = None


class CropCreate(CropBase):
    pass


class CropUpdate(BaseModel):
    field_id: Optional[int] = None
    year: Optional[int] = None
    crop: Optional[str] = None
    variety: Optional[str] = None
    seeded_date: Optional[str] = None
    harvested_date: Optional[str] = None
    bushels_per_acre: Optional[Decimal] = None
    total_bushels: Optional[Decimal] = None
    notes: Optional[str] = None


class CropOut(CropBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Inputs ----------


class InputBase(BaseModel):
    field_id: Optional[int] = None
    year: int
    date: Optional[str] = None
    type: Optional[str] = None
    product: Optional[str] = None
    rate_per_acre: Optional[str] = None
    total_amount: Optional[str] = None
    cost: Optional[Decimal] = None
    notes: Optional[str] = None


class InputCreate(InputBase):
    pass


class InputUpdate(BaseModel):
    field_id: Optional[int] = None
    year: Optional[int] = None
    date: Optional[str] = None
    type: Optional[str] = None
    product: Optional[str] = None
    rate_per_acre: Optional[str] = None
    total_amount: Optional[str] = None
    cost: Optional[Decimal] = None
    notes: Optional[str] = None


class InputOut(InputBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Sprays ----------


class SprayBase(BaseModel):
    field_id: Optional[int] = None
    year: int
    date: Optional[str] = None
    crop: Optional[str] = None
    products: Optional[str] = None
    acres: Optional[Decimal] = None
    wind: Optional[str] = None
    temp: Optional[str] = None
    operator: Optional[str] = None
    notes: Optional[str] = None


class SprayCreate(SprayBase):
    pass


class SprayUpdate(BaseModel):
    field_id: Optional[int] = None
    year: Optional[int] = None
    date: Optional[str] = None
    crop: Optional[str] = None
    products: Optional[str] = None
    acres: Optional[Decimal] = None
    wind: Optional[str] = None
    temp: Optional[str] = None
    operator: Optional[str] = None
    notes: Optional[str] = None


class SprayOut(SprayBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Maintenance ----------


class MaintenanceBase(BaseModel):
    machine_id: Optional[int] = None
    year: int
    date: Optional[str] = None
    type: Optional[str] = None
    description: Optional[str] = None
    parts: Optional[str] = None
    cost: Optional[Decimal] = None
    done_by: Optional[str] = None


class MaintenanceCreate(MaintenanceBase):
    pass


class MaintenanceUpdate(BaseModel):
    machine_id: Optional[int] = None
    year: Optional[int] = None
    date: Optional[str] = None
    type: Optional[str] = None
    description: Optional[str] = None
    parts: Optional[str] = None
    cost: Optional[Decimal] = None
    done_by: Optional[str] = None


class MaintenanceOut(MaintenanceBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ---------- Weather: Rain ----------


class RainBase(BaseModel):
    year: int
    date: Optional[str] = None
    month: Optional[int] = None
    mm: Optional[Decimal] = None
    notes: Optional[str] = None


class RainCreate(RainBase):
    pass


class RainUpdate(BaseModel):
    year: Optional[int] = None
    date: Optional[str] = None
    month: Optional[int] = None
    mm: Optional[Decimal] = None
    notes: Optional[str] = None


class RainOut(RainBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None


# ---------- Weather: Frost ----------


class FrostBase(BaseModel):
    year: int
    date: Optional[str] = None
    type: Optional[str] = None
    temp_c: Optional[Decimal] = None
    notes: Optional[str] = None


class FrostCreate(FrostBase):
    pass


class FrostUpdate(BaseModel):
    year: Optional[int] = None
    date: Optional[str] = None
    type: Optional[str] = None
    temp_c: Optional[Decimal] = None
    notes: Optional[str] = None


class FrostOut(FrostBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None


# ---------- Weather: Hail ----------


class HailBase(BaseModel):
    year: int
    date: Optional[str] = None
    severity: Optional[str] = None
    notes: Optional[str] = None


class HailCreate(HailBase):
    pass


class HailUpdate(BaseModel):
    year: Optional[int] = None
    date: Optional[str] = None
    severity: Optional[str] = None
    notes: Optional[str] = None


class HailOut(HailBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None


# ---------- Crop inventory (AFSC AgriStability Crop Inventory Worksheet) ----------

InventoryUnit = Literal["bu", "MT", "t", "lb"]

# Rows whose computed ending inventory is within this many units of the entered
# ending inventory are treated as balanced (allows for rounding on the form).
INVENTORY_BALANCE_TOLERANCE = Decimal(1)


def _required_text(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must not be blank")
    return value


class CropInventoryBase(BaseModel):
    crop_year: int
    crop: str
    grade: Optional[str] = None
    contract: Optional[bool] = None
    unit: InventoryUnit = "bu"
    acres: Optional[Decimal] = None
    irrigated: Optional[bool] = None
    yield_per_acre: Optional[Decimal] = None
    starting_inventory: Optional[Decimal] = None
    quantity_produced: Optional[Decimal] = None
    landlord_share: Optional[Decimal] = None
    purchases: Optional[Decimal] = None
    sales: Optional[Decimal] = None
    amount_fed: Optional[Decimal] = None
    seed_used: Optional[Decimal] = None
    ending_inventory: Optional[Decimal] = None
    ending_fmv: Optional[Decimal] = None
    notes: Optional[str] = None


class CropInventoryCreate(CropInventoryBase):
    @field_validator("crop")
    @classmethod
    def _crop_not_blank(cls, v: str) -> str:
        return _required_text(v)


class CropInventoryUpdate(BaseModel):
    crop_year: Optional[int] = None
    crop: Optional[str] = None
    grade: Optional[str] = None
    contract: Optional[bool] = None
    unit: Optional[InventoryUnit] = None
    acres: Optional[Decimal] = None
    irrigated: Optional[bool] = None
    yield_per_acre: Optional[Decimal] = None
    starting_inventory: Optional[Decimal] = None
    quantity_produced: Optional[Decimal] = None
    landlord_share: Optional[Decimal] = None
    purchases: Optional[Decimal] = None
    sales: Optional[Decimal] = None
    amount_fed: Optional[Decimal] = None
    seed_used: Optional[Decimal] = None
    ending_inventory: Optional[Decimal] = None
    ending_fmv: Optional[Decimal] = None
    notes: Optional[str] = None

    @field_validator("crop_year", "crop", "unit")
    @classmethod
    def _not_null(cls, v):
        # These columns are NOT NULL: omit them to leave unchanged, but never send null.
        if v is None:
            raise ValueError("cannot be null; omit the key to leave it unchanged")
        return _required_text(v) if isinstance(v, str) else v


class CropInventoryOut(CropInventoryBase, ORMBase):
    # Stored values are returned as entered; `unit` is plain text here so a row stored
    # with any value still serialises.
    unit: str = "bu"
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @computed_field
    @property
    def computed_ending_inventory(self) -> Decimal:
        """starting + produced − landlord share + purchases − sales − fed − seed (blanks = 0)."""
        z = lambda v: v if v is not None else Decimal(0)  # noqa: E731
        return (
            z(self.starting_inventory)
            + z(self.quantity_produced)
            - z(self.landlord_share)
            + z(self.purchases)
            - z(self.sales)
            - z(self.amount_fed)
            - z(self.seed_used)
        )

    @computed_field
    @property
    def balance_difference(self) -> Decimal:
        """Entered ending inventory minus computed ending inventory (blank ending = 0)."""
        ending = self.ending_inventory if self.ending_inventory is not None else Decimal(0)
        return ending - self.computed_ending_inventory

    @computed_field
    @property
    def balanced(self) -> bool:
        return abs(self.balance_difference) <= INVENTORY_BALANCE_TOLERANCE


class InventoryYearSummaryBase(BaseModel):
    crop_year: int
    total_acres_farmed: Optional[Decimal] = None
    crop_share_acres: Optional[Decimal] = None
    unseedable_acres: Optional[Decimal] = None
    notes: Optional[str] = None


class InventoryYearSummaryCreate(InventoryYearSummaryBase):
    pass


class InventoryYearSummaryUpdate(BaseModel):
    crop_year: Optional[int] = None
    total_acres_farmed: Optional[Decimal] = None
    crop_share_acres: Optional[Decimal] = None
    unseedable_acres: Optional[Decimal] = None
    notes: Optional[str] = None

    @field_validator("crop_year")
    @classmethod
    def _year_not_null(cls, v):
        if v is None:
            raise ValueError("cannot be null; omit the key to leave it unchanged")
        return v


class InventoryYearSummaryOut(InventoryYearSummaryBase, ORMBase):
    id: int
    farm_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CropNameMapCreate(BaseModel):
    inventory_crop: str
    record_crop: str

    @field_validator("inventory_crop", "record_crop")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        return _required_text(v)


class CropNameMapOut(ORMBase):
    id: int
    farm_id: Optional[int] = None
    inventory_crop: str
    record_crop: str
    created_at: Optional[datetime] = None


class FieldCrossCheckRow(BaseModel):
    crop: str
    inventory_acres: Optional[Decimal] = None
    field_record_acres: Optional[Decimal] = None
    difference: Optional[Decimal] = None
    flagged: bool = False
    matched_record_crops: list[str] = []
    field_count: int = 0


class FieldCrossCheck(BaseModel):
    crop_year: int
    threshold_acres: Decimal
    rows: list[FieldCrossCheckRow]


# ---------- Field history ----------


class FieldYearHistory(BaseModel):
    year: int
    crops: list[CropOut] = []
    inputs: list[InputOut] = []
    sprays: list[SprayOut] = []
    total_cost: Decimal = Decimal(0)


class FieldHistory(BaseModel):
    field: FieldOut
    years: list[FieldYearHistory]


# ---------- Chat ----------


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    message: str
    action: str
    record: Optional[dict] = None
