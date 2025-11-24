"""
Data export utilities for exporting Whoop data to various formats.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import pandas as pd

from config.database import DatabaseManager
from models.schema import User, Cycle, Sleep, Recovery, Workout


class DataExporter:
    """Export Whoop data to various formats."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        """
        Initialize data exporter.

        Args:
            db_manager: Database manager instance
        """
        self.db = db_manager or DatabaseManager()
        self.export_dir = Path("exports")
        self.export_dir.mkdir(exist_ok=True)

    def _generate_filename(self, base_name: str, format: str) -> Path:
        """Generate a timestamped filename."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{base_name}_{timestamp}.{format}"
        return self.export_dir / filename

    # CSV Export Methods

    def export_cycles_csv(self, user_id: Optional[int] = None) -> Path:
        """Export cycles data to CSV."""
        with self.db.get_session() as session:
            query = session.query(Cycle)
            if user_id:
                query = query.filter_by(user_id=user_id)

            cycles = query.all()

            # Convert to list of dicts
            data = []
            for cycle in cycles:
                data.append({
                    "cycle_id": cycle.whoop_cycle_id,
                    "start_time": cycle.start_time,
                    "end_time": cycle.end_time,
                    "timezone_offset": cycle.timezone_offset,
                    "score_state": cycle.score_state,
                    "strain": cycle.strain,
                    "kilojoule": cycle.kilojoule,
                    "average_heart_rate": cycle.average_heart_rate,
                    "max_heart_rate": cycle.max_heart_rate,
                    "created_at": cycle.created_at,
                    "updated_at": cycle.updated_at,
                })

            df = pd.DataFrame(data)
            output_path = self._generate_filename("cycles", "csv")
            df.to_csv(output_path, index=False)

            return output_path

    def export_sleeps_csv(self, user_id: Optional[int] = None) -> Path:
        """Export sleep data to CSV."""
        with self.db.get_session() as session:
            query = session.query(Sleep)
            if user_id:
                query = query.filter_by(user_id=user_id)

            sleeps = query.all()

            # Convert to list of dicts
            data = []
            for sleep in sleeps:
                data.append({
                    "sleep_id": sleep.whoop_sleep_id,
                    "cycle_id": sleep.whoop_cycle_id,
                    "start_time": sleep.start_time,
                    "end_time": sleep.end_time,
                    "timezone_offset": sleep.timezone_offset,
                    "is_nap": sleep.is_nap,
                    "score_state": sleep.score_state,
                    "total_in_bed_hours": sleep.total_in_bed_milli / (1000 * 60 * 60) if sleep.total_in_bed_milli else None,
                    "total_awake_hours": sleep.total_awake_milli / (1000 * 60 * 60) if sleep.total_awake_milli else None,
                    "total_light_sleep_hours": sleep.total_light_sleep_milli / (1000 * 60 * 60) if sleep.total_light_sleep_milli else None,
                    "total_slow_wave_sleep_hours": sleep.total_slow_wave_sleep_milli / (1000 * 60 * 60) if sleep.total_slow_wave_sleep_milli else None,
                    "total_rem_sleep_hours": sleep.total_rem_sleep_milli / (1000 * 60 * 60) if sleep.total_rem_sleep_milli else None,
                    "sleep_cycle_count": sleep.sleep_cycle_count,
                    "disturbance_count": sleep.disturbance_count,
                    "respiratory_rate": sleep.respiratory_rate,
                    "sleep_performance_pct": sleep.sleep_performance_pct,
                    "sleep_consistency_pct": sleep.sleep_consistency_pct,
                    "sleep_efficiency_pct": sleep.sleep_efficiency_pct,
                    "created_at": sleep.created_at,
                    "updated_at": sleep.updated_at,
                })

            df = pd.DataFrame(data)
            output_path = self._generate_filename("sleeps", "csv")
            df.to_csv(output_path, index=False)

            return output_path

    def export_recoveries_csv(self, user_id: Optional[int] = None) -> Path:
        """Export recovery data to CSV."""
        with self.db.get_session() as session:
            query = session.query(Recovery)
            if user_id:
                query = query.filter_by(user_id=user_id)

            recoveries = query.all()

            # Convert to list of dicts
            data = []
            for recovery in recoveries:
                data.append({
                    "cycle_id": recovery.whoop_cycle_id,
                    "sleep_id": recovery.whoop_sleep_id,
                    "score_state": recovery.score_state,
                    "user_calibrating": recovery.user_calibrating,
                    "recovery_score": recovery.recovery_score,
                    "resting_heart_rate": recovery.resting_heart_rate,
                    "hrv_rmssd_milli": recovery.hrv_rmssd_milli,
                    "spo2_percentage": recovery.spo2_percentage,
                    "skin_temp_celsius": recovery.skin_temp_celsius,
                    "created_at": recovery.created_at,
                    "updated_at": recovery.updated_at,
                })

            df = pd.DataFrame(data)
            output_path = self._generate_filename("recoveries", "csv")
            df.to_csv(output_path, index=False)

            return output_path

    def export_workouts_csv(self, user_id: Optional[int] = None) -> Path:
        """Export workout data to CSV."""
        with self.db.get_session() as session:
            query = session.query(Workout)
            if user_id:
                query = query.filter_by(user_id=user_id)

            workouts = query.all()

            # Convert to list of dicts
            data = []
            for workout in workouts:
                data.append({
                    "workout_id": workout.whoop_workout_id,
                    "start_time": workout.start_time,
                    "end_time": workout.end_time,
                    "timezone_offset": workout.timezone_offset,
                    "sport_name": workout.sport_name,
                    "score_state": workout.score_state,
                    "strain": workout.strain,
                    "average_heart_rate": workout.average_heart_rate,
                    "max_heart_rate": workout.max_heart_rate,
                    "kilojoule": workout.kilojoule,
                    "distance_meter": workout.distance_meter,
                    "altitude_gain_meter": workout.altitude_gain_meter,
                    "zone_0_minutes": workout.zone_zero_milli / (1000 * 60) if workout.zone_zero_milli else None,
                    "zone_1_minutes": workout.zone_one_milli / (1000 * 60) if workout.zone_one_milli else None,
                    "zone_2_minutes": workout.zone_two_milli / (1000 * 60) if workout.zone_two_milli else None,
                    "zone_3_minutes": workout.zone_three_milli / (1000 * 60) if workout.zone_three_milli else None,
                    "zone_4_minutes": workout.zone_four_milli / (1000 * 60) if workout.zone_four_milli else None,
                    "zone_5_minutes": workout.zone_five_milli / (1000 * 60) if workout.zone_five_milli else None,
                    "created_at": workout.created_at,
                    "updated_at": workout.updated_at,
                })

            df = pd.DataFrame(data)
            output_path = self._generate_filename("workouts", "csv")
            df.to_csv(output_path, index=False)

            return output_path

    def export_all_csv(self, user_id: Optional[int] = None) -> Dict[str, Path]:
        """Export all data to CSV files."""
        paths = {
            "cycles": self.export_cycles_csv(user_id),
            "sleeps": self.export_sleeps_csv(user_id),
            "recoveries": self.export_recoveries_csv(user_id),
            "workouts": self.export_workouts_csv(user_id),
        }
        return paths

    # Excel (XLSX) Export Methods

    def export_all_xlsx(self, user_id: Optional[int] = None) -> Path:
        """Export all data to a single Excel file with multiple sheets."""
        output_path = self._generate_filename("whoop_data", "xlsx")

        with self.db.get_session() as session:
            # Create Excel writer
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # Cycles sheet
                query = session.query(Cycle)
                if user_id:
                    query = query.filter_by(user_id=user_id)
                cycles = query.all()
                cycles_data = [{
                    "cycle_id": c.whoop_cycle_id,
                    "start_time": c.start_time,
                    "end_time": c.end_time,
                    "strain": c.strain,
                    "kilojoule": c.kilojoule,
                    "avg_hr": c.average_heart_rate,
                    "max_hr": c.max_heart_rate,
                } for c in cycles]
                pd.DataFrame(cycles_data).to_excel(writer, sheet_name='Cycles', index=False)

                # Sleep sheet
                query = session.query(Sleep)
                if user_id:
                    query = query.filter_by(user_id=user_id)
                sleeps = query.all()
                sleeps_data = [{
                    "sleep_id": s.whoop_sleep_id,
                    "start_time": s.start_time,
                    "end_time": s.end_time,
                    "is_nap": s.is_nap,
                    "total_sleep_hours": (
                        (s.total_light_sleep_milli or 0) +
                        (s.total_slow_wave_sleep_milli or 0) +
                        (s.total_rem_sleep_milli or 0)
                    ) / (1000 * 60 * 60) if s.total_light_sleep_milli else None,
                    "light_sleep_hours": s.total_light_sleep_milli / (1000 * 60 * 60) if s.total_light_sleep_milli else None,
                    "deep_sleep_hours": s.total_slow_wave_sleep_milli / (1000 * 60 * 60) if s.total_slow_wave_sleep_milli else None,
                    "rem_sleep_hours": s.total_rem_sleep_milli / (1000 * 60 * 60) if s.total_rem_sleep_milli else None,
                    "sleep_performance": s.sleep_performance_pct,
                    "sleep_efficiency": s.sleep_efficiency_pct,
                    "respiratory_rate": s.respiratory_rate,
                } for s in sleeps]
                pd.DataFrame(sleeps_data).to_excel(writer, sheet_name='Sleep', index=False)

                # Recovery sheet
                query = session.query(Recovery)
                if user_id:
                    query = query.filter_by(user_id=user_id)
                recoveries = query.all()
                recoveries_data = [{
                    "cycle_id": r.whoop_cycle_id,
                    "recovery_score": r.recovery_score,
                    "resting_hr": r.resting_heart_rate,
                    "hrv": r.hrv_rmssd_milli,
                    "spo2": r.spo2_percentage,
                    "skin_temp": r.skin_temp_celsius,
                    "created_at": r.created_at,
                } for r in recoveries]
                pd.DataFrame(recoveries_data).to_excel(writer, sheet_name='Recovery', index=False)

                # Workouts sheet
                query = session.query(Workout)
                if user_id:
                    query = query.filter_by(user_id=user_id)
                workouts = query.all()
                workouts_data = [{
                    "workout_id": w.whoop_workout_id,
                    "start_time": w.start_time,
                    "sport": w.sport_name,
                    "strain": w.strain,
                    "avg_hr": w.average_heart_rate,
                    "max_hr": w.max_heart_rate,
                    "calories": w.kilojoule,
                    "distance_m": w.distance_meter,
                } for w in workouts]
                pd.DataFrame(workouts_data).to_excel(writer, sheet_name='Workouts', index=False)

        return output_path

    # JSON Export Methods

    def export_cycles_json(self, user_id: Optional[int] = None) -> Path:
        """Export cycles data to JSON."""
        with self.db.get_session() as session:
            query = session.query(Cycle)
            if user_id:
                query = query.filter_by(user_id=user_id)

            cycles = query.all()

            # Convert to list of dicts
            data = []
            for cycle in cycles:
                data.append({
                    "cycle_id": cycle.whoop_cycle_id,
                    "start_time": cycle.start_time,
                    "end_time": cycle.end_time,
                    "timezone_offset": cycle.timezone_offset,
                    "score_state": cycle.score_state,
                    "strain": cycle.strain,
                    "kilojoule": cycle.kilojoule,
                    "average_heart_rate": cycle.average_heart_rate,
                    "max_heart_rate": cycle.max_heart_rate,
                    "created_at": cycle.created_at,
                    "updated_at": cycle.updated_at,
                })

            output_path = self._generate_filename("cycles", "json")
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

            return output_path

    def export_sleeps_json(self, user_id: Optional[int] = None) -> Path:
        """Export sleep data to JSON."""
        with self.db.get_session() as session:
            query = session.query(Sleep)
            if user_id:
                query = query.filter_by(user_id=user_id)

            sleeps = query.all()

            # Convert to list of dicts
            data = []
            for sleep in sleeps:
                data.append({
                    "sleep_id": sleep.whoop_sleep_id,
                    "cycle_id": sleep.whoop_cycle_id,
                    "start_time": sleep.start_time,
                    "end_time": sleep.end_time,
                    "timezone_offset": sleep.timezone_offset,
                    "is_nap": sleep.is_nap,
                    "score_state": sleep.score_state,
                    "stage_summary": {
                        "total_in_bed_milli": sleep.total_in_bed_milli,
                        "total_awake_milli": sleep.total_awake_milli,
                        "total_light_sleep_milli": sleep.total_light_sleep_milli,
                        "total_slow_wave_sleep_milli": sleep.total_slow_wave_sleep_milli,
                        "total_rem_sleep_milli": sleep.total_rem_sleep_milli,
                        "sleep_cycle_count": sleep.sleep_cycle_count,
                        "disturbance_count": sleep.disturbance_count,
                    },
                    "sleep_needed": {
                        "baseline_need_milli": sleep.baseline_need_milli,
                        "need_from_sleep_debt_milli": sleep.need_from_sleep_debt_milli,
                        "need_from_strain_milli": sleep.need_from_strain_milli,
                        "need_from_nap_milli": sleep.need_from_nap_milli,
                    },
                    "performance": {
                        "respiratory_rate": sleep.respiratory_rate,
                        "sleep_performance_pct": sleep.sleep_performance_pct,
                        "sleep_consistency_pct": sleep.sleep_consistency_pct,
                        "sleep_efficiency_pct": sleep.sleep_efficiency_pct,
                    },
                    "created_at": sleep.created_at,
                    "updated_at": sleep.updated_at,
                })

            output_path = self._generate_filename("sleeps", "json")
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

            return output_path

    def export_recoveries_json(self, user_id: Optional[int] = None) -> Path:
        """Export recovery data to JSON."""
        with self.db.get_session() as session:
            query = session.query(Recovery)
            if user_id:
                query = query.filter_by(user_id=user_id)

            recoveries = query.all()

            # Convert to list of dicts
            data = []
            for recovery in recoveries:
                data.append({
                    "cycle_id": recovery.whoop_cycle_id,
                    "sleep_id": recovery.whoop_sleep_id,
                    "score_state": recovery.score_state,
                    "user_calibrating": recovery.user_calibrating,
                    "recovery_score": recovery.recovery_score,
                    "resting_heart_rate": recovery.resting_heart_rate,
                    "hrv_rmssd_milli": recovery.hrv_rmssd_milli,
                    "spo2_percentage": recovery.spo2_percentage,
                    "skin_temp_celsius": recovery.skin_temp_celsius,
                    "created_at": recovery.created_at,
                    "updated_at": recovery.updated_at,
                })

            output_path = self._generate_filename("recoveries", "json")
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

            return output_path

    def export_workouts_json(self, user_id: Optional[int] = None) -> Path:
        """Export workout data to JSON."""
        with self.db.get_session() as session:
            query = session.query(Workout)
            if user_id:
                query = query.filter_by(user_id=user_id)

            workouts = query.all()

            # Convert to list of dicts
            data = []
            for workout in workouts:
                data.append({
                    "workout_id": workout.whoop_workout_id,
                    "start_time": workout.start_time,
                    "end_time": workout.end_time,
                    "timezone_offset": workout.timezone_offset,
                    "sport_name": workout.sport_name,
                    "score_state": workout.score_state,
                    "strain": workout.strain,
                    "average_heart_rate": workout.average_heart_rate,
                    "max_heart_rate": workout.max_heart_rate,
                    "kilojoule": workout.kilojoule,
                    "distance_meter": workout.distance_meter,
                    "altitude_gain_meter": workout.altitude_gain_meter,
                    "heart_rate_zones": {
                        "zone_zero_milli": workout.zone_zero_milli,
                        "zone_one_milli": workout.zone_one_milli,
                        "zone_two_milli": workout.zone_two_milli,
                        "zone_three_milli": workout.zone_three_milli,
                        "zone_four_milli": workout.zone_four_milli,
                        "zone_five_milli": workout.zone_five_milli,
                    },
                    "created_at": workout.created_at,
                    "updated_at": workout.updated_at,
                })

            output_path = self._generate_filename("workouts", "json")
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2)

            return output_path

    def export_all_json(self, user_id: Optional[int] = None) -> Dict[str, Path]:
        """Export all data to JSON files."""
        paths = {
            "cycles": self.export_cycles_json(user_id),
            "sleeps": self.export_sleeps_json(user_id),
            "recoveries": self.export_recoveries_json(user_id),
            "workouts": self.export_workouts_json(user_id),
        }
        return paths


# Simple CLI for export
if __name__ == "__main__":
    import sys

    exporter = DataExporter()

    if len(sys.argv) < 2:
        print("Usage: python -m utils.export <format>")
        print("  format: csv | json | all")
        sys.exit(1)

    format_type = sys.argv[1].lower()

    if format_type == "csv":
        print("Exporting all data to CSV...")
        paths = exporter.export_all_csv()
        print("\nExported files:")
        for name, path in paths.items():
            print(f"  {name}: {path}")

    elif format_type == "json":
        print("Exporting all data to JSON...")
        paths = exporter.export_all_json()
        print("\nExported files:")
        for name, path in paths.items():
            print(f"  {name}: {path}")

    elif format_type == "all":
        print("Exporting all data to CSV and JSON...")
        csv_paths = exporter.export_all_csv()
        json_paths = exporter.export_all_json()
        print("\nExported CSV files:")
        for name, path in csv_paths.items():
            print(f"  {name}: {path}")
        print("\nExported JSON files:")
        for name, path in json_paths.items():
            print(f"  {name}: {path}")

    else:
        print(f"Unknown format: {format_type}")
        sys.exit(1)

    print("\n✓ Export complete!")
