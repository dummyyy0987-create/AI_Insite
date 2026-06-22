from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey, Column, Table, Text, Float, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB
from app.db.session import Base

# Many-to-Many Map: Offering to Categories
offering_category_map = Table(
    "offering_category_map",
    Base.metadata,
    Column("offering_id", ForeignKey("service_offerings.offering_id"), primary_key=True),
    Column("category_id", ForeignKey("categories.category_id"), primary_key=True),
)

class Service(Base):
    __tablename__ = "services"
    service_id: Mapped[int] = mapped_column(primary_key=True)
    service_name: Mapped[str] = mapped_column(String(255), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    offerings: Mapped[List["ServiceOffering"]] = relationship(back_populates="service")

class ServiceOffering(Base):
    __tablename__ = "service_offerings"
    offering_id: Mapped[int] = mapped_column(primary_key=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.service_id"))
    offering_name: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    service: Mapped["Service"] = relationship(back_populates="offerings")
    assignment_group: Mapped["OfferingAssignmentMap"] = relationship(back_populates="offering", uselist=False)
    categories: Mapped[List["Category"]] = relationship(secondary=offering_category_map, back_populates="offerings")

class AssignmentGroup(Base):
    __tablename__ = "assignment_groups"
    assignment_group_id: Mapped[int] = mapped_column(primary_key=True)
    assignment_group_name: Mapped[str] = mapped_column(String(255), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class OfferingAssignmentMap(Base):
    __tablename__ = "offering_assignment_map"
    offering_id: Mapped[int] = mapped_column(ForeignKey("service_offerings.offering_id"), primary_key=True)
    assignment_group_id: Mapped[int] = mapped_column(ForeignKey("assignment_groups.assignment_group_id"))

    offering: Mapped["ServiceOffering"] = relationship(back_populates="assignment_group")

class Category(Base):
    __tablename__ = "categories"
    category_id: Mapped[int] = mapped_column(primary_key=True)
    category_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    offerings: Mapped[List["ServiceOffering"]] = relationship(secondary=offering_category_map, back_populates="categories")
    subcategories: Mapped[List["Subcategory"]] = relationship(back_populates="category")

class Subcategory(Base):
    __tablename__ = "subcategories"
    subcategory_id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.category_id"))
    subcategory_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    category: Mapped["Category"] = relationship(back_populates="subcategories")

class Incident(Base):
    __tablename__ = "incidents"
    incident_id: Mapped[int] = mapped_column(primary_key=True)
    short_description: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text)
    
    service_id: Mapped[int] = mapped_column(ForeignKey("services.service_id"))
    offering_id: Mapped[int] = mapped_column(ForeignKey("service_offerings.offering_id"))
    assignment_group_id: Mapped[int] = mapped_column(ForeignKey("assignment_groups.assignment_group_id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.category_id"))
    subcategory_id: Mapped[int] = mapped_column(ForeignKey("subcategories.subcategory_id"))
    
    embedding: Mapped[dict] = mapped_column(JSONB) # List of floats stored as JSON
    description_weight: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    subdescription_weight: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    category_weight: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    subcategory_weight: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

# ====================
# Clustering Related Models
# ====================

class SuperCluster(Base):
    __tablename__ = "super_clusters"
    super_cluster_id: Mapped[int] = mapped_column(primary_key=True)
    super_cluster_name: Mapped[str] = mapped_column(String(255))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    cluster_count: Mapped[int] = mapped_column(Integer, default=0)
    total_incident_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    clusters: Mapped[List["Cluster"]] = relationship(back_populates="super_cluster")

class Cluster(Base):
    __tablename__ = "clusters"
    cluster_id: Mapped[int] = mapped_column(primary_key=True)
    super_cluster_id: Mapped[Optional[int]] = mapped_column(ForeignKey("super_clusters.super_cluster_id"), nullable=True)
    cluster_name: Mapped[Optional[str]] = mapped_column(String(255))
    summary: Mapped[Optional[str]] = mapped_column(Text)
    root_cause: Mapped[Optional[str]] = mapped_column(Text)
    assignment_group: Mapped[Optional[str]] = mapped_column(String(255))
    confidence: Mapped[Optional[float]] = mapped_column(Float)
    centroid_embedding: Mapped[dict] = mapped_column(JSONB)  # list of floats as JSON
    incident_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_similarity: Mapped[Optional[float]] = mapped_column(Float)
    cluster_density: Mapped[Optional[float]] = mapped_column(Float)
    variance: Mapped[Optional[float]] = mapped_column(Float)
    noise_ratio: Mapped[Optional[float]] = mapped_column(Float)
    last_reclustered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    cluster_version: Mapped[int] = mapped_column(Integer, default=1)
    trend_score: Mapped[Optional[float]] = mapped_column(Float)
    emerging_problem_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    super_cluster: Mapped[Optional["SuperCluster"]] = relationship(back_populates="clusters")
    members: Mapped[List["ClusterMember"]] = relationship(back_populates="cluster", cascade="all, delete-orphan")
    feedback: Mapped[Optional["ClusterFeedback"]] = relationship(back_populates="cluster", uselist=False, cascade="all, delete-orphan")

    @property
    def super_cluster_name(self) -> Optional[str]:
        return self.super_cluster.super_cluster_name if self.super_cluster else None

class ClusterMember(Base):
    __tablename__ = "cluster_members"
    cluster_id: Mapped[int] = mapped_column(ForeignKey("clusters.cluster_id"), primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.incident_id"), primary_key=True)
    distance: Mapped[Optional[float]] = mapped_column(Float)
    is_representative: Mapped[bool] = mapped_column(Boolean, default=False)

    cluster: Mapped[Cluster] = relationship(back_populates="members")
    incident: Mapped["Incident"] = relationship()

class ClusterFeedback(Base):
    __tablename__ = "cluster_feedback"
    feedback_id: Mapped[int] = mapped_column(primary_key=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("clusters.cluster_id"), unique=True)
    approved_name: Mapped[str] = mapped_column(String(255))
    approved_assignment_group: Mapped[str] = mapped_column(String(255))
    reviewed_by: Mapped[str] = mapped_column(String(255))
    approved_at: Mapped[datetime] = mapped_column(DateTime, server_default=text('NOW()'))

    cluster: Mapped[Cluster] = relationship(back_populates="feedback", uselist=False)
