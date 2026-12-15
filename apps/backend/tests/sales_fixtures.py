from decimal import Decimal
from uuid import uuid4

from django.utils import timezone

from modules.accounts.models import User
from modules.sales.models import (
    Customer,
    POSRegister,
    POSSession,
    Sale,
    SaleLine,
    SalePayment,
    SaleReturn,
    SaleReturnLine,
    SaleStockAllocation,
)
from tests.inventory_fixtures import make_inventory


def make_sale(slug="sales-business", mode="quantity"):
    org, store, location, variant = make_inventory(slug, mode)
    actor = User.objects.create_user(f"{uuid4().hex}@example.com")
    customer = Customer.objects.create(
        organization=org,
        name="Customer",
        code="CUST-001",
        country_code="IN",
    )
    register = POSRegister.objects.create(
        organization=org,
        store=store,
        default_stock_location=location,
        name="Main",
        code="REG-01",
    )
    session = POSSession.objects.create(
        organization=org,
        store=store,
        register=register,
        cashier=actor,
        currency_code="INR",
        opened_at=timezone.now(),
        opening_cash=Decimal(100),
    )
    sale = Sale.objects.create(
        organization=org,
        store=store,
        pos_session=session,
        customer=customer,
        cashier=actor,
        reference_number="SALE-001",
        currency_code="INR",
        subtotal=Decimal(100),
        grand_total=Decimal(100),
    )
    line = SaleLine.objects.create(
        organization=org,
        store=store,
        sale=sale,
        variant=variant,
        base_unit=variant.base_unit,
        product_name_snapshot="Bolt",
        sku_snapshot=variant.sku,
        unit_name_snapshot=variant.base_unit.name,
        quantity=Decimal(10),
        conversion_factor=Decimal(1),
        base_quantity=Decimal(10),
        unit_price=Decimal(10),
        line_total=Decimal(100),
        cost_total_snapshot=Decimal(40),
    )
    return org, store, location, variant, actor, customer, register, session, sale, line


def make_allocation(data, **kwargs):
    org, store, location, variant, *_, sale, line = data
    fields = dict(
        organization=org,
        store=store,
        sale=sale,
        sale_line=line,
        variant=variant,
        location=location,
        quantity=Decimal(10),
        unit_cost_snapshot=Decimal(4),
        cost_total=Decimal(40),
    )
    fields.update(kwargs)
    return SaleStockAllocation(**fields)


def make_payment(data, reference="PAY-001", **kwargs):
    org, store, _, _, actor, _, _, session, sale, _ = data
    fields = dict(
        organization=org,
        store=store,
        sale=sale,
        pos_session=session,
        reference_number=reference,
        payment_method="cash",
        amount=Decimal(60),
        tendered_amount=Decimal(100),
        change_amount=Decimal(40),
        currency_code="INR",
        recorded_by=actor,
    )
    fields.update(kwargs)
    return SalePayment(**fields)


def make_return(data, reference="RET-001"):
    org, store, _, variant, _, _, _, session, sale, line = data
    ret = SaleReturn.objects.create(
        organization=org,
        store=store,
        original_sale=sale,
        pos_session=session,
        reference_number=reference,
        currency_code="INR",
        reason="Customer return",
        subtotal=Decimal(20),
        grand_total=Decimal(20),
    )
    item = SaleReturnLine.objects.create(
        organization=org,
        store=store,
        sale_return=ret,
        original_sale=sale,
        original_sale_line=line,
        variant=variant,
        return_quantity=Decimal(2),
        unit_price_snapshot=Decimal(10),
        line_total=Decimal(20),
        cost_total_snapshot=Decimal(8),
    )
    return ret, item
