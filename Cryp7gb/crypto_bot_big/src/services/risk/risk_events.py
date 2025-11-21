"""
Risk Events for Institutional Crypto Trading System

This module implements functionality for managing risk events.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.future import select

from src.infrastructure.config import get_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base()

# Risk Event table definition
class RiskEvent(Base):
    __tablename__ = "risk_events"
    
    id = sa.Column(sa.String(36), primary_key=True)
    event_type = sa.Column(sa.String(50), nullable=False)
    severity = sa.Column(sa.String(20), nullable=False)
    details = sa.Column(sa.JSON, nullable=True)
    created_at = sa.Column(sa.Float, nullable=False)
    resolved_at = sa.Column(sa.Float, nullable=True)
    resolved_by = sa.Column(sa.String(50), nullable=True)
    resolution_details = sa.Column(sa.JSON, nullable=True)
    
    def to_dict(self):
        return {
            "id": self.id,
            "event_type": self.event_type,
            "severity": self.severity,
            "details": self.details,
            "created_at": self.created_at,
            "resolved_at": self.resolved_at,
            "resolved_by": self.resolved_by,
            "resolution_details": self.resolution_details
        }


class RiskEventManager:
    """
    Manager for risk events.
    Handles creation, storage, and resolution of risk events.
    """
    
    def __init__(
        self,
        db_url: Optional[str] = None
    ):
        """
        Initialize the risk event manager.
        
        Args:
            db_url: Database URL for risk event storage
        """
        self.db_url = db_url
        self.engine = None
        self.async_session = None
    
    async def initialize(self):
        """Initialize the risk event manager."""
        logger.info("Initializing risk event manager...")
        
        # Load configuration
        config = get_config()
        
        # Set database URL
        if not self.db_url:
            self.db_url = config.get("databases.relational.url")
            if self.db_url and not self.db_url.startswith("postgresql+asyncpg://"):
                # Convert to asyncpg URL
                self.db_url = self.db_url.replace("postgresql://", "postgresql+asyncpg://")
        
        # Initialize database
        if self.db_url:
            self.engine = create_async_engine(self.db_url)
            self.async_session = sessionmaker(
                self.engine, expire_on_commit=False, class_=AsyncSession
            )
            
            # Create tables
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Risk event manager initialized successfully")
    
    async def create_event(
        self,
        event_type: str,
        severity: str,
        details: Optional[Dict] = None
    ) -> str:
        """
        Create a new risk event.
        
        Args:
            event_type: Event type
            severity: Event severity (low, medium, high)
            details: Event details
            
        Returns:
            str: Event ID
        """
        # Generate event ID
        event_id = str(uuid.uuid4())
        
        # Create event record
        event = RiskEvent(
            id=event_id,
            event_type=event_type,
            severity=severity,
            details=details,
            created_at=time.time()
        )
        
        # Save event record
        if self.async_session:
            async with self.async_session() as session:
                session.add(event)
                await session.commit()
        
        logger.info(f"Created risk event: {event_id} ({event_type}, {severity})")
        
        return event_id
    
    async def get_event(self, event_id: str) -> Optional[Dict]:
        """
        Get event details.
        
        Args:
            event_id: Event ID
            
        Returns:
            Dict: Event details or None if not found
        """
        if not self.async_session:
            return None
        
        async with self.async_session() as session:
            result = await session.execute(
                select(RiskEvent).where(RiskEvent.id == event_id)
            )
            event = result.scalars().first()
            
            if event:
                return event.to_dict()
        
        return None
    
    async def get_events(
        self,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get events.
        
        Args:
            event_type: Filter by event type
            severity: Filter by severity
            limit: Number of events to return
            
        Returns:
            List[Dict]: List of events
        """
        if not self.async_session:
            return []
        
        async with self.async_session() as session:
            query = select(RiskEvent)
            
            # Apply filters
            if event_type:
                query = query.where(RiskEvent.event_type == event_type)
            if severity:
                query = query.where(RiskEvent.severity == severity)
            
            # Apply limit and order by
            query = query.order_by(RiskEvent.created_at.desc()).limit(limit)
            
            result = await session.execute(query)
            events = result.scalars().all()
            
            return [event.to_dict() for event in events]
    
    async def resolve_event(
        self,
        event_id: str,
        resolved_by: str,
        resolution_details: Optional[Dict] = None
    ) -> bool:
        """
        Resolve a risk event.
        
        Args:
            event_id: Event ID
            resolved_by: User who resolved the event
            resolution_details: Resolution details
            
        Returns:
            bool: Success status
        """
        if not self.async_session:
            return False
        
        async with self.async_session() as session:
            result = await session.execute(
                select(RiskEvent).where(RiskEvent.id == event_id)
            )
            event = result.scalars().first()
            
            if not event:
                return False
            
            # Check if already resolved
            if event.resolved_at:
                return False
            
            # Update event
            event.resolved_at = time.time()
            event.resolved_by = resolved_by
            event.resolution_details = resolution_details
            
            # Commit changes
            await session.commit()
            
            logger.info(f"Resolved risk event: {event_id} (by {resolved_by})")
            
            return True
    
    async def get_active_events(
        self,
        severity: Optional[str] = None
    ) -> List[Dict]:
        """
        Get active (unresolved) events.
        
        Args:
            severity: Filter by severity
            
        Returns:
            List[Dict]: List of active events
        """
        if not self.async_session:
            return []
        
        async with self.async_session() as session:
            query = select(RiskEvent).where(RiskEvent.resolved_at == None)
            
            # Apply filters
            if severity:
                query = query.where(RiskEvent.severity == severity)
            
            # Order by severity and creation time
            query = query.order_by(
                sa.case(
                    (RiskEvent.severity == "high", 1),
                    (RiskEvent.severity == "medium", 2),
                    else_=3
                ),
                RiskEvent.created_at
            )
            
            result = await session.execute(query)
            events = result.scalars().all()
            
            return [event.to_dict() for event in events]
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up risk event manager...")
        
        # Close database connection
        if self.engine:
            await self.engine.dispose()
            
        logger.info("Risk event manager cleaned up successfully")
