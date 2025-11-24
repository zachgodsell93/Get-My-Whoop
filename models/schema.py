"""
SQLAlchemy ORM models for Whoop data.
Designed for SQLite with easy migration to PostgreSQL.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Float,
    Boolean,
    Text,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    """User profile and authentication data."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    whoop_user_id = Column(BigInteger, unique=True, nullable=False, index=True)
    email = Column(String(255))
    first_name = Column(String(100))
    last_name = Column(String(100))

    # Body measurements
    height_meter = Column(Float)
    weight_kilogram = Column(Float)
    max_heart_rate = Column(Integer)

    # OAuth tokens (should be encrypted)
    access_token = Column(Text)
    refresh_token = Column(Text)
    token_expires_at = Column(String(50))  # ISO datetime

    # Timestamps
    created_at = Column(String(50), default=lambda: datetime.now(timezone.utc).isoformat())
    updated_at = Column(String(50), onupdate=lambda: datetime.now(timezone.utc).isoformat())

    # Relationships
    cycles = relationship("Cycle", back_populates="user", cascade="all, delete-orphan")
    sleeps = relationship("Sleep", back_populates="user", cascade="all, delete-orphan")
    recoveries = relationship("Recovery", back_populates="user", cascade="all, delete-orphan")
    workouts = relationship("Workout", back_populates="user", cascade="all, delete-orphan")
    sync_statuses = relationship("SyncStatus", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.whoop_user_id}, email={self.email})>"


class Cycle(Base):
    """Physiological cycle data (sleep-wake cycle, not calendar day)."""

    __tablename__ = "cycles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    whoop_cycle_id = Column(BigInteger, unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Timestamps
    start_time = Column(String(50), nullable=False)
    end_time = Column(String(50))  # Null if cycle still active
    timezone_offset = Column(String(10))

    # Score state
    score_state = Column(String(20))  # SCORED, PENDING_SCORE, UNSCORABLE

    # Score data (null if not scored)
    strain = Column(Float)  # 0-21 scale
    kilojoule = Column(Float)
    average_heart_rate = Column(Integer)
    max_heart_rate = Column(Integer)

    # Metadata
    created_at = Column(String(50))
    updated_at = Column(String(50))
    synced_at = Column(String(50), default=lambda: datetime.now(timezone.utc).isoformat())

    # Relationships
    user = relationship("User", back_populates="cycles")
    sleeps = relationship("Sleep", back_populates="cycle")
    recoveries = relationship("Recovery", back_populates="cycle")

    __table_args__ = (
        Index("idx_cycles_user_start", "user_id", "start_time"),
    )

    def __repr__(self):
        return f"<Cycle(id={self.whoop_cycle_id}, start={self.start_time})>"


