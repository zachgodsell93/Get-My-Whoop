#!/usr/bin/env python3
"""
Weekly sync script for Whoop data.
Fetches only new data since the last sync.

Usage:
    python scripts/weekly_sync.py

For automated runs, add to crontab:
    0 0 * * 0 cd /path/to/Get-My-Whoop && python scripts/weekly_sync.py
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from whoop import WhoopAuth, WhoopClient
from config import DatabaseManager
from models.schema import User, Cycle, Sleep, Recovery, Workout, SyncStatus
from models.validators import has_score_data


def load_user_from_db(db: DatabaseManager) -> Optional[User]:
    """Load the first user from the database."""
    with db.get_session() as session:
        user = session.query(User).first()
        if user:
            session.expunge(user)  # Detach from session
        return user


def restore_auth(user: User) -> WhoopAuth:
    """Restore authentication from stored tokens."""
    auth = WhoopAuth()

    # Load tokens from user record
    auth.set_tokens(
        access_token=user.access_token,
        refresh_token=user.refresh_token,
        expires_at=datetime.fromisoformat(user.token_expires_at) if user.token_expires_at else None,
    )

    # Ensure token is valid (will refresh if needed)
    auth.ensure_valid_token()

    return auth


def get_last_sync_date(db: DatabaseManager, user_id: int, endpoint: str) -> Optional[str]:
    """Get the last sync date for an endpoint."""
    with db.get_session() as session:
        sync_status = session.query(SyncStatus).filter_by(
            user_id=user_id,
            endpoint=endpoint
        ).first()

        if sync_status and sync_status.last_sync_time:
            # Go back 1 day from last sync to ensure we don't miss anything
            last_sync = datetime.fromisoformat(sync_status.last_sync_time)
            start_date = last_sync - timedelta(days=1)
            return start_date.isoformat()

        # If no previous sync, go back 7 days
        return (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()


def update_sync_status(db: DatabaseManager, user_id: int, endpoint: str, records_synced: int, error: Optional[str] = None):
    """Update sync status for an endpoint."""
    with db.get_session() as session:
        sync_status = session.query(SyncStatus).filter_by(
            user_id=user_id,
            endpoint=endpoint
        ).first()

        now = datetime.now(timezone.utc).isoformat()

        if sync_status:
            sync_status.last_sync_time = now
            sync_status.status = "error" if error else "success"
            sync_status.records_synced = records_synced
            sync_status.error_message = error
            sync_status.updated_at = now
        else:
            sync_status = SyncStatus(
                user_id=user_id,
                endpoint=endpoint,
                last_sync_time=now,
                status="error" if error else "success",
                records_synced=records_synced,
                error_message=error,
            )
            session.add(sync_status)

        session.commit()


def sync_cycles(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync new cycle data."""
    print("\nSyncing cycles...")

    start_date = get_last_sync_date(db, user.id, "cycles")
    cycles = client.get_cycles(start_date=start_date)

    with db.get_session() as session:
        synced_count = 0

        for cycle_data in cycles:
            # Upsert: update if exists, insert if new
            existing = session.query(Cycle).filter_by(
                whoop_cycle_id=cycle_data["id"]
            ).first()

            score = cycle_data.get("score") if has_score_data(cycle_data) else None

            if existing:
                # Update existing
                existing.end_time = cycle_data.get("end")
                existing.score_state = cycle_data.get("score_state")
                existing.strain = score.get("strain") if score else None
                existing.kilojoule = score.get("kilojoule") if score else None
                existing.average_heart_rate = score.get("average_heart_rate") if score else None
                existing.max_heart_rate = score.get("max_heart_rate") if score else None
                existing.updated_at = cycle_data.get("updated_at")
                existing.synced_at = datetime.now(timezone.utc).isoformat()
            else:
                # Insert new
                cycle = Cycle(
                    whoop_cycle_id=cycle_data["id"],
                    user_id=user.id,
                    start_time=cycle_data["start"],
                    end_time=cycle_data.get("end"),
                    timezone_offset=cycle_data.get("timezone_offset"),
                    score_state=cycle_data.get("score_state"),
                    strain=score.get("strain") if score else None,
                    kilojoule=score.get("kilojoule") if score else None,
                    average_heart_rate=score.get("average_heart_rate") if score else None,
                    max_heart_rate=score.get("max_heart_rate") if score else None,
                    created_at=cycle_data.get("created_at"),
                    updated_at=cycle_data.get("updated_at"),
                )
                session.add(cycle)

            synced_count += 1

        session.commit()
        print(f"  ✓ Synced {synced_count} cycles")
        update_sync_status(db, user.id, "cycles", synced_count)


