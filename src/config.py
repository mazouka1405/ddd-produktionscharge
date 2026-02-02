"""
Environment-specific configuration management for Produktionscharge system.
This module provides configuration loading, validation, and environment-specific settings.
"""

import os
from typing import Dict, Any, Optional, Union
from enum import Enum
import secrets
import logging
from pathlib import Path


class Environment(Enum):
    """Environment enumeration"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class Config:
    """Configuration class with environment-specific settings"""
    
    def __init__(self):
        # Basic configuration
        self.app_name: str = os.getenv("APP_NAME", "Produktionscharge System")
        self.app_version: str = os.getenv("APP_VERSION", "1.0.0")
        self.environment: Environment = Environment(os.getenv("ENVIRONMENT", Environment.DEVELOPMENT))
        self.debug: bool = self._get_bool("DEBUG", self.environment == Environment.DEVELOPMENT)
        
        # Database configuration
        self.database_url: str = self._get_database_url()
        self.database_pool_size: int = self._get_int("DATABASE_POOL_SIZE", self.environment == Environment.PRODUCTION and 20 or 10)
        self.database_max_overflow: int = self._get_int("DATABASE_MAX_OVERFLOW", self.environment == Environment.PRODUCTION and 30 or 10)
        self.database_timeout: int = self._get_int("DATABASE_TIMEOUT", 30)
        
        # API configuration
        self.api_host: str = self._get_string("API_HOST", "0.0.0.0")
        self.api_port: int = self._get_int("API_PORT", 8000)
        self.api_workers: int = self._get_int("API_WORKERS", self.environment == Environment.PRODUCTION and 4 or 1)
        self.api_prefix: str = self._get_string("API_PREFIX", "/api/v1")
        self.api_key: str = self._get_string("API_KEY", self._generate_api_key())
        
        # Security configuration
        self.secret_key: str = self._get_secret_key()
        self.jwt_secret_key: str = self._get_jwt_secret_key()
        self.jwt_algorithm: str = self._get_string("JWT_ALGORITHM", "HS256")
        self.jwt_expiration: int = self._get_int("JWT_EXPIRATION", self.environment == Environment.PRODUCTION and 3600 or 7200)
        self.cors_origins: str = self._get_cors_origins()
        self.rate_limiting: bool = self._get_bool("ENABLE_RATE_LIMITING", self.environment == Environment.PRODUCTION)
        self.rate_limit_max_requests: int = self._get_int("RATE_LIMIT_MAX_REQUESTS", self.environment == Environment.PRODUCTION and 100 or 1000)
        self.rate_limit_window: int = self._get_int("RATE_LIMIT_WINDOW", self.environment == Environment.PRODUCTION and 60 or 60)
        
        # Logging configuration
        self.log_level: str = self._get_log_level()
        self.log_file: str = self._get_string("LOG_FILE", f"logs/app_{self.environment.value}.log")
        self.log_max_size: int = self._get_int("LOG_MAX_SIZE", self.environment == Environment.PRODUCTION and 10 * 1024 * 1024 or 50 * 1024 * 1024)
        self.log_rotation: bool = self._get_bool("LOG_ROTATION", self.environment == Environment.PRODUCTION)
        self.log_backup_count: int = self._get_int("LOG_BACKUP_COUNT", self.environment == Environment.PRODUCTION and 5 or 2)
        
        # Feature flags
        self.enable_analytics: bool = self._get_bool("ENABLE_ANALYTICS", True)
        self.enable_websocket: bool = self._get_bool("ENABLE_WEBSOCKET", True)
        self.enable_audit_logging: bool = self._get_bool("ENABLE_AUDIT_LOGGING", self.environment == Environment.PRODUCTION)
        self.enable_metrics: bool = self._get_bool("ENABLE_METRICS", self.environment == Environment.PRODUCTION)
        
        # Performance configuration
        self.cache_ttl: int = self._get_int("CACHE_TTL", self.environment == Environment.PRODUCTION and 300 or 60)
        self.batch_size: int = self._get_int("BATCH_SIZE", self.environment == Environment.PRODUCTION and 1000 or 100)
        self.query_timeout: int = self._get_int("QUERY_TIMEOUT", self.environment == Environment.PRODUCTION and 30 or 10)
        
        # External service configuration
        self.notification_service_url: Optional[str] = self._get_string("NOTIFICATION_SERVICE_URL")
        self.notification_service_key: Optional[str] = self._get_string("NOTIFICATION_SERVICE_KEY")
        self.email_service_url: Optional[str] = self._get_string("EMAIL_SERVICE_URL")
        self.email_service_key: Optional[str] = self._get_string("EMAIL_SERVICE_KEY")
        
        # File storage configuration
        self.file_storage_type: str = self._get_string("FILE_STORAGE_TYPE", "local")  # local, s3, gcs
        self.file_storage_bucket: Optional[str] = self._get_string("FILE_STORAGE_BUCKET")
        self.file_storage_region: Optional[str] = self._get_string("FILE_STORAGE_REGION")
        self.file_storage_endpoint: Optional[str] = self._get_string("FILE_STORAGE_ENDPOINT")
        
        # Monitoring configuration
        self.metrics_port: int = self._get_int("METRICS_PORT", 9090)
        self.health_check_interval: int = self._get_int("HEALTH_CHECK_INTERVAL", self.environment == Environment.PRODUCTION and 30 or 10)
        
        # Backup configuration
        self.backup_enabled: bool = self._get_bool("BACKUP_ENABLED", self.environment == Environment.PRODUCTION)
        self.backup_retention_days: int = self._get_int("BACKUP_RETENTION_DAYS", self.environment == Environment.PRODUCTION and 30 or 7)
        self.backup_schedule: str = self._get_string("BACKUP_SCHEDULE", "daily")
        
        # SSL/TLS configuration
        self.ssl_enabled: bool = self._get_bool("SSL_ENABLED", self.environment == Environment.PRODUCTION)
        self.ssl_cert_file: Optional[str] = self._get_string("SSL_CERT_FILE")
        self.ssl_key_file: Optional[str] = self._get_string("SSL_KEY_FILE")
        
        # Load environment-specific overrides
        self._load_environment_overrides()
        
        # Validate configuration
        self._validate_configuration()
    
    def _get_database_url(self) -> str:
        """Get database URL based on environment"""
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            return database_url
        
        # Environment-specific database URLs
        if self.environment == Environment.DEVELOPMENT:
            return os.getenv("DATABASE_URL_DEV", "sqlite:///produktionscharge_dev.db")
        elif self.environment == Environment.TESTING:
            return os.getenv("DATABASE_URL_TEST", "sqlite:///produktionscharge_test.db")
        elif self.environment == Environment.STAGING:
            return os.getenv("DATABASE_URL_STAGING", "postgresql://staging_user:staging_pass@localhost:5432/produktionscharge_staging")
        elif self.environment == Environment.PRODUCTION:
            return os.getenv("DATABASE_URL_PROD", os.getenv("DATABASE_URL"))
        else:
            return "sqlite:///produktionscharge.db"
    
    def _get_secret_key(self) -> str:
        """Get secret key for development or production"""
        if self.environment in [Environment.DEVELOPMENT, Environment.TESTING]:
            return os.getenv("SECRET_KEY", "dev-secret-key-12345")
        else:
            return self._get_string("SECRET_KEY") or secrets.token_urlsafe(32)
    
    def _get_jwt_secret_key(self) -> str:
        """Get JWT secret key"""
        if self.environment in [Environment.DEVELOPMENT, Environment.TESTING]:
            return os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-key-12345")
        else:
            return os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
    
    def _get_cors_origins(self) -> str:
        """Get CORS origins based on environment"""
        if self.environment == Environment.PRODUCTION:
            return os.getenv("CORS_ORIGINS", "https://app.company.com")
        else:
            return "*"
    
    def _get_log_level(self) -> str:
        """Get log level based on environment"""
        if self.environment == Environment.PRODUCTION:
            return self._get_string("LOG_LEVEL")
        else:
            return os.getenv("LOG_LEVEL", "DEBUG")
    
    def _generate_api_key(self) -> str:
        """Generate API key for development"""
        return secrets.token_urlsafe(32)
    
    def _get_bool(self, key: str, default: bool = False) -> bool:
        """Get boolean value from environment"""
        return str(os.getenv(key, str(default)).lower() in ["true", "1", "yes", "on"]
    
    def _get_int(self, key: str, default: int = 0) -> int:
        """Get integer value from environment"""
        try:
            return int(os.getenv(key, str(default)))
        except ValueError:
            return default
    
    def _get_string(self, key: str, default: str = "") -> str:
        """Get string value from environment"""
        return os.getenv(key, default)
    
    def _load_environment_overrides(self) -> None:
        """Load environment-specific configuration overrides"""
        override_file = f".env.{self.environment.value}"
        if os.path.exists(override_file):
            self._load_env_file(override_file)
    
    def _load_env_file(self, file_path: str) -> None:
        """Load configuration from environment file"""
        try:
            with open(file_path, 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        if len(key) > 0 and len(value) > 0:
                            # Convert string values to appropriate types
                            setattr(self, key.lower(), self._convert_env_value(value))
        except Exception as e:
            logging.error(f"Failed to load environment file {file_path}: {e}")
    
    def _convert_env_value(self, value: str) -> Any:
        """Convert environment string value to appropriate type"""
        value = value.strip()
        
        # Remove quotes if present
        if value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        
        # Convert to boolean
        if value.lower() in ["true", "1", "yes", "on"]:
            return True
        elif value.lower() in ["false", "0", "no", "off"]:
            return False
        
        # Convert to integer
        if value.isdigit():
            return int(value)
        
        # Keep as string
        return value
    
    def _validate_configuration(self) -> None:
        """Validate critical configuration settings"""
        errors = []
        
        # Validate required settings
        if not self.app_name:
            errors.append("APP_NAME is required")
        
        if not self.database_url:
            errors.append("DATABASE_URL is required")
        
        if self.environment == Environment.PRODUCTION:
            if not self.secret_key or len(self.secret_key) < 32:
                errors.append("SECRET_KEY must be at least 32 characters in production")
            
            if not self.jwt_secret_key or len(self.jwt_secret_key) < 32:
                errors.append("JWT_SECRET_KEY must be at least 32 characters in production")
            
            if self.ssl_enabled and (not self.ssl_cert_file or not self.ssl_key_file):
                errors.append("SSL_CERT_FILE and SSL_KEY_FILE must be provided when SSL_ENABLED is true")
        
        # Log configuration validation
        if errors:
            error_msg = f"Configuration validation failed: {', '.join(errors)}"
            logging.error(error_msg)
            raise ValueError(error_msg)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "environment": self.environment.value,
            "debug": self.debug,
            "database_url": self.database_url,
            "database_pool_size": self.database_pool_size,
            "database_max_overflow": self.database_max_overflow,
            "database_timeout": self.database_timeout,
            "api_host": self.api_host,
            "api_port": self.api_port,
            "api_workers": self.api_workers,
            "api_prefix": self.api_prefix,
            "api_key": self.api_key,
            "jwt_secret_key": self.jwt_secret_key,
            "jwt_algorithm": self.jwt_algorithm,
            "jwt_expiration": self.jwt_expiration,
            "cors_origins": self.cors_origins,
            "rate_limiting": self.rate_limiting,
            "rate_limit_max_requests": self.rate_limit_max_requests,
            "rate_limit_window": self.rate_limit_window,
            "log_level": self.log_level,
            "log_file": self.log_file,
            "log_max_size": self.log_max_size,
            "log_rotation": self.log_rotation,
            "log_backup_count": self.log_backup_count,
            "enable_analytics": self.enable_analytics,
            "enable_websocket": self.enable_websocket,
            "enable_audit_logging": self.enable_audit_logging,
            "enable_metrics": self.enable_metrics,
            "cache_ttl": self.cache_ttl,
            "batch_size": self.batch_size,
            "query_timeout": self.query_timeout,
            "notification_service_url": self.notification_service_url,
            "notification_service_key": self.notification_service_key,
            "email_service_url": self.email_service_url,
            "email_service_key": self.email_service_key,
            "file_storage_type": self.file_storage_type,
            "file_storage_bucket": self.file_storage_bucket,
            "file_storage_region": self.file_storage_region,
            "file_storage_endpoint": self.file_storage_endpoint,
            "metrics_port": self.metrics_port,
            "health_check_interval": self.health_check_interval,
            "backup_enabled": self.backup_enabled,
            "backup_retention_days": self.backup_retention_days,
            "backup_schedule": self.backup_schedule,
            "ssl_enabled": self.ssl_enabled,
            "ssl_cert_file": self.ssl_cert_file,
            "ssl_key_file": self.ssl_key_file,
        }
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration"""
        return {
            "url": self.database_url,
            "pool_size": self.database_pool_size,
            "max_overflow": self.database_max_overflow,
            "timeout": self.database_timeout,
            "echo": self.environment == Environment.DEVELOPMENT
        }
    
    def get_cache_config(self) -> Dict[str, Any]:
        """Get cache configuration"""
        return {
            "ttl": self.cache_ttl,
            "backend": "simple",  # Could be redis, memcached in production
            "redis_url": os.getenv("REDIS_URL"),
            "memcached_url": os.getenv("MEMCACHED_URL"),
        }
    
    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration"""
        return {
            "secret_key": self.secret_key,
            "jwt_secret_key": self.jwt_secret_key,
            "jwt_algorithm": self.jwt_algorithm,
            "jwt_expiration": self.jwt_expiration,
            "cors_origins": self.cors_origins,
            "rate_limiting": self.rate_limiting,
            "rate_limit_max_requests": self.rate_limit_max_requests,
            "rate_limit_window": self.rate_limit_window,
            "ssl_enabled": self.ssl_enabled,
            "ssl_cert_file": self.ssl_cert_file,
            "ssl_key_file": self.ssl_key_file,
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration"""
        return {
            "level": self.log_level,
            "file": self.log_file,
            "max_size": self.log_max_size,
            "rotation": self.log_rotation,
            "backup_count": self.log_backup_count,
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        }
    
    def get_monitoring_config(self) -> Dict[str, Any]:
        """Get monitoring configuration"""
        return {
            "enabled": self.enable_metrics,
            "port": self.metrics_port,
            "health_check_interval": self.health_check_interval,
            "alerts_webhook_url": os.getenv("ALERTS_WEBHOOK_URL"),
        }
    
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment == Environment.PRODUCTION
    
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.environment == Environment.DEVELOPMENT


# Global configuration instance
config = Config()