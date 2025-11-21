"""
API Gateway Service for Institutional Crypto Trading System

This module implements a microservice for API gateway and external access.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Optional, Set, Tuple, Union
import uuid

import aiohttp
from fastapi import APIRouter, HTTPException, Query, Body, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt
from pydantic import BaseModel

from src.infrastructure.microservice import Microservice
from src.infrastructure.config import get_config
from src.services.registry.service_registry import ServiceRegistryClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Authentication models
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class User(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = None

class UserInDB(User):
    hashed_password: str

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class APIGatewayService(Microservice):
    """
    API gateway service for external access.
    Handles API routing, authentication, and rate limiting.
    """
    
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 8508,
        registry_host: str = "localhost",
        registry_port: int = 8500,
        message_bus_servers: str = "localhost:9092",
        config_path: str = None
    ):
        """
        Initialize the API gateway service.
        
        Args:
            host: Host to bind this service to
            port: Port to bind this service to
            registry_host: Host of the service registry
            registry_port: Port of the service registry
            message_bus_servers: Kafka bootstrap servers
            config_path: Path to configuration file
        """
        super().__init__(
            service_name="api_gateway",
            service_version="1.0.0",
            host=host,
            port=port,
            registry_host=registry_host,
            registry_port=registry_port,
            message_bus_servers=message_bus_servers,
            config_path=config_path
        )
        
        # Gateway state
        self.service_registry_client = None
        self.service_cache = {}
        self.cache_expiry = 60  # seconds
        self.last_cache_update = 0
        
        # Authentication settings
        self.secret_key = "your-secret-key"  # Should be loaded from secure storage
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        
        # Rate limiting
        self.rate_limit = 1000  # requests per minute
        self.rate_limit_window = 60  # seconds
        self.rate_limit_counters = {}
        
        # Set up CORS
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # In production, restrict to specific origins
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Set up API routes
        self.setup_api_routes()
    
    def setup_api_routes(self):
        """Set up API routes for the API gateway."""
        # Authentication router
        auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
        
        @auth_router.post("/token", response_model=Token)
        async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
            """
            Get an access token.
            
            Args:
                form_data: OAuth2 form data
            """
            user = await self.authenticate_user(form_data.username, form_data.password)
            if not user:
                raise HTTPException(
                    status_code=401,
                    detail="Incorrect username or password",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            access_token = self.create_access_token(
                data={"sub": user.username}
            )
            
            return {"access_token": access_token, "token_type": "bearer"}
        
        # System router
        system_router = APIRouter(prefix="/system", tags=["System"])
        
        @system_router.get("/status")
        async def get_system_status(token: str = Depends(oauth2_scheme)):
            """
            Get system status.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Get system status
            return await self.get_system_status()
        
        @system_router.get("/services")
        async def get_services(token: str = Depends(oauth2_scheme)):
            """
            Get available services.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Get services
            services = await self.service_registry_client.get_all_services()
            
            # Group services by name
            service_groups = {}
            for service in services:
                name = service["name"]
                if name not in service_groups:
                    service_groups[name] = []
                service_groups[name].append(service)
            
            return service_groups
        
        # Market data router
        market_data_router = APIRouter(prefix="/market-data", tags=["Market Data"])
        
        @market_data_router.get("/exchanges")
        async def get_exchanges(token: str = Depends(oauth2_scheme)):
            """
            Get available exchanges.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to market data service
            return await self.forward_request("market_data", "/market-data/exchanges")
        
        @market_data_router.get("/pairs")
        async def get_trading_pairs(
            exchange: str = Query(..., description="Exchange name"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get available trading pairs for an exchange.
            
            Args:
                exchange: Exchange name
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to market data service
            return await self.forward_request("market_data", f"/market-data/pairs?exchange={exchange}")
        
        @market_data_router.get("/ticker")
        async def get_ticker(
            exchange: str = Query(..., description="Exchange name"),
            symbol: str = Query(..., description="Trading pair symbol"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get current ticker data for a trading pair.
            
            Args:
                exchange: Exchange name
                symbol: Trading pair symbol
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to market data service
            return await self.forward_request("market_data", f"/market-data/ticker?exchange={exchange}&symbol={symbol}")
        
        @market_data_router.get("/orderbook")
        async def get_order_book(
            exchange: str = Query(..., description="Exchange name"),
            symbol: str = Query(..., description="Trading pair symbol"),
            depth: int = Query(10, description="Order book depth"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get current order book for a trading pair.
            
            Args:
                exchange: Exchange name
                symbol: Trading pair symbol
                depth: Order book depth
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to market data service
            return await self.forward_request("market_data", f"/market-data/orderbook?exchange={exchange}&symbol={symbol}&depth={depth}")
        
        # Strategy router
        strategy_router = APIRouter(prefix="/strategies", tags=["Strategies"])
        
        @strategy_router.get("/")
        async def get_strategies(token: str = Depends(oauth2_scheme)):
            """
            Get available strategies.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to strategy service
            return await self.forward_request("strategy", "/strategies")
        
        @strategy_router.get("/{strategy_id}")
        async def get_strategy(
            strategy_id: str,
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get strategy details.
            
            Args:
                strategy_id: Strategy ID
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to strategy service
            return await self.forward_request("strategy", f"/strategies/{strategy_id}")
        
        @strategy_router.post("/{strategy_id}/activate")
        async def activate_strategy(
            strategy_id: str,
            token: str = Depends(oauth2_scheme)
        ):
            """
            Activate a strategy.
            
            Args:
                strategy_id: Strategy ID
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to strategy service
            return await self.forward_request("strategy", f"/strategies/{strategy_id}/activate", method="POST")
        
        @strategy_router.post("/{strategy_id}/deactivate")
        async def deactivate_strategy(
            strategy_id: str,
            token: str = Depends(oauth2_scheme)
        ):
            """
            Deactivate a strategy.
            
            Args:
                strategy_id: Strategy ID
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to strategy service
            return await self.forward_request("strategy", f"/strategies/{strategy_id}/deactivate", method="POST")
        
        # Portfolio router
        portfolio_router = APIRouter(prefix="/portfolio", tags=["Portfolio"])
        
        @portfolio_router.get("/")
        async def get_portfolio(token: str = Depends(oauth2_scheme)):
            """
            Get current portfolio state.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to portfolio service
            return await self.forward_request("portfolio", "/portfolio")
        
        @portfolio_router.get("/positions")
        async def get_positions(
            symbol: Optional[str] = Query(None, description="Filter by symbol"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get current positions.
            
            Args:
                symbol: Filter by symbol
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to portfolio service
            url = "/portfolio/positions"
            if symbol:
                url += f"?symbol={symbol}"
            
            return await self.forward_request("portfolio", url)
        
        @portfolio_router.get("/performance")
        async def get_performance(
            timeframe: str = Query("1d", description="Timeframe (1h, 1d, 1w, 1m, all)"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get portfolio performance.
            
            Args:
                timeframe: Timeframe
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to portfolio service
            return await self.forward_request("portfolio", f"/portfolio/performance?timeframe={timeframe}")
        
        # Risk router
        risk_router = APIRouter(prefix="/risk", tags=["Risk"])
        
        @risk_router.get("/metrics")
        async def get_risk_metrics(token: str = Depends(oauth2_scheme)):
            """
            Get current risk metrics.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to risk service
            return await self.forward_request("risk", "/risk/metrics")
        
        @risk_router.get("/limits")
        async def get_risk_limits(token: str = Depends(oauth2_scheme)):
            """
            Get current risk limits.
            
            Args:
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to risk service
            return await self.forward_request("risk", "/risk/limits")
        
        @risk_router.get("/events")
        async def get_risk_events(
            event_type: Optional[str] = Query(None, description="Filter by event type"),
            severity: Optional[str] = Query(None, description="Filter by severity"),
            limit: int = Query(100, description="Number of events to return"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get risk events.
            
            Args:
                event_type: Filter by event type
                severity: Filter by severity
                limit: Number of events to return
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to risk service
            url = "/risk/events"
            params = []
            if event_type:
                params.append(f"event_type={event_type}")
            if severity:
                params.append(f"severity={severity}")
            if limit != 100:
                params.append(f"limit={limit}")
            
            if params:
                url += "?" + "&".join(params)
            
            return await self.forward_request("risk", url)
        
        # Execution router
        execution_router = APIRouter(prefix="/execution", tags=["Execution"])
        
        @execution_router.get("/orders")
        async def get_orders(
            status: Optional[str] = Query(None, description="Filter by order status"),
            symbol: Optional[str] = Query(None, description="Filter by symbol"),
            limit: int = Query(100, description="Number of orders to return"),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Get orders.
            
            Args:
                status: Filter by order status
                symbol: Filter by symbol
                limit: Number of orders to return
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to execution service
            url = "/execution/orders"
            params = []
            if status:
                params.append(f"status={status}")
            if symbol:
                params.append(f"symbol={symbol}")
            if limit != 100:
                params.append(f"limit={limit}")
            
            if params:
                url += "?" + "&".join(params)
            
            return await self.forward_request("execution", url)
        
        @execution_router.post("/orders")
        async def create_order(
            order: Dict = Body(...),
            token: str = Depends(oauth2_scheme)
        ):
            """
            Create a new order.
            
            Args:
                order: Order definition
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to execution service
            return await self.forward_request("execution", "/execution/orders", method="POST", data=order)
        
        @execution_router.post("/orders/{order_id}/cancel")
        async def cancel_order(
            order_id: str,
            token: str = Depends(oauth2_scheme)
        ):
            """
            Cancel an order.
            
            Args:
                order_id: Order ID
                token: Access token
            """
            # Verify token
            await self.get_current_user(token)
            
            # Forward request to execution service
            return await self.forward_request("execution", f"/execution/orders/{order_id}/cancel", method="POST")
        
        # Add routers to app
        self.app.include_router(auth_router)
        self.app.include_router(system_router)
        self.app.include_router(market_data_router)
        self.app.include_router(strategy_router)
        self.app.include_router(portfolio_router)
        self.app.include_router(risk_router)
        self.app.include_router(execution_router)
        
        # Add rate limiting middleware
        @self.app.middleware("http")
        async def rate_limit_middleware(request: Request, call_next):
            # Get client IP
            client_ip = request.client.host
            
            # Check rate limit
            current_time = time.time()
            if client_ip not in self.rate_limit_counters:
                self.rate_limit_counters[client_ip] = {
                    "count": 0,
                    "window_start": current_time
                }
            
            # Reset counter if window has expired
            if current_time - self.rate_limit_counters[client_ip]["window_start"] > self.rate_limit_window:
                self.rate_limit_counters[client_ip] = {
                    "count": 0,
                    "window_start": current_time
                }
            
            # Increment counter
            self.rate_limit_counters[client_ip]["count"] += 1
            
            # Check if rate limit exceeded
            if self.rate_limit_counters[client_ip]["count"] > self.rate_limit:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded"}
                )
            
            # Process request
            return await call_next(request)
    
    async def initialize(self):
        """Initialize the API gateway service."""
        logger.info("Initializing API gateway service...")
        
        # Load configuration
        config = get_config()
        self.rate_limit = config.get("services.api_gateway.rate_limit", 1000)
        
        # Initialize service registry client
        self.service_registry_client = ServiceRegistryClient(
            registry_host=self.registry_host,
            registry_port=self.registry_port,
            service_name="api_gateway"
        )
        
        # Load secret key
        self.secret_key = config.get("security.jwt_secret_key", self.secret_key)
        
        logger.info("API gateway service initialized successfully")
    
    async def get_service_url(self, service_name: str) -> Optional[str]:
        """
        Get URL for a service.
        
        Args:
            service_name: Service name
            
        Returns:
            str: Service URL or None if not found
        """
        # Check cache
        if time.time() - self.last_cache_update < self.cache_expiry and service_name in self.service_cache:
            return self.service_cache[service_name]
        
        # Discover service
        services = await self.service_registry_client.discover(service_name)
        if not services:
            return None
        
        # Get first healthy service
        for service in services:
            if service.get("healthy", True):
                url = f"http://{service['host']}:{service['port']}"
                
                # Update cache
                self.service_cache[service_name] = url
                self.last_cache_update = time.time()
                
                return url
        
        return None
    
    async def forward_request(
        self,
        service_name: str,
        path: str,
        method: str = "GET",
        data: Optional[Dict] = None
    ) -> Dict:
        """
        Forward a request to a service.
        
        Args:
            service_name: Service name
            path: API path
            method: HTTP method
            data: Request data
            
        Returns:
            Dict: Response data
        """
        # Get service URL
        service_url = await self.get_service_url(service_name)
        if not service_url:
            raise HTTPException(status_code=503, detail=f"Service not available: {service_name}")
        
        # Forward request
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{service_url}{path}"
                
                if method == "GET":
                    async with session.get(url) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            raise HTTPException(status_code=response.status, detail=error_text)
                        
                        return await response.json()
                elif method == "POST":
                    async with session.post(url, json=data) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            raise HTTPException(status_code=response.status, detail=error_text)
                        
                        return await response.json()
                elif method == "PUT":
                    async with session.put(url, json=data) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            raise HTTPException(status_code=response.status, detail=error_text)
                        
                        return await response.json()
                elif method == "DELETE":
                    async with session.delete(url) as response:
                        if response.status != 200:
                            error_text = await response.text()
                            raise HTTPException(status_code=response.status, detail=error_text)
                        
                        return await response.json()
                else:
                    raise HTTPException(status_code=400, detail=f"Unsupported method: {method}")
                
        except aiohttp.ClientError as e:
            logger.error(f"Error forwarding request to {service_name}: {e}")
            raise HTTPException(status_code=503, detail=f"Service error: {str(e)}")
    
    async def get_system_status(self) -> Dict:
        """
        Get system status.
        
        Returns:
            Dict: System status
        """
        # Get all services
        services = await self.service_registry_client.get_all_services()
        
        # Group services by name
        service_groups = {}
        for service in services:
            name = service["name"]
            if name not in service_groups:
                service_groups[name] = []
            service_groups[name].append(service)
        
        # Calculate service health
        service_health = {}
        for name, instances in service_groups.items():
            service_health[name] = {
                "total": len(instances),
                "healthy": sum(1 for s in instances if s.get("healthy", False)),
                "status": "healthy" if all(s.get("healthy", False) for s in instances) else "degraded"
            }
        
        # Calculate overall system health
        system_health = "healthy"
        if not service_health:
            system_health = "unknown"
        elif any(h["status"] != "healthy" for h in service_health.values()):
            system_health = "degraded"
        
        return {
            "status": system_health,
            "services": service_health,
            "timestamp": time.time()
        }
    
    def get_password_hash(self, password: str) -> str:
        """
        Get password hash.
        
        Args:
            password: Password
            
        Returns:
            str: Password hash
        """
        # In a real system, use a proper password hashing library
        return f"hashed_{password}"
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """
        Verify password.
        
        Args:
            plain_password: Plain password
            hashed_password: Hashed password
            
        Returns:
            bool: True if password is correct
        """
        # In a real system, use a proper password hashing library
        return hashed_password == f"hashed_{plain_password}"
    
    async def get_user(self, username: str) -> Optional[UserInDB]:
        """
        Get user by username.
        
        Args:
            username: Username
            
        Returns:
            UserInDB: User or None if not found
        """
        # In a real system, get user from database
        if username == "admin":
            return UserInDB(
                username="admin",
                email="admin@example.com",
                full_name="Admin User",
                disabled=False,
                hashed_password=self.get_password_hash("password")
            )
        return None
    
    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """
        Authenticate user.
        
        Args:
            username: Username
            password: Password
            
        Returns:
            User: User or None if authentication failed
        """
        user = await self.get_user(username)
        if not user:
            return None
        if not self.verify_password(password, user.hashed_password):
            return None
        return user
    
    def create_access_token(self, data: Dict) -> str:
        """
        Create access token.
        
        Args:
            data: Token data
            
        Returns:
            str: Access token
        """
        to_encode = data.copy()
        expire = time.time() + self.access_token_expire_minutes * 60
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    async def get_current_user(self, token: str) -> User:
        """
        Get current user from token.
        
        Args:
            token: Access token
            
        Returns:
            User: Current user
            
        Raises:
            HTTPException: If token is invalid
        """
        credentials_exception = HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            username: str = payload.get("sub")
            if username is None:
                raise credentials_exception
            token_data = TokenData(username=username)
        except jwt.PyJWTError:
            raise credentials_exception
        
        user = await self.get_user(token_data.username)
        if user is None:
            raise credentials_exception
        
        return user
    
    async def cleanup(self):
        """Clean up resources."""
        logger.info("Cleaning up API gateway service...")
        # No resources to clean up
        logger.info("API gateway service cleaned up successfully")
    
    def get_metrics(self) -> Dict:
        """
        Get service metrics.
        
        Returns:
            Dict: Service metrics
        """
        metrics = super().get_metrics()
        
        # Add API gateway specific metrics
        metrics.update({
            "rate_limit": self.rate_limit,
            "active_clients": len(self.rate_limit_counters),
            "cached_services": len(self.service_cache)
        })
        
        return metrics


async def main():
    """Run the API gateway service."""
    service = APIGatewayService()
    await service.start()

if __name__ == "__main__":
    asyncio.run(main())
