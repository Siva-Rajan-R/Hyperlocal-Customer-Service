from models.repo_models.base_repo_model import BaseRepoModel
from ..models.customer_model import Customers,String,CustomerOutstandingClearedHistories
from ..main import AsyncSession
from sqlalchemy import select,update,delete,or_,and_,func,case,text,Float,literal
from sqlalchemy.dialects.postgresql import insert
from datetime import datetime, timezone
from schemas.v1.customer_schemas.db_schemas import CreateCustomerDbSchema,UpdateCustomerDbSchema,DeleteCustomerDbSchema,CreateCustomerOutstandingDbSchema,CreateCustomerOutstandingClearedDbSchema
from schemas.v1.customer_schemas.request_schemas import GetAllCustomerSchema,GetCustomerByIdSchema,GetCustomerByShopIdSchema,GetAllCustomerOutstClearedSchema,GetCustomerOutstClearedByIdSchema,GetCustomerOutstClearedByShopIdSchema
from typing import Optional
from hyperlocal_platform.core.decorators.db_session_handler_dec import start_db_transaction
from hyperlocal_platform.core.enums.timezone_enum import TimeZoneEnum
from core.decorators.error_handler_dec import catch_errors
from typing import Optional,List
from icecream import ic



class CustomerRepo:
    def __init__(self, session:AsyncSession):
        self.session=session
        self.customer_cols=(
            Customers.id,
            Customers.ui_id,
            Customers.shop_id,
            Customers.sequence_id,
            Customers.name,
            Customers.contact_infos,
            Customers.credit_infos,
            Customers.location_infos,
            Customers.outstanding_infos,
            Customers.can_have_credit,
            Customers.additional_infos,
            Customers.created_at,
            Customers.updated_at,
        )
        self.cust_out_hist_cols=(
            CustomerOutstandingClearedHistories.id,
            CustomerOutstandingClearedHistories.shop_id,
            CustomerOutstandingClearedHistories.customer_id,
            CustomerOutstandingClearedHistories.payment_infos,
            CustomerOutstandingClearedHistories.cleared_infos,
            CustomerOutstandingClearedHistories.additional_infos,
            CustomerOutstandingClearedHistories.created_at,
            CustomerOutstandingClearedHistories.updated_at
        )
        self.customer_cleared_his_cols = self.cust_out_hist_cols



    async def get_next_sequence(self, shop_id: str, start_from: int) -> int:
        seq_name = f"seq_customer_{shop_id.replace('-', '_').lower()}"
        await self.session.execute(text(f"CREATE SEQUENCE IF NOT EXISTS {seq_name} START WITH {start_from}"))
        res = await self.session.execute(text(f"SELECT nextval('{seq_name}')"))
        return res.scalar_one()

    async def create(self,data:CreateCustomerDbSchema) -> dict | None:
        stmt=(
            insert(
                Customers
            )
            .values(**data.model_dump(mode="json",exclude_none=True,exclude_unset=True))
            .returning(*self.customer_cols)
        )
        res=(await self.session.execute(stmt)).mappings().one_or_none()
        return res
    

    async def update(self,data:UpdateCustomerDbSchema) -> dict | None:
        stmt=(
            update(
                Customers
            )
            .where(
                and_(
                    Customers.id==data.id,
                    Customers.shop_id==data.shop_id
                )
            )
            .values(**data.model_dump(mode="json",exclude_none=True,exclude_unset=True,exclude=['id','shop_id']))
            .returning(*self.customer_cols)
        )

        res=(await self.session.execute(stmt)).mappings().one_or_none()
        if not res:
            fallback_stmt=(
                update(
                    Customers
                )
                .where(
                    Customers.id==data.id
                )
                .values(**data.model_dump(mode="json",exclude_none=True,exclude_unset=True,exclude=['id','shop_id']))
                .returning(*self.customer_cols)
            )
            res=(await self.session.execute(fallback_stmt)).mappings().one_or_none()
        return res
    

    async def delete(self,data:DeleteCustomerDbSchema):
        stmt=(
            delete(
                Customers
            )
            .where(
                Customers.id==data.id,
                Customers.shop_id==data.shop_id
            )
            .returning(*self.customer_cols)
        )

        res=(await self.session.execute(stmt)).mappings().all()

        return res
    

    async def add_outstanding(self,data:CreateCustomerOutstandingDbSchema)->dict | None:
        stmt=(
            update(
                Customers
            )
            .where(
                Customers.id==data.id,
                Customers.shop_id==data.shop_id
            )
            .values(
                outstanding_infos=data.outstanding_infos.model_dump(mode='json')
            )
            .returning(*self.customer_cols)
        )

        res=(await self.session.execute(stmt)).mappings().one_or_none()
        if not res:
            fallback_stmt=(
                update(
                    Customers
                )
                .where(
                    Customers.id==data.id
                )
                .values(
                    outstanding_infos=data.outstanding_infos.model_dump(mode='json')
                )
                .returning(*self.customer_cols)
            )
            res=(await self.session.execute(fallback_stmt)).mappings().one_or_none()
        return res
    

    async def clear_outstanding(self,data:CreateCustomerOutstandingClearedDbSchema):
        values_dict = data.model_dump(mode="json", exclude_none=True)
        if "id" in values_dict and not isinstance(values_dict["id"], int):
            values_dict.pop("id")
        stmt=(
            insert(
                CustomerOutstandingClearedHistories
            )
            .values(
                **values_dict
            )
            .returning(
                *self.customer_cleared_his_cols
            )
        )
        res=(await self.session.execute(stmt)).mappings().one_or_none()
        return res

    async def get(self,data:GetAllCustomerSchema) -> List[dict] | list:
        offset_val = data.offset if (data.offset is not None and data.offset > 0) else 1
        cursor = (offset_val - 1) * data.limit
        conds = []
        if data.query:
            search_term = f"%{data.query.strip()}%"
            conds.append(or_(
                Customers.id.ilike(search_term),
                Customers.ui_id.ilike(search_term),
                Customers.name.ilike(search_term),
                Customers.contact_infos['mobile_number'].astext.ilike(search_term),
                Customers.contact_infos['email'].astext.ilike(search_term)
            ))
        if getattr(data, 'from_date', None):
            try:
                from_dt = datetime.strptime(data.from_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                conds.append(Customers.created_at >= from_dt)
            except Exception:
                pass
        if getattr(data, 'to_date', None):
            try:
                to_date_str = data.to_date
                if len(to_date_str) <= 10:
                    to_date_str += ' 23:59:59'
                to_dt = datetime.strptime(to_date_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                conds.append(Customers.created_at <= to_dt)
            except Exception:
                pass

        amount_expr = func.coalesce(func.cast(Customers.outstanding_infos['amount'].astext, Float), 0.0)

        exclude_outstanding = getattr(data, 'exclude_outstanding', None)
        if exclude_outstanding is None:
            exclude_outstanding = (
                getattr(data, 'exclude_outstatings', None) or
                getattr(data, 'exclude_outstaitng', None) or
                getattr(data, 'exclude_outstating', None) or
                getattr(data, 'exclude_outstanding_customers', None) or
                getattr(data, 'exclude_with_outstanding', None)
            )
        is_ex_out = (str(exclude_outstanding).strip().lower() in ("true", "1", "yes")) if isinstance(exclude_outstanding, str) else bool(exclude_outstanding)

        exclude_non_outstanding = getattr(data, 'exclude_non_outstanding', None)
        if exclude_non_outstanding is None:
            exclude_non_outstanding = (
                getattr(data, 'exclude_non_outstandings', None) or
                getattr(data, 'exclude_non_outstating', None) or
                getattr(data, 'exclude_no_outstanding', None) or
                getattr(data, 'exclude_zero_outstanding', None) or
                getattr(data, 'exclude_without_outstanding', None)
            )
        is_ex_non_out = (str(exclude_non_outstanding).strip().lower() in ("true", "1", "yes")) if isinstance(exclude_non_outstanding, str) else bool(exclude_non_outstanding)

        if is_ex_out and is_ex_non_out:
            conds.append(literal(False))
        elif is_ex_out:
            conds.append(or_(Customers.outstanding_infos == None, amount_expr <= 0.0))
        elif is_ex_non_out:
            conds.append(and_(Customers.outstanding_infos != None, amount_expr > 0.0))
        elif getattr(data, 'has_outstanding', None) is not None:
            if (str(data.has_outstanding).strip().lower() in ("true", "1", "yes")) if isinstance(data.has_outstanding, str) else bool(data.has_outstanding):
                conds.append(and_(Customers.outstanding_infos != None, amount_expr > 0.0))
            else:
                conds.append(or_(Customers.outstanding_infos == None, amount_expr <= 0.0))

        stmt=(
            select(
                *self.customer_cols
            )
        )
        if conds:
            stmt = stmt.where(and_(*conds))
        
        stmt = stmt.order_by(Customers.created_at.desc(), Customers.id.asc()).offset(offset=cursor).limit(limit=data.limit)
        res=(await self.session.execute(stmt)).mappings().all()
        return res
    

    async def getby_shop_id(self,data:GetCustomerByShopIdSchema) -> List[dict] | list:
        offset_val = data.offset if (data.offset is not None and data.offset > 0) else 1
        cursor = (offset_val - 1) * data.limit
        shop_id_str = data.shop_id.strip()
        conds = [or_(Customers.shop_id == shop_id_str, func.lower(Customers.shop_id) == shop_id_str.lower())]
        if data.query:
            search_term = f"%{data.query.strip()}%"
            conds.append(or_(
                Customers.id.ilike(search_term),
                Customers.ui_id.ilike(search_term),
                Customers.name.ilike(search_term),
                Customers.contact_infos['mobile_number'].astext.ilike(search_term),
                Customers.contact_infos['email'].astext.ilike(search_term)
            ))
        if getattr(data, 'from_date', None):
            try:
                from_dt = datetime.strptime(data.from_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                conds.append(Customers.created_at >= from_dt)
            except Exception:
                pass
        if getattr(data, 'to_date', None):
            try:
                to_date_str = data.to_date
                if len(to_date_str) <= 10:
                    to_date_str += ' 23:59:59'
                to_dt = datetime.strptime(to_date_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                conds.append(Customers.created_at <= to_dt)
            except Exception:
                pass

        amount_expr = func.coalesce(func.cast(Customers.outstanding_infos['amount'].astext, Float), 0.0)

        exclude_outstanding = getattr(data, 'exclude_outstanding', None)
        if exclude_outstanding is None:
            exclude_outstanding = (
                getattr(data, 'exclude_outstatings', None) or
                getattr(data, 'exclude_outstaitng', None) or
                getattr(data, 'exclude_outstating', None) or
                getattr(data, 'exclude_outstanding_customers', None) or
                getattr(data, 'exclude_with_outstanding', None)
            )
        is_ex_out = (str(exclude_outstanding).strip().lower() in ("true", "1", "yes")) if isinstance(exclude_outstanding, str) else bool(exclude_outstanding)

        exclude_non_outstanding = getattr(data, 'exclude_non_outstanding', None)
        if exclude_non_outstanding is None:
            exclude_non_outstanding = (
                getattr(data, 'exclude_non_outstandings', None) or
                getattr(data, 'exclude_non_outstating', None) or
                getattr(data, 'exclude_no_outstanding', None) or
                getattr(data, 'exclude_zero_outstanding', None) or
                getattr(data, 'exclude_without_outstanding', None)
            )
        is_ex_non_out = (str(exclude_non_outstanding).strip().lower() in ("true", "1", "yes")) if isinstance(exclude_non_outstanding, str) else bool(exclude_non_outstanding)

        if is_ex_out and is_ex_non_out:
            conds.append(literal(False))
        elif is_ex_out:
            conds.append(or_(Customers.outstanding_infos == None, amount_expr <= 0.0))
        elif is_ex_non_out:
            conds.append(and_(Customers.outstanding_infos != None, amount_expr > 0.0))
        elif getattr(data, 'has_outstanding', None) is not None:
            if (str(data.has_outstanding).strip().lower() in ("true", "1", "yes")) if isinstance(data.has_outstanding, str) else bool(data.has_outstanding):
                conds.append(and_(Customers.outstanding_infos != None, amount_expr > 0.0))
            else:
                conds.append(or_(Customers.outstanding_infos == None, amount_expr <= 0.0))

        include_meta = bool(getattr(data, 'include_meta', False))
        total_count = None
        if include_meta:
            count_stmt = select(func.count(Customers.id)).where(and_(*conds))
            total_count = int((await self.session.execute(count_stmt)).scalar_one() or 0)

        stmt=(
            select(
                *self.customer_cols
            )
            .where(and_(*conds))
            .order_by(Customers.created_at.desc(), Customers.id.asc())
            .offset(offset=cursor).limit(limit=data.limit)
        )

        res=(await self.session.execute(stmt)).mappings().all()
        if include_meta:
            return {
                "customers": list(res),
                "total_count": total_count or 0
            }
        return res
    
    async def getby_id(self,data:GetCustomerByIdSchema) -> List[dict] | list:
        shop_id_str = data.shop_id.strip()
        id_str = data.id.strip()
        stmt=(
            select(
                *self.customer_cols
            )
            .where(
                or_(Customers.shop_id == shop_id_str, func.lower(Customers.shop_id) == shop_id_str.lower()),
                or_(Customers.id == id_str, Customers.ui_id == id_str)
            )
        )

        res=(await self.session.execute(stmt)).mappings().one_or_none()
        return res
    

    async def get_outst_cleared(self,data:GetAllCustomerOutstClearedSchema):
        offset_val = data.offset if (data.offset is not None and data.offset > 0) else 1
        cursor = (offset_val - 1) * data.limit
        conds = []
        if data.query:
            search_term = f"%{data.query.strip()}%"
            conds.append(or_(
                CustomerOutstandingClearedHistories.customer_id.ilike(search_term),
                func.cast(CustomerOutstandingClearedHistories.id, String).ilike(search_term)
            ))
        if getattr(data, 'from_date', None):
            try:
                from_dt = datetime.strptime(data.from_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                conds.append(CustomerOutstandingClearedHistories.created_at >= from_dt)
            except Exception:
                pass
        if getattr(data, 'to_date', None):
            try:
                to_date_str = data.to_date
                if len(to_date_str) <= 10:
                    to_date_str += ' 23:59:59'
                to_dt = datetime.strptime(to_date_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                conds.append(CustomerOutstandingClearedHistories.created_at <= to_dt)
            except Exception:
                pass

        stmt=(
            select(
                *self.customer_cleared_his_cols
            )
        )
        if conds:
            stmt = stmt.where(and_(*conds))
        
        stmt = stmt.order_by(CustomerOutstandingClearedHistories.created_at.desc()).offset(offset=cursor).limit(limit=data.limit)
        res=(await self.session.execute(stmt)).mappings().all()
        return res
    

    async def get_outst_cleared_by_shop_id(self,data:GetCustomerOutstClearedByShopIdSchema):
        offset_val = data.offset if (data.offset is not None and data.offset > 0) else 1
        cursor = (offset_val - 1) * data.limit
        shop_id_str = data.shop_id.strip()
        conds = [or_(CustomerOutstandingClearedHistories.shop_id == shop_id_str, func.lower(CustomerOutstandingClearedHistories.shop_id) == shop_id_str.lower())]
        if data.query:
            search_term = f"%{data.query.strip()}%"
            conds.append(or_(
                CustomerOutstandingClearedHistories.customer_id.ilike(search_term),
                func.cast(CustomerOutstandingClearedHistories.id, String).ilike(search_term)
            ))
        if getattr(data, 'from_date', None):
            try:
                from_dt = datetime.strptime(data.from_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                conds.append(CustomerOutstandingClearedHistories.created_at >= from_dt)
            except Exception:
                pass
        if getattr(data, 'to_date', None):
            try:
                to_date_str = data.to_date
                if len(to_date_str) <= 10:
                    to_date_str += ' 23:59:59'
                to_dt = datetime.strptime(to_date_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                conds.append(CustomerOutstandingClearedHistories.created_at <= to_dt)
            except Exception:
                pass

        stmt=(
            select(
                *self.customer_cleared_his_cols
            )
            .where(and_(*conds))
            .order_by(CustomerOutstandingClearedHistories.created_at.desc()).offset(offset=cursor).limit(limit=data.limit)
        )

        res=(await self.session.execute(stmt)).mappings().all()
        return res
    
    async def get_outst_cleared_by_id(self,data:GetCustomerOutstClearedByIdSchema):
        shop_id_str = data.shop_id.strip()
        id_str = data.id.strip()
        stmt=(
            select(
                *self.customer_cleared_his_cols
            )
            .where(
                or_(CustomerOutstandingClearedHistories.shop_id == shop_id_str, func.lower(CustomerOutstandingClearedHistories.shop_id) == shop_id_str.lower()),
                or_(CustomerOutstandingClearedHistories.customer_id == id_str, func.cast(CustomerOutstandingClearedHistories.id, String) == id_str)
            )
            .order_by(CustomerOutstandingClearedHistories.created_at.desc(), CustomerOutstandingClearedHistories.id.desc())
        )

        res=(await self.session.execute(stmt)).mappings().all()
        return res