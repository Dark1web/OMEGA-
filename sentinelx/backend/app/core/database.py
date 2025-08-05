"""
SentinelX Database Manager
Multi-database integration: MySQL, Supabase, Redis, Firebase
"""

import asyncio
from typing import Optional, Dict, Any, AsyncGenerator
import logging
from contextlib import asynccontextmanager

# SQLAlchemy for MySQL
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import MetaData

# Supabase
from supabase import create_client, Client
import asyncpg

# Redis
import redis.asyncio as redis
from redis.asyncio import Redis

# Firebase
import firebase_admin
from firebase_admin import credentials, firestore, auth
import json

# Configuration
from app.core.config import settings, DatabaseConfig

logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base()
metadata = MetaData()

class DatabaseManager:
    """Centralized database connection manager"""
    
    def __init__(self):
        self.mysql_engine = None
        self.mysql_session_factory = None
        self.supabase_client: Optional[Client] = None
        self.redis_client: Optional[Redis] = None
        self.firebase_app = None
        self.firestore_db = None
        
    async def connect_all(self):
        """Initialize all database connections"""
        await asyncio.gather(
            self._connect_mysql(),
            self._connect_supabase(),
            self._connect_redis(),
            self._connect_firebase(),
            return_exceptions=True
        )
        logger.info("All database connections initialized")
    
    async def disconnect_all(self):
        """Close all database connections"""
        tasks = []
        
        if self.mysql_engine:
            tasks.append(self.mysql_engine.dispose())
        
        if self.redis_client:
            tasks.append(self.redis_client.close())
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info("All database connections closed")
    
    async def _connect_mysql(self):
        """Initialize MySQL connection"""
        try:
            # Create async engine
            self.mysql_engine = create_async_engine(
                settings.MYSQL_URL.replace("mysql+pymysql://", "mysql+aiomysql://"),
                **DatabaseConfig.MYSQL_CONFIG
            )
            
            # Create session factory
            self.mysql_session_factory = async_sessionmaker(
                self.mysql_engine,
                class_=AsyncSession,
                expire_on_commit=False
            )
            
            # Test connection
            async with self.mysql_engine.begin() as conn:
                await conn.run_sync(lambda sync_conn: sync_conn.execute("SELECT 1"))
            
            logger.info("✅ MySQL connection established")
            
        except Exception as e:
            logger.error(f"❌ MySQL connection failed: {e}")
            raise
    
    async def _connect_supabase(self):
        """Initialize Supabase connection"""
        try:
            self.supabase_client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_SERVICE_KEY
            )
            
            # Test connection with a simple query
            result = await self.supabase_client.table('alerts').select("id").limit(1).execute()
            
            logger.info("✅ Supabase connection established")
            
        except Exception as e:
            logger.error(f"❌ Supabase connection failed: {e}")
            # Don't raise - Supabase might not be set up yet
    
    async def _connect_redis(self):
        """Initialize Redis connection"""
        try:
            self.redis_client = redis.from_url(
                settings.REDIS_URL,
                password=settings.REDIS_PASSWORD,
                decode_responses=True,
                retry_on_timeout=True,
                socket_keepalive=True,
                socket_keepalive_options={}
            )
            
            # Test connection
            await self.redis_client.ping()
            
            logger.info("✅ Redis connection established")
            
        except Exception as e:
            logger.error(f"❌ Redis connection failed: {e}")
            # Don't raise - Redis is optional for basic functionality
    
    async def _connect_firebase(self):
        """Initialize Firebase connection"""
        try:
            # Initialize Firebase Admin SDK
            if not firebase_admin._apps:
                if settings.FIREBASE_SERVICE_ACCOUNT_PATH:
                    cred = credentials.Certificate(settings.FIREBASE_SERVICE_ACCOUNT_PATH)
                else:
                    # Use environment variables
                    firebase_config = {
                        "type": "service_account",
                        "project_id": settings.FIREBASE_PROJECT_ID,
                        "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID"),
                        "private_key": os.getenv("FIREBASE_PRIVATE_KEY", "").replace("\\n", "\n"),
                        "client_email": os.getenv("FIREBASE_CLIENT_EMAIL"),
                        "client_id": os.getenv("FIREBASE_CLIENT_ID"),
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                        "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_CERT_URL")
                    }
                    cred = credentials.Certificate(firebase_config)
                
                self.firebase_app = firebase_admin.initialize_app(cred)
            else:
                self.firebase_app = firebase_admin.get_app()
            
            # Initialize Firestore
            self.firestore_db = firestore.client()
            
            # Test connection
            test_doc = self.firestore_db.collection('_test').document('connection_test')
            test_doc.set({'timestamp': firestore.SERVER_TIMESTAMP})
            test_doc.delete()
            
            logger.info("✅ Firebase connection established")
            
        except Exception as e:
            logger.error(f"❌ Firebase connection failed: {e}")
            # Don't raise - Firebase might not be configured yet

