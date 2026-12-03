from pydantic import BaseModel,EmailStr,Field,model_validator
from typing import Optional,Dict,List
from core.data_formats.typ_dicts.customer_typdict import CustomerAddressTypDict
from core.data_formats.enums.customer_enums import CustomerCreditHistoryEnums,CustomerOutstandingAddEnums,CustomerOutstandingClearedPaymentMethods,PaymentMethodsEnums
from hyperlocal_platform.core.enums.timezone_enum import TimeZoneEnum
from .custom_types import CustomerContactInfosType,CustomerCreditInfosType,CustomerLocationInfosType,CustomerOutstandingInfosType,CustomerClearedInfosType,CustomerPaymentInfosType,CustomerUpdateCreditInfosType




# Writable Schemas
class CreateCustomerSchema(BaseModel):
    shop_id:str
    name:str
    contact_infos:CustomerContactInfosType
    credit_infos:Optional[CustomerCreditInfosType]=None
    location_infos:CustomerLocationInfosType
    can_have_credit:bool
    custom_fields:Optional[dict]={}


class UpdateCustomerSchema(BaseModel):
    id:str
    shop_id:str
    name:Optional[str]=None
    contact_infos:Optional[CustomerContactInfosType]=None
    credit_infos:Optional[CustomerUpdateCreditInfosType]=None
    location_infos:Optional[CustomerLocationInfosType]=None
    can_have_credit:bool
    custom_fields:Optional[dict]=None


class DeleteCustomerSchema(BaseModel):
    id:str
    shop_id:str


class CreateCustomerOutstandingSchema(BaseModel):
    id: Optional[str] = None
    customer_id: Optional[str] = None
    shop_id: str
    outstanding_infos: CustomerOutstandingInfosType
    type: CustomerOutstandingAddEnums
    payment_infos: Optional[List[dict]] = None
    cleared_amount: Optional[float] = None
    total_amount: Optional[float] = None
    entity_name: Optional[str] = None
    entity_id: Optional[str] = None
    invoice_no: Optional[str] = None
    payment_method: Optional[str] = None
    notes: Optional[str] = None
    is_initial: Optional[bool] = None

    @model_validator(mode="before")
    @classmethod
    def populate_id(cls, data):
        if isinstance(data, dict):
            if "customer_id" in data and ("id" not in data or not data["id"]):
                data["id"] = data["customer_id"]
            elif "id" in data and ("customer_id" not in data or not data["customer_id"]):
                data["customer_id"] = data["id"]
        return data


class CreateCustomerOutstandingClearedSchema(BaseModel):
    shop_id: str
    id: Optional[str] = None
    customer_id: Optional[str] = None
    payment_infos: List[CustomerPaymentInfosType]
    notes: Optional[str] = None
    entity_id: Optional[str] = None
    entity_name: Optional[str] = None
    invoice_no: Optional[str] = None
    additional_infos: Optional[dict] = None

    @model_validator(mode="before")
    @classmethod
    def populate_id(cls, data):
        if isinstance(data, dict):
            if "customer_id" in data and ("id" not in data or not data["id"]):
                data["id"] = data["customer_id"]
            elif "id" in data and ("customer_id" not in data or not data["customer_id"]):
                data["customer_id"] = data["id"]
        return data



# Fetchable Schemas
class GetAllCustomerSchema(BaseModel):
    query:str=Field(default="",alias="q")
    limit:int=Field(default=10,le=1000)
    offset:int=Field(default=1)
    from_date:Optional[str]=None
    to_date:Optional[str]=None
    has_outstanding:Optional[bool]=None
    exclude_outstanding:Optional[bool]=None
    exclude_outstatings:Optional[bool]=None
    exclude_outstaitng:Optional[bool]=None
    exclude_outstating:Optional[bool]=None
    exclude_outstanding_customers:Optional[bool]=None
    exclude_with_outstanding:Optional[bool]=None
    exclude_non_outstanding:Optional[bool]=None
    exclude_non_outstandings:Optional[bool]=None
    exclude_non_outstating:Optional[bool]=None
    exclude_no_outstanding:Optional[bool]=None
    exclude_zero_outstanding:Optional[bool]=None
    exclude_without_outstanding:Optional[bool]=None
    include_meta:Optional[bool]=False


class GetCustomerByShopIdSchema(BaseModel):
    shop_id:str
    query:str=Field(default="",alias="q")
    limit:int=Field(default=10,le=1000)
    offset:int=Field(default=1)
    from_date:Optional[str]=None
    to_date:Optional[str]=None
    has_outstanding:Optional[bool]=None
    exclude_outstanding:Optional[bool]=None
    exclude_outstatings:Optional[bool]=None
    exclude_outstaitng:Optional[bool]=None
    exclude_outstating:Optional[bool]=None
    exclude_outstanding_customers:Optional[bool]=None
    exclude_with_outstanding:Optional[bool]=None
    exclude_non_outstanding:Optional[bool]=None
    exclude_non_outstandings:Optional[bool]=None
    exclude_non_outstating:Optional[bool]=None
    exclude_no_outstanding:Optional[bool]=None
    exclude_zero_outstanding:Optional[bool]=None
    exclude_without_outstanding:Optional[bool]=None
    include_meta:Optional[bool]=False


class GetCustomerByIdSchema(BaseModel):
    id:str
    shop_id:str


# 
class GetAllCustomerOutstClearedSchema(BaseModel):
    query:str=Field(default="",alias="q")
    limit:int=Field(default=10,le=1000)
    offset:int=Field(default=1)
    from_date:Optional[str]=None
    to_date:Optional[str]=None


class GetCustomerOutstClearedByShopIdSchema(BaseModel):
    shop_id:str
    query:str=Field(default="",alias="q")
    limit:int=Field(default=10,le=1000)
    offset:int=Field(default=1)
    from_date:Optional[str]=None
    to_date:Optional[str]=None


class GetCustomerOutstClearedByIdSchema(BaseModel):
    id:str
    shop_id:str
