from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from modules.purchases.models import (
    PurchaseExpense,
    PurchaseExpenseAllocation,
    PurchaseInvoiceLine,
    SupplierCreditNote,
    SupplierPaymentAllocation,
)
from tests.purchase_fixtures import (
    make_invoice,
    make_payment,
    make_purchase,
    make_receipt,
)

pytestmark = pytest.mark.django_db


def test_expense_and_allocations():
    data = make_purchase()
    org = data[0]
    receipt, item = make_receipt(data)
    expense = PurchaseExpense.objects.create(
        organization=org,
        goods_receipt=receipt,
        expense_type="freight",
        amount=Decimal(50),
        currency_code="INR",
        allocation_method="quantity",
    )
    allocation = PurchaseExpenseAllocation.objects.create(
        organization=org,
        goods_receipt=receipt,
        expense=expense,
        receipt_line=item,
        allocated_amount=Decimal(50),
    )
    allocation.full_clean()
    with pytest.raises(IntegrityError), transaction.atomic():
        PurchaseExpenseAllocation.objects.create(
            organization=org,
            goods_receipt=receipt,
            expense=expense,
            receipt_line=item,
            allocated_amount=Decimal(1),
        )


def test_expense_must_match_receipt():
    data = make_purchase()
    org = data[0]
    first, _ = make_receipt(data)
    second, item = make_receipt(data, "GRN-002")
    expense = PurchaseExpense.objects.create(
        organization=org,
        goods_receipt=first,
        expense_type="freight",
        amount=Decimal(50),
        currency_code="INR",
        allocation_method="quantity",
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        PurchaseExpenseAllocation.objects.create(
            organization=org,
            goods_receipt=second,
            expense=expense,
            receipt_line=item,
            allocated_amount=Decimal(50),
        )


def test_invoice_line_and_unique_supplier_invoice():
    data = make_purchase()
    org, _, _, variant, _, _, order, line = data
    _, receipt_line = make_receipt(data)
    invoice = make_invoice(data)
    item = PurchaseInvoiceLine.objects.create(
        organization=org,
        invoice=invoice,
        purchase_order=order,
        purchase_order_line=line,
        receipt_line=receipt_line,
        variant=variant,
        invoiced_quantity=Decimal(50),
        unit_price=Decimal(10),
        line_total=Decimal(500),
    )
    item.full_clean()
    second = make_invoice(data, "INV-002")
    second.supplier_invoice_number = invoice.supplier_invoice_number
    with pytest.raises(IntegrityError), transaction.atomic():
        second.save()


def test_payment_allocations_and_currency():
    data = make_purchase()
    org, _, _, _, _, supplier, _, _ = data
    invoice = make_invoice(data)
    payment = make_payment(data)
    allocation = SupplierPaymentAllocation.objects.create(
        organization=org,
        supplier=supplier,
        currency_code="INR",
        invoice=invoice,
        payment=payment,
        allocated_amount=Decimal(200),
    )
    allocation.full_clean()
    second = make_invoice(data, "INV-002")
    second.currency_code = "USD"
    second.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        SupplierPaymentAllocation.objects.create(
            organization=org,
            supplier=supplier,
            currency_code="INR",
            invoice=second,
            payment=payment,
            allocated_amount=Decimal(50),
        )


def test_credit_note_and_posted_status():
    data = make_purchase()
    org, _, _, _, _, supplier, _, _ = data
    invoice = make_invoice(data)
    credit = SupplierCreditNote.objects.create(
        organization=org,
        supplier=supplier,
        currency_code="INR",
        invoice=invoice,
        reference_number="CR-001",
        supplier_credit_number="CREDIT-001",
        issued_date=timezone.localdate(),
        amount=Decimal(20),
    )
    credit.full_clean()
    credit.status = "posted"
    with pytest.raises(IntegrityError), transaction.atomic():
        credit.save()
