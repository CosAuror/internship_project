"""Unit tests for customer personalization profile module."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from rag.personalization import get_customer_profile


@pytest.mark.asyncio
async def test_get_customer_profile_existing() -> None:
    """Test fetching profile for existing customer with purchase history."""
    mock_session = AsyncMock()
    mock_result = AsyncMock()
    mock_result.single = AsyncMock(
        return_value={
            "segment": "premium",
            "preferred_brands": ["brand-apple", "brand-sony"],
            "avg_price": 55000.0,
            "purchase_count": 8,
        }
    )
    mock_session.run = AsyncMock(return_value=mock_result)

    profile = await get_customer_profile(mock_session, "cust-0001")
    assert profile.customer_id == "cust-0001"
    assert profile.segment == "premium"
    assert profile.preferred_brand_ids == ["brand-apple", "brand-sony"]
    assert profile.avg_purchase_price == 55000.0
    assert profile.purchase_count == 8


@pytest.mark.asyncio
async def test_get_customer_profile_not_found() -> None:
    """Test default fallback profile for unknown customer."""
    mock_session = AsyncMock()
    mock_result = AsyncMock()
    mock_result.single = AsyncMock(return_value=None)
    mock_session.run = AsyncMock(return_value=mock_result)

    profile = await get_customer_profile(mock_session, "cust-unknown")
    assert profile.customer_id == "cust-unknown"
    assert profile.segment == "standard"
    assert profile.preferred_brand_ids == []
