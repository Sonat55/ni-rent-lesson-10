"""Data models for the apartment management system.
"""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """Configuration parameters for the apartment management system.

    Attributes
    ----------
    apartments_json_path : str
        Path to the JSON file with apartments.
    tenants_json_path : str
        Path to the JSON file with tenants.
    transfers_json_path : str
        Path to the JSON file with transfers.
    bills_json_path : str
        Path to the JSON file with bills.
    tenants_blacklist_json_path : str
        Path to the JSON file with blacklisted tenants.
    apartment_events_json_path : str
        Path to the JSON file with apartment events.
    max_transfer_pln : float
        Largest allowed single incoming transfer, in PLN.
    max_refund_pln : float
        Largest allowed single refund (outgoing transfer), in PLN.

    """

    apartments_json_path: str = "data/apartments.json"
    tenants_json_path: str = "data/tenants.json"
    transfers_json_path: str = "data/transfers.json"
    bills_json_path: str = "data/bills.json"
    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    apartment_events_json_path: str = "data/apartment_events.json"

    max_transfer_pln: float = 4500.0
    max_refund_pln: float = 2500.0


class Room(BaseModel):
    """A room model in the apartment.

    Attributes
    ----------
    name : str
        Room name.
    area_m2 : float
        Room area in square meters.

    """

    name: str
    area_m2: float


class Apartment(BaseModel):
    """An apartment model containing details about the apartment and its rooms.

    Attributes
    ----------
    key : str
        Unique apartment identifier, used as the key in other data sets.
    name : str
        Human-readable apartment name.
    location : str
        Address or location description.
    area_m2 : float
        Total area in square meters.
    rooms : Dict[str, Room]
        Rooms of the apartment, keyed by room key.

    """

    key: str
    name: str
    location: str
    area_m2: float
    rooms: Dict[str, Room]

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """Load apartments from a JSON file.

        Args:
        ----
            file_path (str): Path to a JSON file containing an object of apartments.

        Returns:
        -------
            Dict[str, Apartment]: Apartments keyed by apartment key.

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """A tenant model in the apartment management system.

    Attributes
    ----------
    name : str
        Tenant's name.
    apartment : str
        Key of the apartment the tenant lives in.
    room : str
        Key of the tenant's room.
    rent_pln : float
        Monthly rent in PLN.
    deposit_pln : float
        Required deposit in PLN.
    date_agreement_from : str
        Agreement start date, format ``YYYY-MM-DD``.
    date_agreement_to : str
        Agreement end date, format ``YYYY-MM-DD``.

    """

    name: str
    apartment: str
    room: str
    rent_pln: float
    deposit_pln: float
    date_agreement_from: str
    date_agreement_to: str

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """Load tenants from a JSON file.

        Args:
        ----
            file_path (str): Path to a JSON file containing an object of tenants.

        Returns:
        -------
            Dict[str, Tenant]: Tenants keyed by tenant key.

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """A blacklist entry for a tenant in the apartment management system.

    Attributes
    ----------
    tenant : str
        Name of the blacklisted tenant.
    reason : str
        Why the tenant was blacklisted.

    """

    tenant: str
    reason: str

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """Load tenant blacklist entries from a JSON file.

        Args:
        ----
            file_path (str): Path to a JSON file containing a list of entries.

        Returns:
        -------
            List[TenantBlacklistEntry]: The loaded entries.

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """A transfer model representing a financial transaction in the apartment management system.

    Attributes
    ----------
    amount_pln : float
        Amount in PLN; negative values are refunds.
    date : str
        Transfer date.
    settlement_year : int | None
        Year the transfer settles, or None if not tied to a period.
    settlement_month : int | None
        Month (1-12) the transfer settles, or None if not tied to a period.
    tenant : str
        Key of the tenant who made (or received) the transfer.
    type : str | None
        Kind of transfer, e.g. ``"deposit"``; None for ordinary payments.

    """

    amount_pln: float
    date: str
    settlement_year: int | None
    settlement_month: int | None
    tenant: str
    type: str | None = None

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """Load transfers from a JSON file.

        Args:
        ----
            file_path (str): Path to a JSON file containing a list of transfers.

        Returns:
        -------
            List[Transfer]: The loaded transfers.

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """A bill model representing a financial obligation in the apartment management system.

    Attributes
    ----------
    amount_pln : float
        Bill amount in PLN.
    date_due : str
        Payment due date.
    apartment : str
        Key of the apartment the bill applies to.
    settlement_year : int
        Year the bill is settled in.
    settlement_month : int
        Month (1-12) the bill is settled in.
    type : str
        Bill category, e.g. electricity or water.

    """

    amount_pln: float
    date_due: str
    apartment: str
    settlement_year: int
    settlement_month: int
    type: str

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """Load bills from a JSON file.

        Args:
        ----
            file_path (str): Path to a JSON file containing a list of bills.

        Returns:
        -------
            List[Bill]: The loaded bills.

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """An apartment settlement model representing the financial summary for an apartment
    in a given month and year.

    Attributes
    ----------
    key : str
        Settlement identifier, formatted ``{apartment}-{year}-{month}``.
    apartment : str
        Key of the apartment.
    month : int
        Settlement month (1-12).
    year : int
        Settlement year.
    total_due_pln : float
        Total costs due for the apartment, in PLN.
    total_transfers_pln : float
        Total received transfers in PLN (default 0.0).
    balance_pln : float
        Balance in PLN (default 0.0).

    """

    key: str
    apartment: str
    month: int
    year: int
    total_due_pln: float
    total_transfers_pln: float = 0.0
    balance_pln: float = 0.0


class TenantSettlement(BaseModel):
    """A tenant settlement model representing the financial summary for a tenant
    in a given month and year.

    Attributes
    ----------
    tenant : str
        Name of the tenant.
    apartment_settlement : str
        Key of the apartment settlement this share comes from.
    month : int
        Settlement month (1-12).
    year : int
        Settlement year.
    total_due_pln : float
        Tenant's share of the costs, in PLN.
    total_transfers_pln : float
        Total transfers paid by the tenant in PLN (default 0.0).
    balance_pln : float
        Balance in PLN (default 0.0).

    """

    tenant: str
    apartment_settlement: str
    month: int
    year: int
    total_due_pln: float
    total_transfers_pln: float = 0.0
    balance_pln: float = 0.0


class ApartmentEvent(BaseModel):
    """An apartment event model representing an event or issue related to an apartment.

    Attributes
    ----------
    date : str
        Date of the event.
    apartment : str
        Key of the apartment concerned.
    amount_pln : float | None
        Cost related to the event in PLN, if any.
    tenant : str | None
        Tenant involved in the event, if any.
    description : str
        What happened.
    solved : bool
        Whether the issue is resolved (default False).

    """

    date: str
    apartment: str
    amount_pln: float | None = None
    tenant: str | None = None
    description: str
    solved: bool = False

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """Load apartment events from a JSON file.

        Args:
        ----
            file_path (str): Path to a JSON file containing a list of events.

        Returns:
        -------
            List[ApartmentEvent]: The loaded events.

        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
