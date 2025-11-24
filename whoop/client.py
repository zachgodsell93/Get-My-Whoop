"""
Main Whoop API client with rate limiting and pagination support.
"""

import time
from datetime import datetime
from typing import Dict, List, Optional, Any
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .auth import WhoopAuth


class RateLimiter:
    """Simple rate limiter to respect API limits."""

    def __init__(self, max_per_minute: int = 100, max_per_day: int = 10000):
        self.max_per_minute = max_per_minute
        self.max_per_day = max_per_day
        self.minute_requests: List[float] = []
        self.day_requests: List[float] = []

    def wait_if_needed(self):
        """Wait if we're approaching rate limits."""
        now = time.time()

        # Clean old requests from tracking
        minute_ago = now - 60
        day_ago = now - 86400

        self.minute_requests = [t for t in self.minute_requests if t > minute_ago]
        self.day_requests = [t for t in self.day_requests if t > day_ago]

        # Check minute limit
        if len(self.minute_requests) >= self.max_per_minute:
            sleep_time = 60 - (now - self.minute_requests[0])
            if sleep_time > 0:
                print(f"Rate limit: Sleeping for {sleep_time:.1f}s (minute limit)")
                time.sleep(sleep_time)
                now = time.time()
                self.minute_requests = []

        # Check day limit
        if len(self.day_requests) >= self.max_per_day:
            sleep_time = 86400 - (now - self.day_requests[0])
            if sleep_time > 0:
                print(f"Rate limit: Sleeping for {sleep_time/3600:.1f}h (day limit)")
                time.sleep(sleep_time)
                now = time.time()
                self.day_requests = []

        # Record this request
        self.minute_requests.append(now)
        self.day_requests.append(now)


class WhoopClient:
    """Main client for interacting with Whoop API v2."""

    BASE_URL = "https://api.prod.whoop.com"

    def __init__(self, auth: Optional[WhoopAuth] = None):
        """
        Initialize Whoop API client.

        Args:
            auth: WhoopAuth instance. Creates new one if not provided.
        """
        self.auth = auth or WhoopAuth()
        self.rate_limiter = RateLimiter()

        # Configure session with retries
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Make an authenticated API request with rate limiting.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            params: Query parameters
            data: Request body data

        Returns:
            JSON response

        Raises:
            requests.exceptions.RequestException: For API errors
        """
        # Wait if needed for rate limiting
        self.rate_limiter.wait_if_needed()

        # Build URL
        url = f"{self.BASE_URL}{endpoint}"

        # Get auth headers
        headers = self.auth.get_auth_header()

        # Make request
        response = self.session.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            json=data,
            timeout=30,
        )

        # Handle rate limit response
        if response.status_code == 429:
            reset_time = int(response.headers.get("X-RateLimit-Reset", 60))
            print(f"Rate limited by server. Waiting {reset_time}s...")
            time.sleep(reset_time)
            # Retry the request
            return self._make_request(method, endpoint, params, data)

        # Raise for other errors
        response.raise_for_status()

        return response.json()

    def _paginate(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Handle pagination for endpoints that return paginated results.

        Args:
            endpoint: API endpoint
            params: Query parameters
            limit: Maximum number of records to fetch (None for all)

        Returns:
            List of all records from all pages
        """
        if params is None:
            params = {}

        all_records = []
        next_token = None
        page_count = 0

        while True:
            # Add next token to params if we have one
            if next_token:
                params["nextToken"] = next_token

            # Make request
            response = self._make_request("GET", endpoint, params=params)

            # Extract records
            records = response.get("records", [])
            all_records.extend(records)

            page_count += 1
            print(f"Fetched page {page_count}: {len(records)} records (total: {len(all_records)})")

            # Check if we've hit the limit
            if limit and len(all_records) >= limit:
                all_records = all_records[:limit]
                break

            # Check for next page
            next_token = response.get("next_token")
            if not next_token:
                break

        return all_records

    # User Profile Endpoints

    def get_user_profile(self) -> Dict[str, Any]:
        """Get basic user profile (name, email)."""
        return self._make_request("GET", "/developer/v2/user/profile/basic")

    def get_body_measurement(self) -> Dict[str, Any]:
        """Get user body measurements (height, weight, max HR)."""
        return self._make_request("GET", "/developer/v2/user/measurement/body")

    # Cycle Endpoints

    def get_cycles(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get physiological cycles.

        Args:
            start_date: Start date (ISO 8601 format)
            end_date: End date (ISO 8601 format)
            limit: Maximum number of records

        Returns:
            List of cycle records
        """
        params = {}
        if start_date:
            params["start"] = start_date
        if end_date:
            params["end"] = end_date

        return self._paginate("/developer/v2/cycle", params=params, limit=limit)

    def get_cycle(self, cycle_id: int) -> Dict[str, Any]:
        """Get a specific cycle by ID."""
        return self._make_request("GET", f"/developer/v2/cycle/{cycle_id}")

    # Sleep Endpoints

    def get_sleeps(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get sleep sessions.

        Args:
            start_date: Start date (ISO 8601 format)
            end_date: End date (ISO 8601 format)
            limit: Maximum number of records

        Returns:
            List of sleep records
        """
        params = {}
        if start_date:
            params["start"] = start_date
        if end_date:
            params["end"] = end_date

        return self._paginate("/developer/v2/activity/sleep", params=params, limit=limit)

    def get_sleep(self, sleep_id: str) -> Dict[str, Any]:
        """Get a specific sleep session by ID (UUID)."""
        return self._make_request("GET", f"/developer/v2/activity/sleep/{sleep_id}")

    def get_sleep_for_cycle(self, cycle_id: int) -> List[Dict[str, Any]]:
        """Get sleep data for a specific cycle."""
        response = self._make_request("GET", f"/developer/v2/cycle/{cycle_id}/sleep")
        return response.get("records", [])

    # Recovery Endpoints

    def get_recoveries(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get recovery data.

        Args:
            start_date: Start date (ISO 8601 format)
            end_date: End date (ISO 8601 format)
            limit: Maximum number of records

        Returns:
            List of recovery records
        """
        params = {}
        if start_date:
            params["start"] = start_date
        if end_date:
            params["end"] = end_date

        return self._paginate("/developer/v2/recovery", params=params, limit=limit)

    def get_recovery_for_cycle(self, cycle_id: int) -> Dict[str, Any]:
        """Get recovery data for a specific cycle."""
        return self._make_request("GET", f"/developer/v2/cycle/{cycle_id}/recovery")

    # Workout Endpoints

    def get_workouts(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get workout activities.

        Args:
            start_date: Start date (ISO 8601 format)
            end_date: End date (ISO 8601 format)
            limit: Maximum number of records

        Returns:
            List of workout records
        """
        params = {}
        if start_date:
            params["start"] = start_date
        if end_date:
            params["end"] = end_date

        return self._paginate("/developer/v2/activity/workout", params=params, limit=limit)

    def get_workout(self, workout_id: str) -> Dict[str, Any]:
        """Get a specific workout by ID (UUID)."""
        return self._make_request("GET", f"/developer/v2/activity/workout/{workout_id}")