# Global database manager instance
db_manager = DatabaseManager()

# Dependency injection for FastAPI
@asynccontextmanager
async def get_mysql_session() -> AsyncGenerator[AsyncSession, None]:
    """Get MySQL database session"""
    if not db_manager.mysql_session_factory:
        raise RuntimeError("MySQL not initialized")
    
    async with db_manager.mysql_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

def get_supabase_client() -> Client:
    """Get Supabase client"""
    if not db_manager.supabase_client:
        raise RuntimeError("Supabase not initialized")
    return db_manager.supabase_client

def get_redis_client() -> Redis:
    """Get Redis client"""
    if not db_manager.redis_client:
        raise RuntimeError("Redis not initialized")
    return db_manager.redis_client

def get_firestore_db():
    """Get Firestore database client"""
    if not db_manager.firestore_db:
        raise RuntimeError("Firebase not initialized")
    return db_manager.firestore_db

# Cache utilities
class CacheManager:
    """Redis cache management utilities"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            value = await self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """Set value in cache"""
        try:
            serialized = json.dumps(value, default=str)
            ttl = ttl or settings.CACHE_TTL
            await self.redis.set(key, serialized, ex=ttl)
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            await self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            return bool(await self.redis.exists(key))
        except Exception as e:
            logger.error(f"Cache exists error: {e}")
            return False

# Database utility functions
async def create_database_tables():
    """Create database tables if they don't exist"""
    if db_manager.mysql_engine:
        async with db_manager.mysql_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("MySQL tables created/verified")

async def check_database_health() -> Dict[str, str]:
    """Check health of all database connections"""
    health = {}
    
    # MySQL
    try:
        if db_manager.mysql_engine:
            async with db_manager.mysql_engine.begin() as conn:
                await conn.run_sync(lambda sync_conn: sync_conn.execute("SELECT 1"))
            health['mysql'] = 'healthy'
        else:
            health['mysql'] = 'disconnected'
    except Exception:
        health['mysql'] = 'unhealthy'
    
    # Redis
    try:
        if db_manager.redis_client:
            await db_manager.redis_client.ping()
            health['redis'] = 'healthy'
        else:
            health['redis'] = 'disconnected'
    except Exception:
        health['redis'] = 'unhealthy'
    
    # Supabase
    try:
        if db_manager.supabase_client:
            # Simple query to test connection
            await db_manager.supabase_client.table('alerts').select("id").limit(1).execute()
            health['supabase'] = 'healthy'
        else:
            health['supabase'] = 'disconnected'
    except Exception:
        health['supabase'] = 'unhealthy'
    
    # Firebase
    try:
        if db_manager.firestore_db:
            # Test Firestore connection
            db_manager.firestore_db.collection('_health').document('test').get()
            health['firebase'] = 'healthy'
        else:
            health['firebase'] = 'disconnected'
    except Exception:
        health['firebase'] = 'unhealthy'
    
    return health

# Transaction management utilities
class TransactionManager:
    """Multi-database transaction management"""
    
    def __init__(self):
        self.mysql_session = None
        self.operations = []
    
    async def __aenter__(self):
        """Start transaction context"""
        if db_manager.mysql_session_factory:
            self.mysql_session = db_manager.mysql_session_factory()
            await self.mysql_session.__aenter__()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """End transaction context"""
        if exc_type:
            # Rollback on error
            if self.mysql_session:
                await self.mysql_session.rollback()
                await self.mysql_session.__aexit__(exc_type, exc_val, exc_tb)
        else:
            # Commit on success
            if self.mysql_session:
                await self.mysql_session.commit()
                await self.mysql_session.__aexit__(exc_type, exc_val, exc_tb)
    
    def add_operation(self, operation: callable):
        """Add operation to transaction"""
        self.operations.append(operation)
    
    async def execute_all(self):
        """Execute all operations in transaction"""
        for operation in self.operations:
            await operation(self.mysql_session)