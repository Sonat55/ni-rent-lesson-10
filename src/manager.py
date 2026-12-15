"""Manager class for handling apartment management operations.
"""

from typing import List
from datetime import datetime

from src.models import (
    Apartment,
    Bill,
    Parameters,
    Tenant,
    ApartmentEvent,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
    ApartmentSettlement,
)


class Manager:
    """Manager class responsible for loading data and providing methods
    to manage apartments, tenants, transfers, bills, and apartment events.

    Attributes
    ----------
    parameters : Parameters
        Configuration with paths to the JSON data files and numeric limits.
    apartments : Dict[str, Apartment]
        Apartments keyed by apartment key.
    tenants : Dict[str, Tenant]
        Tenants keyed by tenant key (the key used in ``Transfer.tenant``).
    transfers : List[Transfer]
        All money transfers (rent payments, deposits, refunds).
    bills : List[Bill]
        All bills (e.g. utilities) charged to apartments.
    tenants_blacklist : List[TenantBlacklistEntry]
        Tenants that were blacklisted, with the reason.
    apartment_events : List[ApartmentEvent]
        Events/issues reported for apartments. Empty until
        :meth:`load_additional_data` is called.

    """

    def __init__(self, parameters: Parameters):
        """Create a manager and immediately load the main data files.

        Args:
        ----
            parameters (Parameters): Paths to the data files and limits.

        """
        self.parameters = parameters

        self.apartments = {}
        self.tenants = {}
        self.transfers = []
        self.bills = []
        self.tenants_blacklist = []
        self.apartment_events = []

        self.load_data()

    def load_data(self):
        """Load apartments, tenants, transfers, bills and blacklist from the
        JSON files given in ``parameters``. Called automatically by ``__init__``.
        """
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """Load additional data (apartment events) from the JSON file given in
        ``parameters``. Not called by ``__init__``; call it explicitly.
        """
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """Generate a report of apartment events for a given apartment key.

        Args:
        ----
            apartment_key (str): Key of the apartment to report on.
            only_unsolved (bool): If True (default) return only unsolved
                events, otherwise return all events.

        Returns:
        -------
            List[ApartmentEvent]: Matching events (possibly empty).

        Raises:
        ------
            ValueError: If the apartment key does not exist.

        """
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return [
            event
            for event in self.apartment_events
            if event.apartment == apartment_key
            and (not event.solved or not only_unsolved)
        ]

    def check_tenants_apartment_keys(self) -> bool:
        """Check that every tenant is assigned to an existing apartment.

        Returns:
        -------
            bool: True if all tenants' apartment keys exist in ``apartments``,
            False otherwise.

        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """Get an apartment by its key.

        Args:
        ----
            apartment_key (str): Key of the apartment.

        Returns:
        -------
            Apartment | None: The apartment, or None if the key is unknown.

        """
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """Calculate the total bill costs for an apartment, optionally filtered
        by settlement year and/or month.

        Args:
        ----
            apartment_key (str): Key of the apartment.
            year (int | None): Settlement year to include; None means all years.
            month (int | None): Settlement month (1-12) to include; None means
                all months.

        Returns:
        -------
            float | None: Sum of matching bills in PLN (0.0 if none match),
            or None if the apartment key does not exist.

        Raises:
        ------
            ValueError: If ``month`` is given and is not between 1 and 12.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_apartment_costs("apart-polanka")  # all bills
            >>> manager.get_apartment_costs("apart-polanka", year=2024, month=3)
            >>> manager.get_apartment_costs("unknown-key") is None
            True

        """
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if (
                bill.apartment == apartment_key
                and (year is None or bill.settlement_year == year)
                and (month is None or bill.settlement_month == month)
            ):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement | None:
        """Build the settlement of an apartment for a given month.

        Args:
        ----
            apartment_key (str): Key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            ApartmentSettlement | None: Settlement whose ``total_due_pln`` is
            the sum of the bills for that month, or None if the apartment
            does not exist.

        Raises:
        ------
            ValueError: If ``month`` is not between 1 and 12.

        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None

        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost,
        )

    def create_tenants_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement] | None:
        """Split an apartment settlement equally between its tenants.

        Args:
        ----
            apartment_settlement (ApartmentSettlement): Settlement to split.

        Returns:
        -------
            List[TenantSettlement] | None: One settlement per tenant living in
            the apartment (empty list if there are none), or None if the
            apartment does not exist.

        Raises:
        ------
            ValueError: If the settlement's month is not between 1 and 12.

        """
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [
            tenant
            for tenant in self.tenants.values()
            if tenant.apartment == apartment_settlement.apartment
        ]
        if not tenants_in_apartment:
            return []

        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln
                / len(tenants_in_apartment),
            )
            for tenant in tenants_in_apartment
        ]

    def get_debtors(self, apartment_key: str, year: int, month: int) -> List[str]:
        """Find tenants who paid less than their share for a given month.

        Args:
        ----
            apartment_key (str): Key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            List[str]: Names of tenants whose transfers for that month are
            lower than their share of the apartment's costs.

        Raises:
        ------
            ValueError: If ``month`` is not between 1 and 12.

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_debtors("apart-polanka", year=2024, month=3)
            ['Jan Kowalski']

        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        output = []
        settlement = self.get_settlement(apartment_key, year, month)
        tenant_settlements = self.create_tenants_settlements(settlement)

        for tenant_settlement in tenant_settlements:
            tenant_transfers = [
                transfer
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant_settlement.tenant
                and transfer.settlement_year == year
                and transfer.settlement_month == month
            ]
            total_paid = sum(
                transfer.amount_pln
                for transfer in tenant_transfers
                if transfer.settlement_year == year
                and transfer.settlement_month == month
            )
            if total_paid < tenant_settlement.total_due_pln:
                output.append(tenant_settlement.tenant)
        return output

    def calculate_tax(self, year: int, month: int, tax_rate: float) -> float:
        """Calculate tax on the income from transfers in a given month.

        Args:
        ----
            year (int): Settlement year.
            month (int): Settlement month.
            tax_rate (float): Tax rate as a fraction (e.g. 0.085 for 8.5%).

        Returns:
        -------
            float: Tax in PLN, rounded to whole zlotys.

        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """Compare deposits actually paid with deposits required by agreements.

        Returns:
        -------
            float: Total deposit transfers minus total ``deposit_pln`` of all
            tenants. Zero means exact, negative means a shortfall.

        """
        total_deposits = 0.0
        total_due = 0.0
        for _, tenant in self.tenants.items():
            total_deposits += sum(
                transfer.amount_pln
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant.name
                and transfer.type == "deposit"
            )
            total_due += tenant.deposit_pln

        return total_deposits - total_due

    def get_annual_balance(self, year: int) -> float:
        """Calculate the annual balance for a given year based on transfers and bills.

        Args:
        ----
            year (int): The year for which to calculate the balance.

        Returns:
        -------
            float: The annual balance (income from transfers minus bills,
            in PLN).

        Example:
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_annual_balance(year=2024)  # income minus bills, PLN

        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year
        )
        total_due = sum(
            bill.amount_pln for bill in self.bills if bill.settlement_year == year
        )
        return total_income - total_due

    def has_any_bills(self, apartment_key: str, year: int, month: int) -> bool:
        """Check if there are any bills for an apartment in a given month.

        Args:
        ----
            apartment_key (str): Key of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            bool: True if at least one matching bill exists.

        Raises:
        ------
            ValueError: If ``month`` is not between 1 and 12, or the
                apartment key does not exist.

        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return any(
            bill
            for bill in self.bills
            if bill.apartment == apartment_key
            and bill.settlement_year == year
            and bill.settlement_month == month
        )

    def check_transfers_amount_range(self) -> bool:
        """Check that all transfers are within the limits from ``parameters``.

        Returns:
        -------
            bool: False if any transfer exceeds ``max_transfer_pln`` or is a
            refund larger than ``max_refund_pln``, otherwise True.

        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """Check if a tenant is in the blacklist.

        Args:
        ----
            tenant_name (str): Tenant identifier as stored in the blacklist.

        Returns:
        -------
            bool: True if the tenant is blacklisted.

        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """Check that every transfer belongs to a known tenant and falls in
        the years of that tenant's agreement.

        Returns:
        -------
            bool: False if a transfer references an unknown tenant or its
            settlement year is outside the agreement's years, otherwise True.

        """
        for transfer in self.transfers:
            if transfer.tenant not in self.tenants:
                return False
            if (
                transfer.settlement_year is not None
                and transfer.settlement_month is not None
            ):
                agreement_from = self.tenants[transfer.tenant].date_agreement_from
                agreement_from = datetime.strptime(agreement_from, "%Y-%m-%d").date()
                agreement_to = self.tenants[transfer.tenant].date_agreement_to
                agreement_to = datetime.strptime(agreement_to, "%Y-%m-%d").date()
                if (transfer.settlement_year < agreement_from.year) or (
                    transfer.settlement_year > agreement_to.year
                ):
                    return False

        return True
