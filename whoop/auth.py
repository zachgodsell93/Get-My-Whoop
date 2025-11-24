"""
OAuth 2.0 authentication for Whoop API.
"""

import os
import secrets
import webbrowser
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional
from urllib.parse import urlencode
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class WhoopAuth:
    """Handles OAuth 2.0 authentication flow for Whoop API."""

    AUTH_URL = "https://api.prod.whoop.com/oauth/oauth2/auth"
    TOKEN_URL = "https://api.prod.whoop.com/oauth/oauth2/token"
    REVOKE_URL = "https://api.prod.whoop.com/oauth/revoke"

    # Available scopes
    SCOPES = [
        "offline",  # Get refresh token
        "read:profile",
        "read:body_measurement",
        "read:recovery",
        "read:cycles",
        "read:sleep",
        "read:workout",
    ]

    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ):
        """
        Initialize Whoop OAuth handler.

        Args:
            client_id: Whoop API client ID (from .env if not provided)
            client_secret: Whoop API client secret (from .env if not provided)
            redirect_uri: OAuth redirect URI (from .env if not provided)
        """
        self.client_id = client_id or os.getenv("WHOOP_CLIENT_ID")
        self.client_secret = client_secret or os.getenv("WHOOP_CLIENT_SECRET")
        self.redirect_uri = redirect_uri or os.getenv("WHOOP_REDIRECT_URI")

        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            raise ValueError(
                "Missing required OAuth credentials. Please set WHOOP_CLIENT_ID, "
                "WHOOP_CLIENT_SECRET, and WHOOP_REDIRECT_URI in .env file."
            )

        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None

    def get_authorization_url(self, scopes: Optional[list[str]] = None) -> tuple[str, str]:
        """
        Generate the authorization URL for user to approve access.

        Args:
            scopes: List of scopes to request. If None, requests all scopes.

        Returns:
            Tuple of (authorization_url, state) where state is CSRF protection token
        """
        if scopes is None:
            scopes = self.SCOPES

        # Generate CSRF state token (min 8 characters)
        state = secrets.token_urlsafe(16)

        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(scopes),
            "state": state,
        }

        auth_url = f"{self.AUTH_URL}?{urlencode(params)}"
        return auth_url, state

    def start_authorization_flow(self, scopes: Optional[list[str]] = None) -> str:
        """
        Start OAuth flow by opening browser to authorization URL.

        Args:
            scopes: List of scopes to request

        Returns:
            The state token for CSRF validation
        """
        auth_url, state = self.get_authorization_url(scopes)
        print(f"\nOpening browser for Whoop authorization...")
        print(f"If browser doesn't open, visit: {auth_url}\n")
        webbrowser.open(auth_url)
        return state

    def exchange_code_for_token(self, authorization_code: str) -> Dict[str, any]:
        """
        Exchange authorization code for access token.

        Args:
            authorization_code: The code received from OAuth callback

        Returns:
            Token response with access_token, refresh_token, expires_in, etc.

        Raises:
            requests.exceptions.RequestException: If token exchange fails
        """
        data = {
            "grant_type": "authorization_code",
            "code": authorization_code,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": self.redirect_uri,
        }

        response = requests.post(self.TOKEN_URL, data=data)
        response.raise_for_status()

        token_data = response.json()
        self._update_tokens(token_data)

        return token_data

    def refresh_access_token(self, refresh_token: Optional[str] = None) -> Dict[str, any]:
        """
        Refresh the access token using a refresh token.

        Args:
            refresh_token: Refresh token to use. Uses stored token if not provided.

        Returns:
            New token response

        Raises:
            requests.exceptions.RequestException: If token refresh fails
        """
        token_to_use = refresh_token or self.refresh_token
        if not token_to_use:
            raise ValueError("No refresh token available")

        data = {
            "grant_type": "refresh_token",
            "refresh_token": token_to_use,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }

        response = requests.post(self.TOKEN_URL, data=data)
        response.raise_for_status()

        token_data = response.json()
        self._update_tokens(token_data)

        return token_data

    def _update_tokens(self, token_data: Dict[str, any]):
        """Update stored tokens from token response."""
        self.access_token = token_data.get("access_token")
        self.refresh_token = token_data.get("refresh_token", self.refresh_token)

        # Calculate expiration time
        expires_in = token_data.get("expires_in", 3600)
        self.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    def is_token_expired(self) -> bool:
        """Check if the current access token is expired or about to expire."""
        if not self.token_expires_at:
            return True

        # Consider token expired if it expires in less than 5 minutes
        return datetime.now(timezone.utc) >= (self.token_expires_at - timedelta(minutes=5))

    def ensure_valid_token(self):
        """
        Ensure we have a valid access token, refreshing if necessary.

        Raises:
            ValueError: If no refresh token is available and token is expired
        """
        if self.is_token_expired():
            if not self.refresh_token:
                raise ValueError(
                    "Access token expired and no refresh token available. "
                    "Please re-authenticate."
                )
            self.refresh_access_token()

    def get_auth_header(self) -> Dict[str, str]:
        """
        Get the Authorization header with current access token.

        Returns:
            Dictionary with Authorization header

        Raises:
            ValueError: If no valid access token is available
        """
        self.ensure_valid_token()

        if not self.access_token:
            raise ValueError("No access token available. Please authenticate first.")

        return {"Authorization": f"Bearer {self.access_token}"}

    def revoke_token(self, token: Optional[str] = None):
        """
        Revoke an access or refresh token.

        Args:
            token: Token to revoke. Uses current access token if not provided.
        """
        token_to_revoke = token or self.access_token
        if not token_to_revoke:
            raise ValueError("No token to revoke")

        data = {
            "token": token_to_revoke,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }

        response = requests.post(self.REVOKE_URL, data=data)
        response.raise_for_status()

        # Clear stored tokens if we revoked the current one
        if token_to_revoke == self.access_token:
            self.access_token = None
            self.token_expires_at = None
        if token_to_revoke == self.refresh_token:
            self.refresh_token = None

    def set_tokens(
        self,
        access_token: str,
        refresh_token: Optional[str] = None,
        expires_at: Optional[datetime] = None,
    ):
        """
        Manually set tokens (e.g., when loading from database).

        Args:
            access_token: The access token
            refresh_token: The refresh token (optional)
            expires_at: Token expiration datetime (optional)
        """
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.token_expires_at = expires_at
