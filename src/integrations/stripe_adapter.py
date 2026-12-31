"""
Stripe Integration Adapter for Jarvis AI OS.

Provides integration with Stripe payment API for customers, charges,
subscriptions, invoices, products and prices, payment intents, refunds,
and webhook events.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import json
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .base_adapter import (
    credential_safe_urlopen,
    BoundedTtlDict,
    AuthType,
    BaseIntegrationAdapter,
    ConnectionStatus,
    IntegrationConfig,
    IntegrationError,
    IntegrationStatus,
    RateLimitError,
)
from src.common.path_quote import quote_segment
from src.common.page_value import (
    page_cursor_or_raise, page_envelope, stripe_page_params)
from src.common.payment_value import (
    bool_or_default, dict_list_or_empty, dict_or_empty, id_or_empty,
    metadata_or_empty, minor_amount_or_zero, nested_data_list,
    optional_bool, optional_dict, optional_minor_amount,
    optional_timestamp, require_minor_amount, signed_amount_or_zero,
    status_or_default, str_list_or_empty, text_or_empty,
    timestamp_or_zero, url_list_or_empty)
from src.common.receipt_value import (
    receipt_email_or_empty,
    receipt_number_or_empty,
    receipt_url_or_empty,
)


class StripeCurrency(str, Enum):
    """Common currency codes."""
    USD = "usd"
    EUR = "eur"
    GBP = "gbp"
    JPY = "jpy"
    CNY = "cny"
    CAD = "cad"
    AUD = "aud"
    SGD = "sgd"
    HKD = "hkd"
    INR = "inr"


def _parse_currency(value: Any) -> str:
    """Currency code from a Stripe payload, normalized lower.

    Currency judgement (currency-sweep 2026-12-26): parsing
    through the 10-member StripeCurrency enum crashed the
    whole list read on any other real Stripe currency
    (chf, sek, ...). A valid 3-letter code is kept as-is;
    junk reads as "" (unknown), never a guessed currency.
    """
    from src.common.locale_value import currency_code_or_none

    code = currency_code_or_none(value)
    return code.lower() if code else ""


def _parse_preferred_locales(value: Any) -> List[str]:
    from src.common.locale_value import language_tags_or_empty

    return language_tags_or_empty(value)


def _require_currency(value: Any) -> str:
    """Write-side currency: enum or 3-letter code, else refuse."""
    raw = value.value if isinstance(value, StripeCurrency) else value
    code = _parse_currency(raw)
    if not code:
        raise ValueError("currency must be a 3-letter currency code")
    return code


class StripePaymentIntentStatus(str, Enum):
    """Payment intent status values."""
    REQUIRES_PAYMENT_METHOD = "requires_payment_method"
    REQUIRES_CONFIRMATION = "requires_confirmation"
    REQUIRES_ACTION = "requires_action"
    PROCESSING = "processing"
    REQUIRES_CAPTURE = "requires_capture"
    CANCELLED = "cancelled"
    SUCCEEDED = "succeeded"


class StripeSubscriptionStatus(str, Enum):
    """Subscription status values."""
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"
    TRIALING = "trialing"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"
    PAUSED = "paused"


class StripeInvoiceStatus(str, Enum):
    """Invoice status values."""
    DRAFT = "draft"
    OPEN = "open"
    PAID = "paid"
    UNCOLLECTIBLE = "uncollectible"
    VOID = "void"


class StripeRefundStatus(str, Enum):
    """Refund status values."""
    PENDING = "pending"
    REQUIRES_ACTION = "requires_action"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"


@dataclass
class StripeCustomer:
    """Represents a Stripe customer."""
    id: str = ""
    object: str = "customer"
    email: str = ""
    name: str = ""
    description: str = ""
    phone: str = ""
    address: Dict[str, Any] = field(default_factory=dict)
    balance: int = 0
    currency: str = ""
    created: int = 0
    default_source: str = ""
    delinquent: bool = False
    discount: Optional[Dict[str, Any]] = None
    invoice_prefix: str = ""
    invoice_settings: Dict[str, Any] = field(default_factory=dict)
    livemode: bool = False
    metadata: Dict[str, str] = field(default_factory=dict)
    preferred_locales: List[str] = field(default_factory=list)
    shipping: Optional[Dict[str, Any]] = None
    tax_exempt: str = "none"
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripeCharge:
    """Represents a Stripe charge."""
    id: str = ""
    object: str = "charge"
    amount: int = 0
    amount_captured: int = 0
    amount_refunded: int = 0
    application: str = ""
    application_fee: str = ""
    balance_transaction: str = ""
    captured: bool = False
    currency: str = "usd"
    customer: str = ""
    description: str = ""
    disputed: bool = False
    failure_code: str = ""
    failure_message: str = ""
    fraud_details: Dict[str, Any] = field(default_factory=dict)
    invoice: str = ""
    livemode: bool = False
    metadata: Dict[str, str] = field(default_factory=dict)
    paid: bool = False
    payment_intent: str = ""
    payment_method: str = ""
    receipt_email: str = ""
    receipt_number: str = ""
    receipt_url: str = ""
    refunded: bool = False
    shipping: Optional[Dict[str, Any]] = None
    statement_descriptor: str = ""
    status: str = ""
    created: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripeSubscription:
    """Represents a Stripe subscription."""
    id: str = ""
    object: str = "subscription"
    customer: str = ""
    status: StripeSubscriptionStatus = StripeSubscriptionStatus.INCOMPLETE
    current_period_start: int = 0
    current_period_end: int = 0
    start_date: int = 0
    ended_at: Optional[int] = None
    trial_start: Optional[int] = None
    trial_end: Optional[int] = None
    cancel_at: Optional[int] = None
    canceled_at: Optional[int] = None
    cancel_at_period_end: bool = False
    items: List[Dict[str, Any]] = field(default_factory=list)
    latest_invoice: str = ""
    pending_invoice_item_interval: Optional[Dict[str, Any]] = None
    default_payment_method: str = ""
    default_source: str = ""
    default_tax_rates: List[Dict[str, Any]] = field(default_factory=list)
    discount: Optional[Dict[str, Any]] = None
    metadata: Dict[str, str] = field(default_factory=dict)
    pause_collection: Optional[Dict[str, Any]] = None
    payment_settings: Dict[str, Any] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripeInvoice:
    """Represents a Stripe invoice."""
    id: str = ""
    object: str = "invoice"
    customer: str = ""
    subscription: str = ""
    status: StripeInvoiceStatus = StripeInvoiceStatus.DRAFT
    amount_due: int = 0
    amount_paid: int = 0
    amount_remaining: int = 0
    attempt_count: int = 0
    attempted: bool = False
    auto_advance: bool = True
    billing_reason: str = ""
    charge: str = ""
    currency: str = "usd"
    description: str = ""
    due_date: Optional[int] = None
    ending_balance: int = 0
    hosted_invoice_url: str = ""
    invoice_pdf: str = ""
    lines: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, str] = field(default_factory=dict)
    number: str = ""
    paid: bool = False
    receipt_number: str = ""
    starting_balance: int = 0
    statement_descriptor: str = ""
    subtotal: int = 0
    tax: int = 0
    total: int = 0
    webhooks_delivered_at: Optional[int] = None
    created: int = 0
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripeProduct:
    """Represents a Stripe product."""
    id: str = ""
    object: str = "product"
    name: str = ""
    description: str = ""
    active: bool = True
    created: int = 0
    images: List[str] = field(default_factory=list)
    livemode: bool = False
    metadata: Dict[str, str] = field(default_factory=dict)
    package_dimensions: Optional[Dict[str, Any]] = None
    shippable: Optional[bool] = None
    statement_descriptor: str = ""
    tax_code: str = ""
    unit_label: str = ""
    updated: int = 0
    url: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripePrice:
    """Represents a Stripe price."""
    id: str = ""
    object: str = "price"
    product: str = ""
    unit_amount: int = 0
    currency: str = "usd"
    active: bool = True
    billing_scheme: str = "per_unit"
    created: int = 0
    livemode: bool = False
    lookup_key: str = ""
    metadata: Dict[str, str] = field(default_factory=dict)
    nickname: str = ""
    recurring: Optional[Dict[str, Any]] = None
    tax_behavior: str = ""
    tiers: Optional[List[Dict[str, Any]]] = None
    tiers_mode: str = ""
    transform_quantity: Optional[Dict[str, Any]] = None
    type: str = "one_time"
    unit_amount_decimal: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripePaymentIntent:
    """Represents a Stripe payment intent."""
    id: str = ""
    object: str = "payment_intent"
    amount: int = 0
    amount_capturable: int = 0
    amount_details: Dict[str, Any] = field(default_factory=dict)
    amount_received: int = 0
    application: str = ""
    application_fee_amount: Optional[int] = None
    automatic_payment_methods: Optional[Dict[str, Any]] = None
    canceled_at: Optional[int] = None
    cancellation_reason: str = ""
    capture_method: str = "automatic"
    client_secret: str = ""
    confirmation_method: str = "automatic"
    created: int = 0
    currency: str = "usd"
    customer: str = ""
    description: str = ""
    invoice: str = ""
    latest_charge: str = ""
    livemode: bool = False
    metadata: Dict[str, str] = field(default_factory=dict)
    next_action: Optional[Dict[str, Any]] = None
    on_behalf_of: str = ""
    payment_method: str = ""
    payment_method_types: List[str] = field(default_factory=list)
    processing: Optional[Dict[str, Any]] = None
    receipt_email: str = ""
    review: str = ""
    setup_future_usage: str = ""
    shipping: Optional[Dict[str, Any]] = None
    statement_descriptor: str = ""
    statement_descriptor_suffix: str = ""
    status: StripePaymentIntentStatus = StripePaymentIntentStatus.REQUIRES_PAYMENT_METHOD
    transfer_data: Optional[Dict[str, Any]] = None
    transfer_group: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StripeRefund:
    """Represents a Stripe refund."""
    id: str = ""
    object: str = "refund"
    amount: int = 0
    balance_transaction: str = ""
    charge: str = ""
    created: int = 0
    currency: str = "usd"
    description: str = ""
    failure_balance_transaction: str = ""
    failure_reason: str = ""
    metadata: Dict[str, str] = field(default_factory=dict)
    next_action: Optional[Dict[str, Any]] = None
    payment_intent: str = ""
    reason: str = ""
    receipt_number: str = ""
    source_transfer_reversal: str = ""
    status: StripeRefundStatus = StripeRefundStatus.PENDING
    transfer_reversal: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)


class StripeAdapter(BaseIntegrationAdapter):
    """
    Stripe integration adapter for Jarvis AI OS.

    Supports:
    - Customers (CRUD)
    - Charges and payments
    - Subscriptions
    - Invoices
    - Products and prices
    - Payment intents
    - Refunds
    - Webhook event verification
    """

    def __init__(self, config: IntegrationConfig):
        if config.auth_type == AuthType.NONE:
            config.auth_type = AuthType.BEARER_TOKEN
        if not config.base_url:
            config.base_url = "https://api.stripe.com/v1"
        super().__init__(config)
        self._account_id: Optional[str] = None
        self._account_email: Optional[str] = None
        self._livemode: bool = False
        self._cached_customers: Dict[str, StripeCustomer] = BoundedTtlDict()
        self._cached_products: Dict[str, StripeProduct] = BoundedTtlDict()
        self._webhook_secret: str = config.webhook_secret or ""

    # ------------------------------------------------------------------
    # Base interface
    # ------------------------------------------------------------------

    def connect(self) -> bool:
        self._status = ConnectionStatus.CONNECTING
        self._logger.info("Connecting to Stripe API...")

        try:
            result = dict_or_empty(self._api_call("account"))
            self._account_id = id_or_empty(result.get("id"))
            self._account_email = receipt_email_or_empty(
                result.get("email"))
            self._livemode = bool_or_default(result.get("livemode"))
            self._status = ConnectionStatus.CONNECTED
            self._connected_at = time.time()
            self._logger.info(
                "Connected to Stripe (account: %s, livemode: %s)",
                self._account_id, self._livemode,
            )
            return True
        except IntegrationError:
            raise
        except Exception as e:
            self._status = ConnectionStatus.ERROR
            raise self._handle_error(f"Connection error: {e}")

    _disconnect_label = 'Stripe'
    _disconnect_resets = {"_account_id": None, "_account_email": None, "_livemode": False, "_cached_customers": BoundedTtlDict, "_cached_products": BoundedTtlDict, "_session": None}

    def get_status(self) -> IntegrationStatus:
        return self._build_status({
            "account_id": self._account_id,
            "account_email": self._account_email,
            "livemode": self._livemode,
            "cached_customers": len(self._cached_customers),
            "cached_products": len(self._cached_products),
            "webhook_configured": bool(self._webhook_secret),
        })

    _probe_args = ('balance',)
    _probe_key = 'object'

    # ------------------------------------------------------------------
    # Customers
    # ------------------------------------------------------------------

    def create_customer(self,
                        email: str = "",
                        name: str = "",
                        description: str = "",
                        phone: str = "",
                        address: Optional[Dict[str, Any]] = None,
                        metadata: Optional[Dict[str, str]] = None,
                        **kwargs: Any) -> StripeCustomer:
        data: Dict[str, Any] = {}
        if email:
            data["email"] = email
        if name:
            data["name"] = name
        if description:
            data["description"] = description
        if phone:
            data["phone"] = phone
        if address:
            for key, val in address.items():
                data[f"address[{key}]"] = val
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call("customers", data=data, http_method="POST")
        customer = self._parse_customer(result)
        if customer.id:
            self._cached_customers[customer.id] = customer
        return customer

    def get_customer(self, customer_id: str) -> StripeCustomer:
        if customer_id in self._cached_customers:
            return self._cached_customers[customer_id]

        result = self._api_call(f"customers/{quote_segment(customer_id)}")
        customer = self._parse_customer(result)
        if customer.id:
            self._cached_customers[customer.id] = customer
        return customer

    def update_customer(self, customer_id: str,
                        email: Optional[str] = None,
                        name: Optional[str] = None,
                        description: Optional[str] = None,
                        metadata: Optional[Dict[str, str]] = None,
                        **kwargs: Any) -> StripeCustomer:
        data: Dict[str, Any] = {}
        if email is not None:
            data["email"] = email
        if name is not None:
            data["name"] = name
        if description is not None:
            data["description"] = description
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call(
            f"customers/{quote_segment(customer_id)}", data=data, http_method="POST"
        )
        customer = self._parse_customer(result)
        if customer.id:
            self._cached_customers[customer.id] = customer
        return customer

    def delete_customer(self, customer_id: str) -> bool:
        result = self._api_call(
            f"customers/{quote_segment(customer_id)}", http_method="DELETE"
        )
        deleted = bool_or_default(
            dict_or_empty(result).get("deleted"))
        if deleted and customer_id in self._cached_customers:
            del self._cached_customers[customer_id]
        return deleted

    def list_customers(self, limit: int = 10,
                       email: str = "",
                       starting_after: str = "",
                       ending_before: str = "",
                       **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        if email:
            params["email"] = email
        if starting_after:
            params["starting_after"] = page_cursor_or_raise(starting_after)
        if ending_before:
            params["ending_before"] = page_cursor_or_raise(ending_before)
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("customers", params=params)
        customers_data, has_more, url = page_envelope(result)
        customers = [self._parse_customer(c) for c in customers_data]
        for c in customers:
            if c.id:
                self._cached_customers[c.id] = c

        return {
            "customers": customers,
            "has_more": has_more,
            "url": url,
        }

    def _parse_customer(self, data: Dict[str, Any]) -> StripeCustomer:
        data = dict_or_empty(data)
        return StripeCustomer(
            id=id_or_empty(data.get("id")),
            email=receipt_email_or_empty(data.get("email")),
            name=text_or_empty(data.get("name")),
            description=text_or_empty(data.get("description")),
            phone=text_or_empty(data.get("phone"), 64),
            address=dict_or_empty(data.get("address")),
            balance=signed_amount_or_zero(data.get("balance")),
            currency=_parse_currency(data.get("currency")),
            created=timestamp_or_zero(data.get("created")),
            default_source=id_or_empty(data.get("default_source")),
            delinquent=bool_or_default(data.get("delinquent")),
            discount=optional_dict(data.get("discount")),
            invoice_prefix=text_or_empty(data.get("invoice_prefix"), 64),
            invoice_settings=dict_or_empty(data.get("invoice_settings")),
            livemode=bool_or_default(data.get("livemode")),
            metadata=metadata_or_empty(data.get("metadata")),
            # Preferred locales delegate locale_value sole
            # authority (language-check-b 2026-12-28): raw
            # junk/shadow duplicates rode beside the tag
            # judgement currency already delegates.
            preferred_locales=_parse_preferred_locales(
                data.get("preferred_locales")),
            shipping=optional_dict(data.get("shipping")),
            tax_exempt=text_or_empty(data.get("tax_exempt"), 32) or "none",
            extra=data,
        )

    # ------------------------------------------------------------------
    # Charges and payments
    # ------------------------------------------------------------------

    def create_charge(self, amount: int,
                      currency: StripeCurrency = StripeCurrency.USD,
                      customer: str = "",
                      source: str = "",
                      description: str = "",
                      capture: bool = True,
                      metadata: Optional[Dict[str, str]] = None,
                      **kwargs: Any) -> StripeCharge:
        data: Dict[str, Any] = {
            "amount": require_minor_amount(amount),
            "currency": _require_currency(currency),
            "capture": str(capture).lower(),
        }
        if customer:
            data["customer"] = customer
        if source:
            data["source"] = source
        if description:
            data["description"] = description
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call("charges", data=data, http_method="POST")
        return self._parse_charge(result)

    def get_charge(self, charge_id: str) -> StripeCharge:
        result = self._api_call(f"charges/{quote_segment(charge_id)}")
        return self._parse_charge(result)

    def capture_charge(self, charge_id: str,
                       amount: Optional[int] = None,
                       **kwargs: Any) -> StripeCharge:
        data: Dict[str, Any] = {}
        if amount is not None:
            data["amount"] = require_minor_amount(amount)
        data.update(kwargs)

        result = self._api_call(
            f"charges/{quote_segment(charge_id)}/capture", data=data, http_method="POST"
        )
        return self._parse_charge(result)

    def list_charges(self, limit: int = 10,
                     customer: str = "",
                     created: Optional[Dict[str, Any]] = None,
                     **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        if customer:
            params["customer"] = customer
        if created:
            for key, val in created.items():
                params[f"created[{key}]"] = val
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("charges", params=params)
        charges_data, has_more, url = page_envelope(result)
        return {
            "charges": [self._parse_charge(c) for c in charges_data],
            "has_more": has_more,
            "url": url,
        }

    def _parse_charge(self, data: Dict[str, Any]) -> StripeCharge:
        data = dict_or_empty(data)
        return StripeCharge(
            id=id_or_empty(data.get("id")),
            amount=minor_amount_or_zero(data.get("amount")),
            amount_captured=minor_amount_or_zero(
                data.get("amount_captured")),
            amount_refunded=minor_amount_or_zero(
                data.get("amount_refunded")),
            application=id_or_empty(data.get("application")),
            application_fee=id_or_empty(data.get("application_fee")),
            balance_transaction=id_or_empty(
                data.get("balance_transaction")),
            captured=bool_or_default(data.get("captured")),
            currency=_parse_currency(data.get("currency")),
            customer=id_or_empty(data.get("customer")),
            description=text_or_empty(data.get("description")),
            disputed=bool_or_default(data.get("disputed")),
            failure_code=text_or_empty(data.get("failure_code"), 128),
            failure_message=text_or_empty(data.get("failure_message")),
            fraud_details=dict_or_empty(data.get("fraud_details")),
            invoice=id_or_empty(data.get("invoice")),
            livemode=bool_or_default(data.get("livemode")),
            metadata=metadata_or_empty(data.get("metadata")),
            paid=bool_or_default(data.get("paid")),
            payment_intent=id_or_empty(data.get("payment_intent")),
            payment_method=id_or_empty(data.get("payment_method")),
            receipt_email=receipt_email_or_empty(data.get("receipt_email")),
            receipt_number=receipt_number_or_empty(
                data.get("receipt_number")),
            receipt_url=receipt_url_or_empty(data.get("receipt_url")),
            refunded=bool_or_default(data.get("refunded")),
            shipping=optional_dict(data.get("shipping")),
            statement_descriptor=text_or_empty(
                data.get("statement_descriptor"), 128),
            status=text_or_empty(data.get("status"), 64),
            created=timestamp_or_zero(data.get("created")),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Subscriptions
    # ------------------------------------------------------------------

    def create_subscription(self, customer_id: str,
                            items: List[Dict[str, Any]],
                            default_payment_method: str = "",
                            coupon: str = "",
                            trial_period_days: Optional[int] = None,
                            metadata: Optional[Dict[str, str]] = None,
                            **kwargs: Any) -> StripeSubscription:
        data: Dict[str, Any] = {"customer": customer_id}
        for i, item in enumerate(items):
            for key, val in item.items():
                data[f"items[{i}][{key}]"] = val
        if default_payment_method:
            data["default_payment_method"] = default_payment_method
        if coupon:
            data["coupon"] = coupon
        if trial_period_days is not None:
            data["trial_period_days"] = trial_period_days
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call(
            "subscriptions", data=data, http_method="POST"
        )
        return self._parse_subscription(result)

    def get_subscription(self, subscription_id: str) -> StripeSubscription:
        result = self._api_call(f"subscriptions/{quote_segment(subscription_id)}")
        return self._parse_subscription(result)

    def update_subscription(self, subscription_id: str,
                            items: Optional[List[Dict[str, Any]]] = None,
                            cancel_at_period_end: Optional[bool] = None,
                            metadata: Optional[Dict[str, str]] = None,
                            **kwargs: Any) -> StripeSubscription:
        data: Dict[str, Any] = {}
        if items:
            for i, item in enumerate(items):
                for key, val in item.items():
                    data[f"items[{i}][{key}]"] = val
        if cancel_at_period_end is not None:
            data["cancel_at_period_end"] = str(cancel_at_period_end).lower()
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call(
            f"subscriptions/{quote_segment(subscription_id)}",
            data=data,
            http_method="POST",
        )
        return self._parse_subscription(result)

    def cancel_subscription(self, subscription_id: str,
                            prorate: bool = True,
                            invoice_now: bool = False) -> StripeSubscription:
        data: Dict[str, Any] = {
            "prorate": str(prorate).lower(),
            "invoice_now": str(invoice_now).lower(),
        }
        result = self._api_call(
            f"subscriptions/{quote_segment(subscription_id)}",
            data=data,
            http_method="DELETE",
        )
        return self._parse_subscription(result)

    def list_subscriptions(self, limit: int = 10,
                           customer: str = "",
                           status: str = "all",
                           **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {"status": status}
        if customer:
            params["customer"] = customer
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("subscriptions", params=params)
        subs_data, has_more, url = page_envelope(result)
        return {
            "subscriptions": [self._parse_subscription(s) for s in subs_data],
            "has_more": has_more,
            "url": url,
        }

    def _parse_subscription(self, data: Dict[str, Any]) -> StripeSubscription:
        data = dict_or_empty(data)
        return StripeSubscription(
            id=id_or_empty(data.get("id")),
            customer=id_or_empty(data.get("customer")),
            status=status_or_default(
                StripeSubscriptionStatus, data.get("status"),
                StripeSubscriptionStatus.INCOMPLETE),
            current_period_start=timestamp_or_zero(
                data.get("current_period_start")),
            current_period_end=timestamp_or_zero(
                data.get("current_period_end")),
            start_date=timestamp_or_zero(data.get("start_date")),
            ended_at=optional_timestamp(data.get("ended_at")),
            trial_start=optional_timestamp(data.get("trial_start")),
            trial_end=optional_timestamp(data.get("trial_end")),
            cancel_at=optional_timestamp(data.get("cancel_at")),
            canceled_at=optional_timestamp(data.get("canceled_at")),
            cancel_at_period_end=bool_or_default(
                data.get("cancel_at_period_end")),
            items=nested_data_list(data.get("items")),
            latest_invoice=id_or_empty(data.get("latest_invoice")),
            default_payment_method=id_or_empty(
                data.get("default_payment_method")),
            default_source=id_or_empty(data.get("default_source")),
            default_tax_rates=dict_list_or_empty(
                data.get("default_tax_rates")),
            discount=optional_dict(data.get("discount")),
            metadata=metadata_or_empty(data.get("metadata")),
            pause_collection=optional_dict(data.get("pause_collection")),
            payment_settings=dict_or_empty(data.get("payment_settings")),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Invoices
    # ------------------------------------------------------------------

    def create_invoice(self, customer_id: str,
                       auto_advance: bool = True,
                       collection_method: str = "charge_automatically",
                       description: str = "",
                       metadata: Optional[Dict[str, str]] = None,
                       **kwargs: Any) -> StripeInvoice:
        data: Dict[str, Any] = {
            "customer": customer_id,
            "auto_advance": str(auto_advance).lower(),
            "collection_method": collection_method,
        }
        if description:
            data["description"] = description
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call("invoices", data=data, http_method="POST")
        return self._parse_invoice(result)

    def get_invoice(self, invoice_id: str) -> StripeInvoice:
        result = self._api_call(f"invoices/{quote_segment(invoice_id)}")
        return self._parse_invoice(result)

    def finalize_invoice(self, invoice_id: str,
                         auto_advance: bool = True) -> StripeInvoice:
        result = self._api_call(
            f"invoices/{quote_segment(invoice_id)}/finalize",
            data={"auto_advance": str(auto_advance).lower()},
            http_method="POST",
        )
        return self._parse_invoice(result)

    def pay_invoice(self, invoice_id: str,
                    **kwargs: Any) -> StripeInvoice:
        result = self._api_call(
            f"invoices/{quote_segment(invoice_id)}/pay",
            data=kwargs,
            http_method="POST",
        )
        return self._parse_invoice(result)

    def void_invoice(self, invoice_id: str) -> StripeInvoice:
        result = self._api_call(
            f"invoices/{quote_segment(invoice_id)}/void", http_method="POST"
        )
        return self._parse_invoice(result)

    def list_invoices(self, limit: int = 10,
                      customer: str = "",
                      status: str = "",
                      subscription: str = "",
                      **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        if customer:
            params["customer"] = customer
        if status:
            params["status"] = status
        if subscription:
            params["subscription"] = subscription
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("invoices", params=params)
        inv_data, has_more, url = page_envelope(result)
        return {
            "invoices": [self._parse_invoice(i) for i in inv_data],
            "has_more": has_more,
            "url": url,
        }

    def _parse_invoice(self, data: Dict[str, Any]) -> StripeInvoice:
        data = dict_or_empty(data)
        return StripeInvoice(
            id=id_or_empty(data.get("id")),
            customer=id_or_empty(data.get("customer")),
            subscription=id_or_empty(data.get("subscription")),
            status=status_or_default(
                StripeInvoiceStatus, data.get("status"),
                StripeInvoiceStatus.DRAFT),
            amount_due=minor_amount_or_zero(data.get("amount_due")),
            amount_paid=minor_amount_or_zero(data.get("amount_paid")),
            amount_remaining=minor_amount_or_zero(
                data.get("amount_remaining")),
            attempt_count=minor_amount_or_zero(data.get("attempt_count")),
            attempted=bool_or_default(data.get("attempted")),
            auto_advance=bool_or_default(data.get("auto_advance"), True),
            billing_reason=text_or_empty(data.get("billing_reason"), 128),
            charge=id_or_empty(data.get("charge")),
            currency=_parse_currency(data.get("currency")),
            description=text_or_empty(data.get("description")),
            due_date=optional_timestamp(data.get("due_date")),
            ending_balance=signed_amount_or_zero(
                data.get("ending_balance")),
            hosted_invoice_url=receipt_url_or_empty(
                data.get("hosted_invoice_url")),
            invoice_pdf=receipt_url_or_empty(data.get("invoice_pdf")),
            lines=nested_data_list(data.get("lines")),
            metadata=metadata_or_empty(data.get("metadata")),
            number=text_or_empty(data.get("number"), 128),
            paid=bool_or_default(data.get("paid")),
            receipt_number=receipt_number_or_empty(
                data.get("receipt_number")),
            starting_balance=signed_amount_or_zero(
                data.get("starting_balance")),
            statement_descriptor=text_or_empty(
                data.get("statement_descriptor"), 128),
            subtotal=signed_amount_or_zero(data.get("subtotal")),
            tax=signed_amount_or_zero(data.get("tax")),
            total=signed_amount_or_zero(data.get("total")),
            webhooks_delivered_at=optional_timestamp(
                data.get("webhooks_delivered_at")),
            created=timestamp_or_zero(data.get("created")),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Products and prices
    # ------------------------------------------------------------------

    def create_product(self, name: str,
                       description: str = "",
                       active: bool = True,
                       metadata: Optional[Dict[str, str]] = None,
                       **kwargs: Any) -> StripeProduct:
        data: Dict[str, Any] = {
            "name": name,
            "active": str(active).lower(),
        }
        if description:
            data["description"] = description
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call("products", data=data, http_method="POST")
        product = self._parse_product(result)
        if product.id:
            self._cached_products[product.id] = product
        return product

    def get_product(self, product_id: str) -> StripeProduct:
        if product_id in self._cached_products:
            return self._cached_products[product_id]

        result = self._api_call(f"products/{quote_segment(product_id)}")
        product = self._parse_product(result)
        if product.id:
            self._cached_products[product.id] = product
        return product

    def update_product(self, product_id: str,
                       name: Optional[str] = None,
                       description: Optional[str] = None,
                       active: Optional[bool] = None,
                       metadata: Optional[Dict[str, str]] = None,
                       **kwargs: Any) -> StripeProduct:
        data: Dict[str, Any] = {}
        if name is not None:
            data["name"] = name
        if description is not None:
            data["description"] = description
        if active is not None:
            data["active"] = str(active).lower()
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call(
            f"products/{quote_segment(product_id)}", data=data, http_method="POST"
        )
        product = self._parse_product(result)
        if product.id:
            self._cached_products[product.id] = product
        return product

    def list_products(self, limit: int = 10,
                      active: bool = True,
                      **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {"active": str(active).lower()}
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("products", params=params)
        products_data, has_more, url = page_envelope(result)
        products = [self._parse_product(p) for p in products_data]
        for p in products:
            if p.id:
                self._cached_products[p.id] = p
        return {
            "products": products,
            "has_more": has_more,
            "url": url,
        }

    def create_price(self, product: str,
                     unit_amount: int,
                     currency: StripeCurrency = StripeCurrency.USD,
                     recurring: Optional[Dict[str, Any]] = None,
                     active: bool = True,
                     metadata: Optional[Dict[str, str]] = None,
                     **kwargs: Any) -> StripePrice:
        data: Dict[str, Any] = {
            "product": product,
            "unit_amount": require_minor_amount(
                unit_amount, allow_zero=True),
            "currency": _require_currency(currency),
            "active": str(active).lower(),
        }
        if recurring:
            for key, val in recurring.items():
                data[f"recurring[{key}]"] = val
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call("prices", data=data, http_method="POST")
        return self._parse_price(result)

    def get_price(self, price_id: str) -> StripePrice:
        result = self._api_call(f"prices/{quote_segment(price_id)}")
        return self._parse_price(result)

    def list_prices(self, limit: int = 10,
                    product: str = "",
                    active: bool = True,
                    **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {"active": str(active).lower()}
        if product:
            params["product"] = product
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("prices", params=params)
        prices_data, has_more, url = page_envelope(result)
        return {
            "prices": [self._parse_price(p) for p in prices_data],
            "has_more": has_more,
            "url": url,
        }

    def _parse_product(self, data: Dict[str, Any]) -> StripeProduct:
        data = dict_or_empty(data)
        return StripeProduct(
            id=id_or_empty(data.get("id")),
            name=text_or_empty(data.get("name")),
            description=text_or_empty(data.get("description")),
            active=bool_or_default(data.get("active"), True),
            created=timestamp_or_zero(data.get("created")),
            images=url_list_or_empty(data.get("images")),
            livemode=bool_or_default(data.get("livemode")),
            metadata=metadata_or_empty(data.get("metadata")),
            package_dimensions=optional_dict(
                data.get("package_dimensions")),
            shippable=optional_bool(data.get("shippable")),
            statement_descriptor=text_or_empty(
                data.get("statement_descriptor"), 128),
            tax_code=id_or_empty(data.get("tax_code")),
            unit_label=text_or_empty(data.get("unit_label"), 128),
            updated=timestamp_or_zero(data.get("updated")),
            url=receipt_url_or_empty(data.get("url")),
            extra=data,
        )

    def _parse_price(self, data: Dict[str, Any]) -> StripePrice:
        data = dict_or_empty(data)
        return StripePrice(
            id=id_or_empty(data.get("id")),
            product=id_or_empty(data.get("product")),
            unit_amount=minor_amount_or_zero(data.get("unit_amount")),
            currency=_parse_currency(data.get("currency")),
            active=bool_or_default(data.get("active"), True),
            billing_scheme=text_or_empty(
                data.get("billing_scheme"), 64) or "per_unit",
            created=timestamp_or_zero(data.get("created")),
            livemode=bool_or_default(data.get("livemode")),
            lookup_key=text_or_empty(data.get("lookup_key"), 255),
            metadata=metadata_or_empty(data.get("metadata")),
            nickname=text_or_empty(data.get("nickname")),
            recurring=optional_dict(data.get("recurring")),
            tax_behavior=text_or_empty(data.get("tax_behavior"), 64),
            tiers=(dict_list_or_empty(data.get("tiers"))
                   if isinstance(data.get("tiers"), list) else None),
            tiers_mode=text_or_empty(data.get("tiers_mode"), 64),
            transform_quantity=optional_dict(
                data.get("transform_quantity")),
            type=text_or_empty(data.get("type"), 64) or "one_time",
            unit_amount_decimal=text_or_empty(
                data.get("unit_amount_decimal"), 64),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Payment intents
    # ------------------------------------------------------------------

    def create_payment_intent(self, amount: int,
                              currency: StripeCurrency = StripeCurrency.USD,
                              customer: str = "",
                              payment_method_types: Optional[List[str]] = None,
                              description: str = "",
                              capture_method: str = "automatic",
                              metadata: Optional[Dict[str, str]] = None,
                              **kwargs: Any) -> StripePaymentIntent:
        data: Dict[str, Any] = {
            "amount": require_minor_amount(amount),
            "currency": _require_currency(currency),
            "capture_method": capture_method,
        }
        if customer:
            data["customer"] = customer
        if payment_method_types:
            for i, pm in enumerate(payment_method_types):
                data[f"payment_method_types[{i}]"] = pm
        if description:
            data["description"] = description
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call(
            "payment_intents", data=data, http_method="POST"
        )
        return self._parse_payment_intent(result)

    def get_payment_intent(self, payment_intent_id: str) -> StripePaymentIntent:
        result = self._api_call(f"payment_intents/{quote_segment(payment_intent_id)}")
        return self._parse_payment_intent(result)

    def confirm_payment_intent(self, payment_intent_id: str,
                               payment_method: str = "",
                               **kwargs: Any) -> StripePaymentIntent:
        data: Dict[str, Any] = {}
        if payment_method:
            data["payment_method"] = payment_method
        data.update(kwargs)

        result = self._api_call(
            f"payment_intents/{quote_segment(payment_intent_id)}/confirm",
            data=data,
            http_method="POST",
        )
        return self._parse_payment_intent(result)

    def capture_payment_intent(self, payment_intent_id: str,
                               amount_to_capture: Optional[int] = None,
                               **kwargs: Any) -> StripePaymentIntent:
        data: Dict[str, Any] = {}
        if amount_to_capture is not None:
            data["amount_to_capture"] = require_minor_amount(
                amount_to_capture)
        data.update(kwargs)

        result = self._api_call(
            f"payment_intents/{quote_segment(payment_intent_id)}/capture",
            data=data,
            http_method="POST",
        )
        return self._parse_payment_intent(result)

    def cancel_payment_intent(self, payment_intent_id: str,
                              cancellation_reason: str = "") -> StripePaymentIntent:
        data = {"cancellation_reason": cancellation_reason} if cancellation_reason else {}
        result = self._api_call(
            f"payment_intents/{quote_segment(payment_intent_id)}/cancel",
            data=data,
            http_method="POST",
        )
        return self._parse_payment_intent(result)

    def _parse_payment_intent(self, data: Dict[str, Any]) -> StripePaymentIntent:
        data = dict_or_empty(data)
        return StripePaymentIntent(
            id=id_or_empty(data.get("id")),
            amount=minor_amount_or_zero(data.get("amount")),
            amount_capturable=minor_amount_or_zero(
                data.get("amount_capturable")),
            amount_details=dict_or_empty(data.get("amount_details")),
            amount_received=minor_amount_or_zero(
                data.get("amount_received")),
            application=id_or_empty(data.get("application")),
            application_fee_amount=optional_minor_amount(
                data.get("application_fee_amount")),
            automatic_payment_methods=optional_dict(
                data.get("automatic_payment_methods")),
            canceled_at=optional_timestamp(data.get("canceled_at")),
            cancellation_reason=text_or_empty(
                data.get("cancellation_reason"), 128),
            capture_method=text_or_empty(
                data.get("capture_method"), 64) or "automatic",
            client_secret=text_or_empty(data.get("client_secret"), 512),
            confirmation_method=text_or_empty(
                data.get("confirmation_method"), 64) or "automatic",
            created=timestamp_or_zero(data.get("created")),
            currency=_parse_currency(data.get("currency")),
            customer=id_or_empty(data.get("customer")),
            description=text_or_empty(data.get("description")),
            invoice=id_or_empty(data.get("invoice")),
            latest_charge=id_or_empty(data.get("latest_charge")),
            livemode=bool_or_default(data.get("livemode")),
            metadata=metadata_or_empty(data.get("metadata")),
            next_action=optional_dict(data.get("next_action")),
            on_behalf_of=id_or_empty(data.get("on_behalf_of")),
            payment_method=id_or_empty(data.get("payment_method")),
            payment_method_types=str_list_or_empty(
                data.get("payment_method_types")),
            processing=optional_dict(data.get("processing")),
            receipt_email=receipt_email_or_empty(data.get("receipt_email")),
            review=id_or_empty(data.get("review")),
            setup_future_usage=text_or_empty(
                data.get("setup_future_usage"), 64),
            shipping=optional_dict(data.get("shipping")),
            statement_descriptor=text_or_empty(
                data.get("statement_descriptor"), 128),
            statement_descriptor_suffix=text_or_empty(
                data.get("statement_descriptor_suffix"), 128),
            status=status_or_default(
                StripePaymentIntentStatus, data.get("status"),
                StripePaymentIntentStatus.REQUIRES_PAYMENT_METHOD),
            transfer_data=optional_dict(data.get("transfer_data")),
            transfer_group=text_or_empty(data.get("transfer_group"), 255),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Refunds
    # ------------------------------------------------------------------

    def create_refund(self, charge: str = "",
                      payment_intent: str = "",
                      amount: Optional[int] = None,
                      reason: str = "",
                      metadata: Optional[Dict[str, str]] = None,
                      **kwargs: Any) -> StripeRefund:
        data: Dict[str, Any] = {}
        if charge:
            data["charge"] = charge
        if payment_intent:
            data["payment_intent"] = payment_intent
        if amount is not None:
            data["amount"] = require_minor_amount(amount)
        if reason:
            data["reason"] = reason
        if metadata:
            for key, val in metadata.items():
                data[f"metadata[{key}]"] = val
        data.update(kwargs)

        result = self._api_call("refunds", data=data, http_method="POST")
        return self._parse_refund(result)

    def get_refund(self, refund_id: str) -> StripeRefund:
        result = self._api_call(f"refunds/{quote_segment(refund_id)}")
        return self._parse_refund(result)

    def list_refunds(self, limit: int = 10,
                     charge: str = "",
                     payment_intent: str = "",
                     **kwargs: Any) -> Dict[str, Any]:
        params: Dict[str, Any] = {}
        if charge:
            params["charge"] = charge
        if payment_intent:
            params["payment_intent"] = payment_intent
        params = stripe_page_params(limit, kwargs, params)

        result = self._api_call("refunds", params=params)
        refunds_data, has_more, url = page_envelope(result)
        return {
            "refunds": [self._parse_refund(r) for r in refunds_data],
            "has_more": has_more,
            "url": url,
        }

    def _parse_refund(self, data: Dict[str, Any]) -> StripeRefund:
        data = dict_or_empty(data)
        return StripeRefund(
            id=id_or_empty(data.get("id")),
            amount=minor_amount_or_zero(data.get("amount")),
            balance_transaction=id_or_empty(
                data.get("balance_transaction")),
            charge=id_or_empty(data.get("charge")),
            created=timestamp_or_zero(data.get("created")),
            currency=_parse_currency(data.get("currency")),
            description=text_or_empty(data.get("description")),
            failure_balance_transaction=id_or_empty(
                data.get("failure_balance_transaction")),
            failure_reason=text_or_empty(data.get("failure_reason"), 128),
            metadata=metadata_or_empty(data.get("metadata")),
            next_action=optional_dict(data.get("next_action")),
            payment_intent=id_or_empty(data.get("payment_intent")),
            reason=text_or_empty(data.get("reason"), 128),
            receipt_number=receipt_number_or_empty(
                data.get("receipt_number")),
            status=status_or_default(
                StripeRefundStatus, data.get("status"),
                StripeRefundStatus.PENDING),
            transfer_reversal=id_or_empty(data.get("transfer_reversal")),
            extra=data,
        )

    # ------------------------------------------------------------------
    # Webhook verification
    # ------------------------------------------------------------------

    def verify_webhook(self, payload: str,
                       stripe_signature: str,
                       webhook_secret: str = "",
                       tolerance: int = 300) -> bool:
        """
        Verify a Stripe webhook signature.

        Args:
            payload: Raw request body.
            stripe_signature: Stripe-Signature header value.
            webhook_secret: Webhook signing secret.
            tolerance: Maximum age of the event in seconds.

        Returns:
            True if the webhook is verified.
        """
        # Slack 硬化模式：畸形签名（None/bytes/非ASCII/空）返回 False 不抛异常。
        # Plain copies only: a str-subclass hook must never
        # run inside verification (stripe-check-b), and the
        # header is bounded (rotation sends a few v1 values,
        # never thousands).
        if not isinstance(payload, str) \
                or not isinstance(stripe_signature, str) \
                or not stripe_signature \
                or len(stripe_signature) > 8192:
            return False
        payload = str(payload)
        stripe_signature = str(stripe_signature)
        secret = webhook_secret or self._webhook_secret
        if not isinstance(secret, str) or not secret:
            return False
        secret = str(secret)

        # A NaN/inf/astronomical tolerance silently disables
        # the replay window (abs(age) > nan is False); the
        # window is finite and at most one hour.
        if isinstance(tolerance, bool) or not isinstance(
                tolerance, (int, float)) \
                or not math.isfinite(tolerance) \
                or tolerance < 0 or tolerance > 3600:
            return False
        elements = {}
        signatures = []
        for item in stripe_signature.split(",")[:32]:
            if "=" in item:
                k, v = item.split("=", 1)
                k, v = k.strip(), v.strip()
                if k == "v1":
                    # Secret rotation sends several v1 values;
                    # any one may match.  A dict would keep
                    # only the last and reject valid events.
                    signatures.append(v)
                elif k == "t":
                    elements[k] = v

        timestamp = elements.get("t", "0")

        if not timestamp or not signatures:
            return False

        try:
            ts = int(timestamp)
            if abs(time.time() - ts) > tolerance:
                return False
        except (ValueError, TypeError):
            return False

        signed_payload = f"{timestamp}.{payload}"
        expected = hmac.new(
            secret.encode("utf-8"),
            signed_payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        for sig in signatures:
            if hmac.compare_digest(sig.encode("utf-8"), expected.encode("utf-8")):
                return True
        return False

    # ------------------------------------------------------------------
    # Internal API call helper
    # ------------------------------------------------------------------

    def _api_call(self, path: str,
                  params: Optional[Dict[str, Any]] = None,
                  data: Optional[Dict[str, Any]] = None,
                  http_method: str = "GET") -> Dict[str, Any]:
        self._check_rate_limit()
        self._mark_request()

        url = self._build_url(path)
        if params:
            from urllib.parse import urlencode
            url = f"{url}?{urlencode(params)}"

        headers = {
            "Authorization": f"Bearer {self.config.access_token or self.config.api_key or ''}",
            "Accept": "application/json",
            "Stripe-Version": "2024-06-20",
        }

        body = None
        if data:
            from urllib.parse import urlencode
            body = urlencode(data).encode("utf-8")
            headers["Content-Type"] = "application/x-www-form-urlencoded"

        self._log_request(http_method, url, headers, body.decode("utf-8") if body else None)

        try:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(
                url,
                data=body,
                headers=headers,
                method=http_method,
            )

            with credential_safe_urlopen(
                req, timeout=self.config.timeout
            ) as response:
                response_body = response.read(16 * 1024 * 1024 + 1).decode("utf-8")
                self._log_response(
                    http_method, url, response.status, response_body
                )
                return json.loads(response_body)

        except urllib.error.HTTPError as e:
            response_body = e.read(1024 * 1024).decode("utf-8", errors="replace")
            self._log_response(http_method, url, e.code, response_body)
            if e.code == 429:
                self._rate_limit_hits += 1
                raise RateLimitError(
                    "Rate limited by Stripe",
                    retry_after=60,
                    adapter_name=self.config.name,
                )
            if e.code in (401, 403):
                raise self._handle_error(
                    "Authentication failed: invalid Stripe API key",
                    status_code=e.code,
                    response_body=response_body,
                )
            raise self._handle_error(
                f"HTTP error {e.code}: {e.reason}",
                status_code=e.code,
                response_body=response_body,
            )
        except (IntegrationError, RateLimitError):
            raise
        except Exception as e:
            raise self._handle_error(f"Request error: {e}")

    def __repr__(self) -> str:
        return (
            f"<StripeAdapter name={self.config.name} "
            f"status={self._status.value} "
            f"account={self._account_id or 'unknown'} "
            f"mode={'live' if self._livemode else 'test'}>"
        )
