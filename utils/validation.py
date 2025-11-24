"""
Data validation and quality check utilities.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
from collections import defaultdict

from config.database import DatabaseManager
from models.schema import User, Cycle, Sleep, Recovery, Workout


class DataValidator:
    """Validate and check data quality."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize data validator.

        Args:
            db_manager: Database manager instance
        """
        self.db = db_manager or DatabaseManager()

    def check_data_gaps(self, user_id: Optional[int] = None, days: int = 30) -> Dict[str, List[str]]:
        """
        Check for gaps in sleep and recovery data.

        Args:
            user_id: User ID to check (checks first user if None)
            days: Number of days to check back

        Returns:
            Dictionary with gaps found
        """
        gaps = {
            "missing_sleep_dates": [],
            "missing_recovery_dates": [],
        }

        with self.db.get_session() as session:
            # Get user
            if not user_id:
                user = session.query(User).first()
                if not user:
                    return gaps
                user_id = user.id

            # Get date range
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=days)

            # Check sleep data
            sleeps = session.query(Sleep).filter(
                Sleep.user_id == user_id,
                Sleep.is_nap == False  # Only main sleep sessions
            ).all()

            sleep_dates = set()
            for sleep in sleeps:
                try:
                    sleep_date = datetime.fromisoformat(sleep.start_time.replace("Z", "+00:00"))
                    if start_date <= sleep_date <= end_date:
                        sleep_dates.add(sleep_date.date())
                except:
                    pass

            # Find missing dates
            current_date = start_date.date()
            while current_date <= end_date.date():
                if current_date not in sleep_dates:
                    gaps["missing_sleep_dates"].append(current_date.isoformat())
                current_date += timedelta(days=1)

            # Check recovery data
            recoveries = session.query(Recovery).filter(
                Recovery.user_id == user_id
            ).all()

            recovery_dates = set()
            for recovery in recoveries:
                try:
                    if recovery.created_at:
                        recovery_date = datetime.fromisoformat(recovery.created_at.replace("Z", "+00:00"))
                        if start_date <= recovery_date <= end_date:
                            recovery_dates.add(recovery_date.date())
                except:
                    pass

            # Find missing dates
            current_date = start_date.date()
            while current_date <= end_date.date():
                if current_date not in recovery_dates:
                    gaps["missing_recovery_dates"].append(current_date.isoformat())
                current_date += timedelta(days=1)

        return gaps

    def check_anomalies(self, user_id: Optional[int] = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        Check for anomalous data values.

        Args:
            user_id: User ID to check (checks first user if None)

        Returns:
            Dictionary with anomalies found
        """
        anomalies = {
            "high_strain": [],
            "low_recovery": [],
            "low_hrv": [],
            "high_resting_hr": [],
            "poor_sleep_efficiency": [],
        }

        with self.db.get_session() as session:
            # Get user
            if not user_id:
                user = session.query(User).first()
                if not user:
                    return anomalies
                user_id = user.id

            # Check cycles for high strain (>18 is very high)
            cycles = session.query(Cycle).filter(
                Cycle.user_id == user_id,
                Cycle.strain != None,
                Cycle.strain > 18
            ).all()

            for cycle in cycles:
                anomalies["high_strain"].append({
                    "cycle_id": cycle.whoop_cycle_id,
                    "start_time": cycle.start_time,
                    "strain": cycle.strain,
                })

            # Check recoveries for low scores (<30 is red/poor)
            recoveries = session.query(Recovery).filter(
                Recovery.user_id == user_id,
                Recovery.recovery_score != None,
                Recovery.recovery_score < 30
            ).all()

            for recovery in recoveries:
                anomalies["low_recovery"].append({
                    "cycle_id": recovery.whoop_cycle_id,
                    "created_at": recovery.created_at,
                    "recovery_score": recovery.recovery_score,
                })

            # Check for low HRV (calculate user's average first)
            all_recoveries = session.query(Recovery).filter(
                Recovery.user_id == user_id,
                Recovery.hrv_rmssd_milli != None
            ).all()

            if all_recoveries:
                avg_hrv = sum(r.hrv_rmssd_milli for r in all_recoveries) / len(all_recoveries)
                threshold = avg_hrv * 0.7  # 30% below average

                for recovery in all_recoveries:
                    if recovery.hrv_rmssd_milli < threshold:
                        anomalies["low_hrv"].append({
                            "cycle_id": recovery.whoop_cycle_id,
                            "created_at": recovery.created_at,
                            "hrv": recovery.hrv_rmssd_milli,
                            "avg_hrv": avg_hrv,
                        })

            # Check for high resting HR (calculate user's average first)
            if all_recoveries:
                valid_hr = [r.resting_heart_rate for r in all_recoveries if r.resting_heart_rate]
                if valid_hr:
                    avg_rhr = sum(valid_hr) / len(valid_hr)
                    threshold = avg_rhr * 1.15  # 15% above average

                    for recovery in all_recoveries:
                        if recovery.resting_heart_rate and recovery.resting_heart_rate > threshold:
                            anomalies["high_resting_hr"].append({
                                "cycle_id": recovery.whoop_cycle_id,
                                "created_at": recovery.created_at,
                                "resting_hr": recovery.resting_heart_rate,
                                "avg_rhr": avg_rhr,
                            })

            # Check sleep for poor efficiency (<75%)
            sleeps = session.query(Sleep).filter(
                Sleep.user_id == user_id,
                Sleep.sleep_efficiency_pct != None,
                Sleep.sleep_efficiency_pct < 75
            ).all()

            for sleep in sleeps:
                anomalies["poor_sleep_efficiency"].append({
                    "sleep_id": sleep.whoop_sleep_id,
                    "start_time": sleep.start_time,
                    "efficiency": sleep.sleep_efficiency_pct,
                })

        return anomalies

    def get_score_state_summary(self, user_id: Optional[int] = None) -> Dict[str, Dict[str, int]]:
        """
        Get summary of score states across all data types.

        Args:
            user_id: User ID to check (checks first user if None)

        Returns:
            Dictionary with score state counts for each data type
        """
        summary = {
            "cycles": defaultdict(int),
            "sleeps": defaultdict(int),
            "recoveries": defaultdict(int),
            "workouts": defaultdict(int),
        }

        with self.db.get_session() as session:
            # Get user
            if not user_id:
                user = session.query(User).first()
                if not user:
                    return summary
                user_id = user.id

            # Count cycles by score state
            cycles = session.query(Cycle).filter_by(user_id=user_id).all()
            for cycle in cycles:
                summary["cycles"][cycle.score_state or "UNKNOWN"] += 1

            # Count sleeps by score state
            sleeps = session.query(Sleep).filter_by(user_id=user_id).all()
            for sleep in sleeps:
                summary["sleeps"][sleep.score_state or "UNKNOWN"] += 1

            # Count recoveries by score state
            recoveries = session.query(Recovery).filter_by(user_id=user_id).all()
            for recovery in recoveries:
                summary["recoveries"][recovery.score_state or "UNKNOWN"] += 1

            # Count workouts by score state
            workouts = session.query(Workout).filter_by(user_id=user_id).all()
            for workout in workouts:
                summary["workouts"][workout.score_state or "UNKNOWN"] += 1

        # Convert defaultdict to regular dict
        return {
            "cycles": dict(summary["cycles"]),
            "sleeps": dict(summary["sleeps"]),
            "recoveries": dict(summary["recoveries"]),
            "workouts": dict(summary["workouts"]),
        }

    def get_data_summary(self, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Get overall data summary statistics.

        Args:
            user_id: User ID to check (checks first user if None)

        Returns:
            Dictionary with summary statistics
        """
        summary = {
            "total_cycles": 0,
            "total_sleeps": 0,
            "total_naps": 0,
            "total_recoveries": 0,
            "total_workouts": 0,
            "date_range": {
                "earliest": None,
                "latest": None,
            },
            "averages": {},
        }

        with self.db.get_session() as session:
            # Get user
            if not user_id:
                user = session.query(User).first()
                if not user:
                    return summary
                user_id = user.id

            # Count totals
            summary["total_cycles"] = session.query(Cycle).filter_by(user_id=user_id).count()
            summary["total_sleeps"] = session.query(Sleep).filter_by(user_id=user_id, is_nap=False).count()
            summary["total_naps"] = session.query(Sleep).filter_by(user_id=user_id, is_nap=True).count()
            summary["total_recoveries"] = session.query(Recovery).filter_by(user_id=user_id).count()
            summary["total_workouts"] = session.query(Workout).filter_by(user_id=user_id).count()

            # Get date range from sleeps
            sleeps = session.query(Sleep).filter_by(user_id=user_id).order_by(Sleep.start_time).all()
            if sleeps:
                summary["date_range"]["earliest"] = sleeps[0].start_time
                summary["date_range"]["latest"] = sleeps[-1].start_time

            # Calculate averages
            recoveries = session.query(Recovery).filter(
                Recovery.user_id == user_id,
                Recovery.recovery_score != None
            ).all()

            if recoveries:
                summary["averages"]["recovery_score"] = sum(r.recovery_score for r in recoveries) / len(recoveries)
                valid_hrv = [r.hrv_rmssd_milli for r in recoveries if r.hrv_rmssd_milli]
                if valid_hrv:
                    summary["averages"]["hrv"] = sum(valid_hrv) / len(valid_hrv)
                valid_rhr = [r.resting_heart_rate for r in recoveries if r.resting_heart_rate]
                if valid_rhr:
                    summary["averages"]["resting_hr"] = sum(valid_rhr) / len(valid_rhr)

            # Sleep averages
            sleeps = session.query(Sleep).filter(
                Sleep.user_id == user_id,
                Sleep.is_nap == False,
                Sleep.sleep_efficiency_pct != None
            ).all()

            if sleeps:
                summary["averages"]["sleep_efficiency"] = sum(s.sleep_efficiency_pct for s in sleeps) / len(sleeps)
                valid_performance = [s.sleep_performance_pct for s in sleeps if s.sleep_performance_pct]
                if valid_performance:
                    summary["averages"]["sleep_performance"] = sum(valid_performance) / len(valid_performance)

            # Strain averages
            cycles = session.query(Cycle).filter(
                Cycle.user_id == user_id,
                Cycle.strain != None
            ).all()

            if cycles:
                summary["averages"]["strain"] = sum(c.strain for c in cycles) / len(cycles)

        return summary

    def print_validation_report(self, user_id: Optional[int] = None, days: int = 30):
        """
        Print a comprehensive validation report.

        Args:
            user_id: User ID to check
            days: Number of days to check for gaps
        """
        print("=" * 60)
        print("WHOOP DATA VALIDATION REPORT")
        print("=" * 60)

        # Data summary
        print("\n--- DATA SUMMARY ---")
        summary = self.get_data_summary(user_id)
        print(f"Total Cycles: {summary['total_cycles']}")
        print(f"Total Sleeps: {summary['total_sleeps']}")
        print(f"Total Naps: {summary['total_naps']}")
        print(f"Total Recoveries: {summary['total_recoveries']}")
        print(f"Total Workouts: {summary['total_workouts']}")

        if summary["date_range"]["earliest"]:
            print(f"\nDate Range:")
            print(f"  Earliest: {summary['date_range']['earliest']}")
            print(f"  Latest: {summary['date_range']['latest']}")

        if summary["averages"]:
            print(f"\nAverages:")
            for key, value in summary["averages"].items():
                print(f"  {key}: {value:.2f}")

        # Score state summary
        print("\n--- SCORE STATE SUMMARY ---")
        score_states = self.get_score_state_summary(user_id)
        for data_type, states in score_states.items():
            print(f"\n{data_type.capitalize()}:")
            for state, count in states.items():
                print(f"  {state}: {count}")

        # Data gaps
        print(f"\n--- DATA GAPS (Last {days} days) ---")
        gaps = self.check_data_gaps(user_id, days)

        print(f"\nMissing Sleep Dates: {len(gaps['missing_sleep_dates'])}")
        if gaps['missing_sleep_dates'][:5]:  # Show first 5
            print("  Examples:", ", ".join(gaps['missing_sleep_dates'][:5]))

        print(f"\nMissing Recovery Dates: {len(gaps['missing_recovery_dates'])}")
        if gaps['missing_recovery_dates'][:5]:  # Show first 5
            print("  Examples:", ", ".join(gaps['missing_recovery_dates'][:5]))

        # Anomalies
        print("\n--- ANOMALIES ---")
        anomalies = self.check_anomalies(user_id)

        print(f"\nHigh Strain Days (>18): {len(anomalies['high_strain'])}")
        if anomalies['high_strain'][:3]:  # Show first 3
            for a in anomalies['high_strain'][:3]:
                print(f"  {a['start_time']}: Strain {a['strain']:.1f}")

        print(f"\nLow Recovery Days (<30): {len(anomalies['low_recovery'])}")
        if anomalies['low_recovery'][:3]:
            for a in anomalies['low_recovery'][:3]:
                print(f"  {a['created_at']}: Recovery {a['recovery_score']}")

        print(f"\nLow HRV Days: {len(anomalies['low_hrv'])}")
        if anomalies['low_hrv'][:3]:
            for a in anomalies['low_hrv'][:3]:
                print(f"  {a['created_at']}: HRV {a['hrv']:.1f} (avg: {a['avg_hrv']:.1f})")

        print(f"\nHigh Resting HR Days: {len(anomalies['high_resting_hr'])}")
        if anomalies['high_resting_hr'][:3]:
            for a in anomalies['high_resting_hr'][:3]:
                print(f"  {a['created_at']}: RHR {a['resting_hr']} (avg: {a['avg_rhr']:.1f})")

        print(f"\nPoor Sleep Efficiency (<75%): {len(anomalies['poor_sleep_efficiency'])}")
        if anomalies['poor_sleep_efficiency'][:3]:
            for a in anomalies['poor_sleep_efficiency'][:3]:
                print(f"  {a['start_time']}: Efficiency {a['efficiency']:.1f}%")

        print("\n" + "=" * 60)


# Simple CLI for validation
if __name__ == "__main__":
    import sys

    validator = DataValidator()

    days = 30
    if len(sys.argv) > 1:
        try:
            days = int(sys.argv[1])
        except:
            print("Usage: python -m utils.validation [days]")
            print("  days: Number of days to check for gaps (default: 30)")
            sys.exit(1)

    validator.print_validation_report(days=days)
