import uuid
from datetime import date
from sqlalchemy import String, DateTime, Date, Text, Float, ForeignKey, func, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class DietLog(Base):
    __tablename__ = "diet_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("users.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    raw_text: Mapped[str] = mapped_column(
        Text, 
        nullable=False
    )
    log_date: Mapped[date] = mapped_column(
        Date, 
        default=date.today, 
        nullable=False,
        index=True
    )
    
    total_calories: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    total_protein: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    total_carbs: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    total_fat: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now(), 
        nullable=False
    )

    # Relationships
    user = relationship("User", back_populates="diet_logs")
    food_items = relationship(
        "FoodItem", 
        back_populates="diet_log", 
        cascade="all, delete-orphan"
    )


class FoodItem(Base):
    __tablename__ = "food_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4
    )
    diet_log_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        ForeignKey("diet_logs.id", ondelete="CASCADE"), 
        nullable=False,
        index=True
    )
    name: Mapped[str] = mapped_column(
        String(255), 
        nullable=False
    )
    quantity: Mapped[float] = mapped_column(
        Float, 
        default=1.0, 
        nullable=False
    )
    unit: Mapped[str] = mapped_column(
        String(50), 
        nullable=False
    ) # cup, gram, piece, etc.
    
    calories: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    protein: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    carbs: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    fat: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        nullable=False
    )

    # Relationships
    diet_log = relationship("DietLog", back_populates="food_items")


class Food(Base):
    __tablename__ = "foods"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4
    )
    food_name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )
    serving_size: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )
    calories: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    protein: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    carbs: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    fat: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    fiber: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    sugar: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    sodium: Mapped[float] = mapped_column(
        Float, 
        default=0.0, 
        nullable=False
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        nullable=False
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now(), 
        nullable=False
    )

    __table_args__ = (
        Index(
            "idx_foods_name_trgm",
            "food_name",
            postgresql_using="gin",
            postgresql_ops={"food_name": "gin_trgm_ops"}
        ),
    )
