#!/usr/bin/env python3
"""
Initial sync script for Whoop data.
Performs one-time extraction of all historical data from Whoop API.

Usage:
    python scripts/initial_sync.py
"""

import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.validators import has_score_data
from models.schema import User, Cycle, Sleep, Recovery, Workout, SyncStatus
from config import DatabaseManager
from whoop import WhoopAuth, WhoopClient


def load_existing_auth(db: DatabaseManager) -> Optional[WhoopAuth]:
    """Load authentication from existing user in database."""
    with db.get_session() as session:
        user = session.query(User).first()
        if not user:
            return None

        if not user.access_token or not user.refresh_token:
            return None

        print(f"✓ Found existing user: {user.email}")
        print("✓ Loading stored authentication tokens...")

        # Create auth object and set tokens
        auth = WhoopAuth()
        auth.set_tokens(
            access_token=user.access_token,
            refresh_token=user.refresh_token,
            expires_at=datetime.fromisoformat(user.token_expires_at) if user.token_expires_at else None
        )

        # Test if tokens are valid by making a simple request
        try:
            from whoop import WhoopClient
            client = WhoopClient(auth=auth)
            client.get_user_profile()
            print("✓ Authentication tokens are valid!")
            return auth
        except Exception as e:
            print(f"⚠ Stored tokens are invalid or expired: {e}")
            return None


def authenticate() -> WhoopAuth:
    """Perform OAuth authentication flow."""
    print("=" * 60)
    print("WHOOP API AUTHENTICATION")
    print("=" * 60)

    auth = WhoopAuth()

    # Start authorization flow
    state = auth.start_authorization_flow()

    print("\nAfter authorizing in your browser, you'll be redirected to:")
    print(f"{auth.redirect_uri}?code=XXXXX&state={state}")
    print("\nPlease paste the FULL redirect URL here:")

    redirect_url = input("Redirect URL: ").strip()

    # Extract code from URL
    try:
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(redirect_url)
        params = parse_qs(parsed.query)

        returned_state = params.get("state", [None])[0]
        code = params.get("code", [None])[0]

        if not code:
            raise ValueError("No authorization code found in URL")

        if returned_state != state:
            raise ValueError("State mismatch! Possible CSRF attack.")

        # Exchange code for token
        print("\nExchanging authorization code for access token...")
        token_data = auth.exchange_code_for_token(code)

        print(f"✓ Authentication successful!")
        print(
            f"  Access token expires in {token_data.get('expires_in', 'unknown')}s")

        return auth

    except Exception as e:
        print(f"\n✗ Authentication failed: {e}")
        sys.exit(1)


def sync_user_profile(client: WhoopClient, db: DatabaseManager) -> User:
    """Sync user profile and body measurements."""
    print("\n" + "=" * 60)
    print("SYNCING USER PROFILE")
    print("=" * 60)

    # Get profile data
    print("Fetching user profile...")
    profile = client.get_user_profile()
    body_data = client.get_body_measurement()

    with db.get_session() as session:
        # Check if user exists
        user = session.query(User).filter_by(
            whoop_user_id=profile["user_id"]
        ).first()

        if user:
            print(f"✓ Found existing user: {profile.get('email')}")
            # Update existing user
            user.email = profile.get("email")
            user.first_name = profile.get("first_name")
            user.last_name = profile.get("last_name")
            user.height_meter = body_data.get("height_meter")
            user.weight_kilogram = body_data.get("weight_kilogram")
            user.max_heart_rate = body_data.get("max_heart_rate")
            user.updated_at = datetime.now(timezone.utc).isoformat()
        else:
            print(f"✓ Creating new user: {profile.get('email')}")
            # Create new user
            user = User(
                whoop_user_id=profile["user_id"],
                email=profile.get("email"),
                first_name=profile.get("first_name"),
                last_name=profile.get("last_name"),
                height_meter=body_data.get("height_meter"),
                weight_kilogram=body_data.get("weight_kilogram"),
                max_heart_rate=body_data.get("max_heart_rate"),
            )
            session.add(user)

        # Store auth tokens
        user.access_token = client.auth.access_token
        user.refresh_token = client.auth.refresh_token
        user.token_expires_at = client.auth.token_expires_at.isoformat(
        ) if client.auth.token_expires_at else None

        session.commit()
        session.refresh(user)

        # Access attributes before session closes
        user_id = user.id
        first_name = user.first_name
        last_name = user.last_name
        email = user.email
        height = user.height_meter
        weight = user.weight_kilogram
        max_hr = user.max_heart_rate

        print(f"\nUser Profile:")
        print(f"  Name: {first_name} {last_name}")
        print(f"  Email: {email}")
        print(f"  Height: {height}m")
        print(f"  Weight: {weight}kg")
        print(f"  Max HR: {max_hr} bpm")

    # Return a detached user object with id accessible
    # Query again to get a fresh instance
    with db.get_session() as session:
        user = session.query(User).filter_by(id=user_id).first()
        # Make object usable outside session by accessing needed attributes
        user.id  # Force load
        session.expunge(user)  # Detach from session
        return user