class Sleep(Base):
    """Sleep session data with detailed metrics."""

    __tablename__ = "sleeps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    whoop_sleep_id = Column(String(50), unique=True, nullable=False, index=True)  # UUID
    whoop_cycle_id = Column(BigInteger, ForeignKey("cycles.whoop_cycle_id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Timestamps
    start_time = Column(String(50), nullable=False)
    end_time = Column(String(50), nullable=False)
    timezone_offset = Column(String(10))

    # Sleep type
    is_nap = Column(Boolean, default=False)

    # Score state
    score_state = Column(String(20))  # SCORED, PENDING_SCORE, UNSCORABLE

    # Stage summary (milliseconds)
    total_in_bed_milli = Column(BigInteger)
    total_awake_milli = Column(BigInteger)
    total_no_data_milli = Column(BigInteger)
    total_light_sleep_milli = Column(BigInteger)
    total_slow_wave_sleep_milli = Column(BigInteger)  # Deep sleep
    total_rem_sleep_milli = Column(BigInteger)
    sleep_cycle_count = Column(Integer)
    disturbance_count = Column(Integer)

    # Sleep needed (milliseconds)
    baseline_need_milli = Column(BigInteger)
    need_from_sleep_debt_milli = Column(BigInteger)
    need_from_strain_milli = Column(BigInteger)
    need_from_nap_milli = Column(BigInteger)

    # Performance metrics
    respiratory_rate = Column(Float)  # breaths per minute
    sleep_performance_pct = Column(Integer)  # 0-100
    sleep_consistency_pct = Column(Integer)  # 0-100
    sleep_efficiency_pct = Column(Float)  # time asleep / time in bed

    # Metadata
    created_at = Column(String(50))
    updated_at = Column(String(50))
    synced_at = Column(String(50), default=lambda: datetime.now(timezone.utc).isoformat())

    # Relationships
    user = relationship("User", back_populates="sleeps")
    cycle = relationship("Cycle", back_populates="sleeps")
    recoveries = relationship("Recovery", back_populates="sleep")

    __table_args__ = (
        Index("idx_sleeps_user_start", "user_id", "start_time"),
    )

    def __repr__(self):
        return f"<Sleep(id={self.whoop_sleep_id}, start={self.start_time}, nap={self.is_nap})>"


class Recovery(Base):
    """Recovery score and metrics."""

    __tablename__ = "recoveries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    whoop_cycle_id = Column(BigInteger, ForeignKey("cycles.whoop_cycle_id"), index=True)
    whoop_sleep_id = Column(String(50), ForeignKey("sleeps.whoop_sleep_id"), index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Score state
    score_state = Column(String(20))  # SCORED, PENDING_SCORE, UNSCORABLE

    # Score data (null if not scored)
    user_calibrating = Column(Boolean)
    recovery_score = Column(Integer)  # 0-100
    resting_heart_rate = Column(Integer)  # bpm
    hrv_rmssd_milli = Column(Float)  # milliseconds
    spo2_percentage = Column(Float)  # WHOOP 4.0 only
    skin_temp_celsius = Column(Float)  # WHOOP 4.0 only

    # Metadata
    created_at = Column(String(50))
    updated_at = Column(String(50))
    synced_at = Column(String(50), default=lambda: datetime.now(timezone.utc).isoformat())

    # Relationships
    user = relationship("User", back_populates="recoveries")
    cycle = relationship("Cycle", back_populates="recoveries")
    sleep = relationship("Sleep", back_populates="recoveries")

    __table_args__ = (
        Index("idx_recoveries_user_created", "user_id", "created_at"),
    )

    def __repr__(self):
        return f"<Recovery(cycle_id={self.whoop_cycle_id}, score={self.recovery_score})>"


class Workout(Base):
    """Workout/activity data with performance metrics."""

    __tablename__ = "workouts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    whoop_workout_id = Column(String(50), unique=True, nullable=False, index=True)  # UUID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Timestamps
    start_time = Column(String(50), nullable=False)
    end_time = Column(String(50), nullable=False)
    timezone_offset = Column(String(10))

    # Sport info
    sport_name = Column(String(100))
    sport_id = Column(Integer)  # Legacy field, expires 09/01/2025

    # Score state
    score_state = Column(String(20))  # SCORED, PENDING_SCORE, UNSCORABLE

    # Performance metrics
    strain = Column(Float)  # 0-21 scale
    average_heart_rate = Column(Integer)
    max_heart_rate = Column(Integer)
    kilojoule = Column(Float)
    percent_recorded = Column(Float)  # Data completeness

    # GPS data (if available)
    distance_meter = Column(Float)
    altitude_gain_meter = Column(Float)
    altitude_change_meter = Column(Float)

    # Heart rate zones (milliseconds in each zone)
    zone_zero_milli = Column(BigInteger)  # 0-50% max HR
    zone_one_milli = Column(BigInteger)  # 50-60% max HR
    zone_two_milli = Column(BigInteger)  # 60-70% max HR
    zone_three_milli = Column(BigInteger)  # 70-80% max HR
    zone_four_milli = Column(BigInteger)  # 80-90% max HR
    zone_five_milli = Column(BigInteger)  # 90-100% max HR

    # Metadata
    created_at = Column(String(50))
    updated_at = Column(String(50))
    synced_at = Column(String(50), default=lambda: datetime.now(timezone.utc).isoformat())

    # Relationships
    user = relationship("User", back_populates="workouts")

    __table_args__ = (
        Index("idx_workouts_user_start", "user_id", "start_time"),
    )

    def __repr__(self):
        return f"<Workout(id={self.whoop_workout_id}, sport={self.sport_name}, start={self.start_time})>"


class SyncStatus(Base):
    """Track synchronization status for incremental updates."""

    __tablename__ = "sync_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    endpoint = Column(String(50), nullable=False)  # 'cycles', 'sleeps', 'recoveries', 'workouts'

    # Sync tracking
    last_sync_time = Column(String(50))  # When sync was performed
    last_data_timestamp = Column(String(50))  # Latest data point timestamp
    status = Column(String(20), default="pending")  # 'success', 'error', 'in_progress'
    error_message = Column(Text)
    records_synced = Column(Integer, default=0)

    # Metadata
    created_at = Column(String(50), default=lambda: datetime.utcnow().isoformat())
    updated_at = Column(String(50), onupdate=lambda: datetime.utcnow().isoformat())

    # Relationships
    user = relationship("User", back_populates="sync_statuses")

    __table_args__ = (
        Index("idx_sync_status_user_endpoint", "user_id", "endpoint"),
    )

    def __repr__(self):
        return f"<SyncStatus(user_id={self.user_id}, endpoint={self.endpoint}, status={self.status})>"