def sync_sleeps(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync new sleep data."""
    print("\nSyncing sleep sessions...")

    start_date = get_last_sync_date(db, user.id, "sleeps")
    sleeps = client.get_sleeps(start_date=start_date)

    with db.get_session() as session:
        synced_count = 0

        for sleep_data in sleeps:
            existing = session.query(Sleep).filter_by(
                whoop_sleep_id=sleep_data["id"]
            ).first()

            score = sleep_data.get("score") if has_score_data(sleep_data) else None
            stage_summary = score.get("stage_summary") if score else None
            sleep_needed = score.get("sleep_needed") if score else None

            if existing:
                # Update existing
                existing.score_state = sleep_data.get("score_state")
                existing.total_in_bed_milli = stage_summary.get("total_in_bed_time_milli") if stage_summary else None
                existing.total_awake_milli = stage_summary.get("total_awake_time_milli") if stage_summary else None
                existing.total_no_data_milli = stage_summary.get("total_no_data_time_milli") if stage_summary else None
                existing.total_light_sleep_milli = stage_summary.get("total_light_sleep_time_milli") if stage_summary else None
                existing.total_slow_wave_sleep_milli = stage_summary.get("total_slow_wave_sleep_time_milli") if stage_summary else None
                existing.total_rem_sleep_milli = stage_summary.get("total_rem_sleep_time_milli") if stage_summary else None
                existing.sleep_cycle_count = stage_summary.get("sleep_cycle_count") if stage_summary else None
                existing.disturbance_count = stage_summary.get("disturbance_count") if stage_summary else None
                existing.baseline_need_milli = sleep_needed.get("baseline_milli") if sleep_needed else None
                existing.need_from_sleep_debt_milli = sleep_needed.get("need_from_sleep_debt_milli") if sleep_needed else None
                existing.need_from_strain_milli = sleep_needed.get("need_from_recent_strain_milli") if sleep_needed else None
                existing.need_from_nap_milli = sleep_needed.get("need_from_recent_nap_milli") if sleep_needed else None
                existing.respiratory_rate = score.get("respiratory_rate") if score else None
                existing.sleep_performance_pct = score.get("sleep_performance_percentage") if score else None
                existing.sleep_consistency_pct = score.get("sleep_consistency_percentage") if score else None
                existing.sleep_efficiency_pct = score.get("sleep_efficiency_percentage") if score else None
                existing.updated_at = sleep_data.get("updated_at")
                existing.synced_at = datetime.now(timezone.utc).isoformat()
            else:
                # Insert new
                sleep = Sleep(
                    whoop_sleep_id=sleep_data["id"],
                    whoop_cycle_id=sleep_data.get("cycle_id"),
                    user_id=user.id,
                    start_time=sleep_data["start"],
                    end_time=sleep_data["end"],
                    timezone_offset=sleep_data.get("timezone_offset"),
                    is_nap=sleep_data.get("nap", False),
                    score_state=sleep_data.get("score_state"),
                    total_in_bed_milli=stage_summary.get("total_in_bed_time_milli") if stage_summary else None,
                    total_awake_milli=stage_summary.get("total_awake_time_milli") if stage_summary else None,
                    total_no_data_milli=stage_summary.get("total_no_data_time_milli") if stage_summary else None,
                    total_light_sleep_milli=stage_summary.get("total_light_sleep_time_milli") if stage_summary else None,
                    total_slow_wave_sleep_milli=stage_summary.get("total_slow_wave_sleep_time_milli") if stage_summary else None,
                    total_rem_sleep_milli=stage_summary.get("total_rem_sleep_time_milli") if stage_summary else None,
                    sleep_cycle_count=stage_summary.get("sleep_cycle_count") if stage_summary else None,
                    disturbance_count=stage_summary.get("disturbance_count") if stage_summary else None,
                    baseline_need_milli=sleep_needed.get("baseline_milli") if sleep_needed else None,
                    need_from_sleep_debt_milli=sleep_needed.get("need_from_sleep_debt_milli") if sleep_needed else None,
                    need_from_strain_milli=sleep_needed.get("need_from_recent_strain_milli") if sleep_needed else None,
                    need_from_nap_milli=sleep_needed.get("need_from_recent_nap_milli") if sleep_needed else None,
                    respiratory_rate=score.get("respiratory_rate") if score else None,
                    sleep_performance_pct=score.get("sleep_performance_percentage") if score else None,
                    sleep_consistency_pct=score.get("sleep_consistency_percentage") if score else None,
                    sleep_efficiency_pct=score.get("sleep_efficiency_percentage") if score else None,
                    created_at=sleep_data.get("created_at"),
                    updated_at=sleep_data.get("updated_at"),
                )
                session.add(sleep)

            synced_count += 1

        session.commit()
        print(f"  ✓ Synced {synced_count} sleep sessions")
        update_sync_status(db, user.id, "sleeps", synced_count)


def sync_recoveries(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync new recovery data."""
    print("\nSyncing recovery data...")

    start_date = get_last_sync_date(db, user.id, "recoveries")
    recoveries = client.get_recoveries(start_date=start_date)

    with db.get_session() as session:
        synced_count = 0

        for recovery_data in recoveries:
            existing = session.query(Recovery).filter_by(
                whoop_cycle_id=recovery_data["cycle_id"]
            ).first()

            score = recovery_data.get("score") if has_score_data(recovery_data) else None

            if existing:
                # Update existing
                existing.score_state = recovery_data.get("score_state")
                existing.user_calibrating = score.get("user_calibrating") if score else None
                existing.recovery_score = score.get("recovery_score") if score else None
                existing.resting_heart_rate = score.get("resting_heart_rate") if score else None
                existing.hrv_rmssd_milli = score.get("hrv_rmssd_milli") if score else None
                existing.spo2_percentage = score.get("spo2_percentage") if score else None
                existing.skin_temp_celsius = score.get("skin_temp_celsius") if score else None
                existing.updated_at = recovery_data.get("updated_at")
                existing.synced_at = datetime.now(timezone.utc).isoformat()
            else:
                # Insert new
                recovery = Recovery(
                    whoop_cycle_id=recovery_data["cycle_id"],
                    whoop_sleep_id=recovery_data.get("sleep_id"),
                    user_id=user.id,
                    score_state=recovery_data.get("score_state"),
                    user_calibrating=score.get("user_calibrating") if score else None,
                    recovery_score=score.get("recovery_score") if score else None,
                    resting_heart_rate=score.get("resting_heart_rate") if score else None,
                    hrv_rmssd_milli=score.get("hrv_rmssd_milli") if score else None,
                    spo2_percentage=score.get("spo2_percentage") if score else None,
                    skin_temp_celsius=score.get("skin_temp_celsius") if score else None,
                    created_at=recovery_data.get("created_at"),
                    updated_at=recovery_data.get("updated_at"),
                )
                session.add(recovery)

            synced_count += 1

        session.commit()
        print(f"  ✓ Synced {synced_count} recovery records")
        update_sync_status(db, user.id, "recoveries", synced_count)


def sync_workouts(client: WhoopClient, db: DatabaseManager, user: User):
    """Sync new workout data."""
    print("\nSyncing workouts...")

    start_date = get_last_sync_date(db, user.id, "workouts")
    workouts = client.get_workouts(start_date=start_date)

    with db.get_session() as session:
        synced_count = 0

        for workout_data in workouts:
            existing = session.query(Workout).filter_by(
                whoop_workout_id=workout_data["id"]
            ).first()

            score = workout_data.get("score") if has_score_data(workout_data) else None
            zone_duration = score.get("zone_duration") if score else None

            if existing:
                # Update existing
                existing.score_state = workout_data.get("score_state")
                existing.strain = score.get("strain") if score else None
                existing.average_heart_rate = score.get("average_heart_rate") if score else None
                existing.max_heart_rate = score.get("max_heart_rate") if score else None
                existing.kilojoule = score.get("kilojoule") if score else None
                existing.percent_recorded = score.get("percent_recorded") if score else None
                existing.distance_meter = score.get("distance_meter") if score else None
                existing.altitude_gain_meter = score.get("altitude_gain_meter") if score else None
                existing.altitude_change_meter = score.get("altitude_change_meter") if score else None
                existing.zone_zero_milli = zone_duration.get("zone_zero_milli") if zone_duration else None
                existing.zone_one_milli = zone_duration.get("zone_one_milli") if zone_duration else None
                existing.zone_two_milli = zone_duration.get("zone_two_milli") if zone_duration else None
                existing.zone_three_milli = zone_duration.get("zone_three_milli") if zone_duration else None
                existing.zone_four_milli = zone_duration.get("zone_four_milli") if zone_duration else None
                existing.zone_five_milli = zone_duration.get("zone_five_milli") if zone_duration else None
                existing.updated_at = workout_data.get("updated_at")
                existing.synced_at = datetime.now(timezone.utc).isoformat()
            else:
                # Insert new
                workout = Workout(
                    whoop_workout_id=workout_data["id"],
                    user_id=user.id,
                    start_time=workout_data["start"],
                    end_time=workout_data["end"],
                    timezone_offset=workout_data.get("timezone_offset"),
                    sport_name=workout_data.get("sport_name"),
                    sport_id=workout_data.get("sport_id"),
                    score_state=workout_data.get("score_state"),
                    strain=score.get("strain") if score else None,
                    average_heart_rate=score.get("average_heart_rate") if score else None,
                    max_heart_rate=score.get("max_heart_rate") if score else None,
                    kilojoule=score.get("kilojoule") if score else None,
                    percent_recorded=score.get("percent_recorded") if score else None,
                    distance_meter=score.get("distance_meter") if score else None,
                    altitude_gain_meter=score.get("altitude_gain_meter") if score else None,
                    altitude_change_meter=score.get("altitude_change_meter") if score else None,
                    zone_zero_milli=zone_duration.get("zone_zero_milli") if zone_duration else None,
                    zone_one_milli=zone_duration.get("zone_one_milli") if zone_duration else None,
                    zone_two_milli=zone_duration.get("zone_two_milli") if zone_duration else None,
                    zone_three_milli=zone_duration.get("zone_three_milli") if zone_duration else None,
                    zone_four_milli=zone_duration.get("zone_four_milli") if zone_duration else None,
                    zone_five_milli=zone_duration.get("zone_five_milli") if zone_duration else None,
                    created_at=workout_data.get("created_at"),
                    updated_at=workout_data.get("updated_at"),
                )
                session.add(workout)

            synced_count += 1

        session.commit()
        print(f"  ✓ Synced {synced_count} workouts")
        update_sync_status(db, user.id, "workouts", synced_count)


def main():
    """Main entry point for weekly sync."""
    print("\n" + "=" * 60)
    print("WHOOP WEEKLY SYNC")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    try:
        # Initialize database
        db = DatabaseManager()

        # Load user
        user = load_user_from_db(db)
        if not user:
            print("\n✗ No user found in database. Please run initial_sync.py first.")
            sys.exit(1)

        print(f"\nUser: {user.email}")

        # Restore authentication
        auth = restore_auth(user)
        print("✓ Authentication restored")

        # Initialize API client
        client = WhoopClient(auth=auth)

        # Sync all endpoints
        sync_cycles(client, db, user)
        sync_sleeps(client, db, user)
        sync_recoveries(client, db, user)
        sync_workouts(client, db, user)

        print("\n" + "=" * 60)
        print("SYNC COMPLETE!")
        print("=" * 60)
        print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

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