def sync_cycles(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync all cycle data."""
    print("\n" + "=" * 60)
    print("SYNCING CYCLES")
    print("=" * 60)

    print("Fetching all cycles...")
    cycles = client.get_cycles()

    with db.get_session() as session:
        synced_count = 0
        skipped_count = 0

        for cycle_data in cycles:
            # Check if already exists
            existing = session.query(Cycle).filter_by(
                whoop_cycle_id=cycle_data["id"]
            ).first()

            if existing:
                skipped_count += 1
                continue

            # Extract score data if available
            score = cycle_data.get("score") if has_score_data(
                cycle_data) else None

            cycle = Cycle(
                whoop_cycle_id=cycle_data["id"],
                user_id=user.id,
                start_time=cycle_data["start"],
                end_time=cycle_data.get("end"),
                timezone_offset=cycle_data.get("timezone_offset"),
                score_state=cycle_data.get("score_state"),
                strain=score.get("strain") if score else None,
                kilojoule=score.get("kilojoule") if score else None,
                average_heart_rate=score.get(
                    "average_heart_rate") if score else None,
                max_heart_rate=score.get("max_heart_rate") if score else None,
                created_at=cycle_data.get("created_at"),
                updated_at=cycle_data.get("updated_at"),
            )
            session.add(cycle)
            synced_count += 1

        session.commit()

        print(
            f"✓ Synced {synced_count} cycles (skipped {skipped_count} existing)")

        # Update sync status
        _update_sync_status(session, user.id, "cycles", synced_count)


def sync_sleeps(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync all sleep data."""
    print("\n" + "=" * 60)
    print("SYNCING SLEEP DATA")
    print("=" * 60)

    print("Fetching all sleep sessions...")
    sleeps = client.get_sleeps()

    with db.get_session() as session:
        synced_count = 0
        skipped_count = 0

        for sleep_data in sleeps:
            # Check if already exists
            existing = session.query(Sleep).filter_by(
                whoop_sleep_id=sleep_data["id"]
            ).first()

            if existing:
                skipped_count += 1
                continue

            # Extract score data if available
            score = sleep_data.get("score") if has_score_data(
                sleep_data) else None
            stage_summary = score.get("stage_summary") if score else None
            sleep_needed = score.get("sleep_needed") if score else None

            sleep = Sleep(
                whoop_sleep_id=sleep_data["id"],
                whoop_cycle_id=sleep_data.get("cycle_id"),
                user_id=user.id,
                start_time=sleep_data["start"],
                end_time=sleep_data["end"],
                timezone_offset=sleep_data.get("timezone_offset"),
                is_nap=sleep_data.get("nap", False),
                score_state=sleep_data.get("score_state"),
                # Stage summary
                total_in_bed_milli=stage_summary.get(
                    "total_in_bed_time_milli") if stage_summary else None,
                total_awake_milli=stage_summary.get(
                    "total_awake_time_milli") if stage_summary else None,
                total_no_data_milli=stage_summary.get(
                    "total_no_data_time_milli") if stage_summary else None,
                total_light_sleep_milli=stage_summary.get(
                    "total_light_sleep_time_milli") if stage_summary else None,
                total_slow_wave_sleep_milli=stage_summary.get(
                    "total_slow_wave_sleep_time_milli") if stage_summary else None,
                total_rem_sleep_milli=stage_summary.get(
                    "total_rem_sleep_time_milli") if stage_summary else None,
                sleep_cycle_count=stage_summary.get(
                    "sleep_cycle_count") if stage_summary else None,
                disturbance_count=stage_summary.get(
                    "disturbance_count") if stage_summary else None,
                # Sleep needed
                baseline_need_milli=sleep_needed.get(
                    "baseline_milli") if sleep_needed else None,
                need_from_sleep_debt_milli=sleep_needed.get(
                    "need_from_sleep_debt_milli") if sleep_needed else None,
                need_from_strain_milli=sleep_needed.get(
                    "need_from_recent_strain_milli") if sleep_needed else None,
                need_from_nap_milli=sleep_needed.get(
                    "need_from_recent_nap_milli") if sleep_needed else None,
                # Performance
                respiratory_rate=score.get(
                    "respiratory_rate") if score else None,
                sleep_performance_pct=score.get(
                    "sleep_performance_percentage") if score else None,
                sleep_consistency_pct=score.get(
                    "sleep_consistency_percentage") if score else None,
                sleep_efficiency_pct=score.get(
                    "sleep_efficiency_percentage") if score else None,
                created_at=sleep_data.get("created_at"),
                updated_at=sleep_data.get("updated_at"),
            )
            session.add(sleep)
            synced_count += 1

        session.commit()

        print(
            f"✓ Synced {synced_count} sleep sessions (skipped {skipped_count} existing)")

        # Update sync status
        _update_sync_status(session, user.id, "sleeps", synced_count)


def sync_recoveries(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync all recovery data."""
    print("\n" + "=" * 60)
    print("SYNCING RECOVERY DATA")
    print("=" * 60)

    print("Fetching all recovery data...")
    recoveries = client.get_recoveries()

    with db.get_session() as session:
        synced_count = 0
        skipped_count = 0

        for recovery_data in recoveries:
            # Check if already exists (use cycle_id as unique identifier)
            existing = session.query(Recovery).filter_by(
                whoop_cycle_id=recovery_data["cycle_id"]
            ).first()

            if existing:
                skipped_count += 1
                continue

            # Extract score data if available
            score = recovery_data.get("score") if has_score_data(
                recovery_data) else None

            recovery = Recovery(
                whoop_cycle_id=recovery_data["cycle_id"],
                whoop_sleep_id=recovery_data.get("sleep_id"),
                user_id=user.id,
                score_state=recovery_data.get("score_state"),
                user_calibrating=score.get(
                    "user_calibrating") if score else None,
                recovery_score=score.get("recovery_score") if score else None,
                resting_heart_rate=score.get(
                    "resting_heart_rate") if score else None,
                hrv_rmssd_milli=score.get(
                    "hrv_rmssd_milli") if score else None,
                spo2_percentage=score.get(
                    "spo2_percentage") if score else None,
                skin_temp_celsius=score.get(
                    "skin_temp_celsius") if score else None,
                created_at=recovery_data.get("created_at"),
                updated_at=recovery_data.get("updated_at"),
            )
            session.add(recovery)
            synced_count += 1

        session.commit()

        print(
            f"✓ Synced {synced_count} recovery records (skipped {skipped_count} existing)")

        # Update sync status
        _update_sync_status(session, user.id, "recoveries", synced_count)


def sync_workouts(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync all workout data."""
    print("\n" + "=" * 60)
    print("SYNCING WORKOUT DATA")
    print("=" * 60)

    print("Fetching all workouts...")
    workouts = client.get_workouts()

    with db.get_session() as session:
        synced_count = 0
        skipped_count = 0

        for workout_data in workouts:
            # Check if already exists
            existing = session.query(Workout).filter_by(
                whoop_workout_id=workout_data["id"]
            ).first()

            if existing:
                skipped_count += 1
                continue

            # Extract score data if available
            score = workout_data.get("score") if has_score_data(
                workout_data) else None
            zone_duration = score.get("zone_duration") if score else None

            workout = Workout(
                whoop_workout_id=workout_data["id"],
                user_id=user.id,
                start_time=workout_data["start"],
                end_time=workout_data["end"],
                timezone_offset=workout_data.get("timezone_offset"),
                sport_name=workout_data.get("sport_name"),
                sport_id=workout_data.get("sport_id"),
                score_state=workout_data.get("score_state"),
                # Performance metrics
                strain=score.get("strain") if score else None,
                average_heart_rate=score.get(
                    "average_heart_rate") if score else None,
                max_heart_rate=score.get("max_heart_rate") if score else None,
                kilojoule=score.get("kilojoule") if score else None,
                percent_recorded=score.get(
                    "percent_recorded") if score else None,
                distance_meter=score.get("distance_meter") if score else None,
                altitude_gain_meter=score.get(
                    "altitude_gain_meter") if score else None,
                altitude_change_meter=score.get(
                    "altitude_change_meter") if score else None,
                # Zone durations
                zone_zero_milli=zone_duration.get(
                    "zone_zero_milli") if zone_duration else None,
                zone_one_milli=zone_duration.get(
                    "zone_one_milli") if zone_duration else None,
                zone_two_milli=zone_duration.get(
                    "zone_two_milli") if zone_duration else None,
                zone_three_milli=zone_duration.get(
                    "zone_three_milli") if zone_duration else None,
                zone_four_milli=zone_duration.get(
                    "zone_four_milli") if zone_duration else None,
                zone_five_milli=zone_duration.get(
                    "zone_five_milli") if zone_duration else None,
                created_at=workout_data.get("created_at"),
                updated_at=workout_data.get("updated_at"),
            )
            session.add(workout)
            synced_count += 1

        session.commit()

        print(
            f"✓ Synced {synced_count} workouts (skipped {skipped_count} existing)")

        # Update sync status
        _update_sync_status(session, user.id, "workouts", synced_count)


def _update_sync_status(session, user_id: int, endpoint: str, records_synced: int):
    """Update sync status for an endpoint."""
    sync_status = session.query(SyncStatus).filter_by(
        user_id=user_id,
        endpoint=endpoint
    ).first()

    now = datetime.now(timezone.utc).isoformat()

    if sync_status:
        sync_status.last_sync_time = now
        sync_status.status = "success"
        sync_status.records_synced = records_synced
        sync_status.updated_at = now
    else:
        sync_status = SyncStatus(
            user_id=user_id,
            endpoint=endpoint,
            last_sync_time=now,
            status="success",
            records_synced=records_synced,
        )
        session.add(sync_status)

    session.commit()


def main():
    """Main entry point for initial sync."""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 12 + "WHOOP DATA INITIAL SYNC" + " " * 23 + "║")
    print("╚" + "═" * 58 + "╝")
    print()

    # Ask user about export preferences
    print("\nWhere would you like to save your Whoop data?")
    print("1. Database only (SQLite) - Recommended for ongoing syncs")
    print("2. Database + CSV export (separate files)")
    print("3. Database + JSON export")
    print("4. Database + Excel/XLSX export (single file, multiple sheets)")
    print("5. Database + All formats (CSV, JSON, and Excel)")
    print()

    while True:
        choice = input("Enter your choice (1-5): ").strip()
        if choice in ['1', '2', '3', '4', '5']:
            break
        print("Invalid choice. Please enter 1, 2, 3, 4, or 5.")

    export_csv = choice in ['2', '5']
    export_json = choice in ['3', '5']
    export_xlsx = choice in ['4', '5']

    try:
        # Step 1: Initialize database first
        print("\n" + "=" * 60)
        print("INITIALIZING DATABASE")
        print("=" * 60)
        db = DatabaseManager()
        db.create_all_tables()
        print("✓ Database initialized")

        # Step 2: Try to load existing authentication or authenticate
        print("\n" + "=" * 60)
        print("AUTHENTICATION")
        print("=" * 60)

        auth = load_existing_auth(db)
        if not auth:
            print("\nNo existing authentication found. Starting OAuth flow...")
            auth = authenticate()
        else:
            print("\nUsing existing authentication from database.")

        # Step 3: Initialize API client
        client = WhoopClient(auth=auth)

        # Step 4: Sync user profile
        user = sync_user_profile(client, db)

        # Step 5: Sync all data
        sync_cycles(client, db, user)
        sync_sleeps(client, db, user)
        sync_recoveries(client, db, user)
        sync_workouts(client, db, user)

        # Step 6: Export data if requested
        if export_csv or export_json or export_xlsx:
            print("\n" + "=" * 60)
            print("EXPORTING DATA")
            print("=" * 60)

            from utils.export import DataExporter
            exporter = DataExporter(db)

            if export_csv:
                print("\nExporting to CSV...")
                csv_files = exporter.export_all_csv(user_id=user.id)
                print("✓ CSV files created:")
                for name, path in csv_files.items():
                    print(f"  - {name}: {path}")

            if export_json:
                print("\nExporting to JSON...")
                json_files = exporter.export_all_json(user_id=user.id)
                print("✓ JSON files created:")
                for name, path in json_files.items():
                    print(f"  - {name}: {path}")

            if export_xlsx:
                print("\nExporting to Excel (XLSX)...")
                xlsx_file = exporter.export_all_xlsx(user_id=user.id)
                print(f"✓ Excel file created: {xlsx_file}")
                print("  Contains sheets: Cycles, Sleep, Recovery, Workouts")

        # Done!
        print("\n" + "=" * 60)
        print("SYNC COMPLETE!")
        print("=" * 60)
        print("\nAll historical data has been successfully synced to the database.")
        print(f"Database: {db.database_url}")

        if export_csv or export_json or export_xlsx:
            print(f"Exports saved to: exports/")

        print("\nYou can now:")
        print("  - Run weekly_sync.py for incremental updates")
        if not (export_csv or export_json or export_xlsx):
            print("  - Use export scripts to export your data")
        print("  - Analyze your data directly from the database")

    except KeyboardInterrupt:
        print("\n\nSync cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ Error during sync: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
