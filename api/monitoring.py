"""
Comprehensive Monitoring and Health Check System

Features:
- Real-time metrics collection
- Health monitoring for all components
- Performance tracking
- Alert generation
- System diagnostics
"""

import asyncio
import time
import logging
import psutil
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class MetricsCollector:
    """Collects and manages API performance metrics"""

    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.start_time = time.time()

        # Request metrics
        self.request_counts = defaultdict(int)
        self.response_times = defaultdict(deque)
        self.error_counts = defaultdict(int)
        self.status_codes = defaultdict(int)

        # System metrics
        self.system_metrics = deque(maxlen=max_history)

        # Cache metrics
        self.cache_hits = 0
        self.cache_misses = 0

        # Agent metrics
        self.agent_usage = defaultdict(int)

        # Background task for system metrics collection
        self._metrics_task = None
        self._collecting = False

    async def start_collection(self):
        """Start background metrics collection"""
        if not self._collecting:
            self._collecting = True
            self._metrics_task = asyncio.create_task(self._collect_system_metrics())
            logger.info("Metrics collection started")

    async def stop_collection(self):
        """Stop background metrics collection"""
        if self._collecting:
            self._collecting = False
            if self._metrics_task:
                self._metrics_task.cancel()
                try:
                    await self._metrics_task
                except asyncio.CancelledError:
                    pass
            logger.info("Metrics collection stopped")

    async def _collect_system_metrics(self):
        """Collect system metrics periodically"""
        while self._collecting:
            try:
                # Collect system metrics
                cpu_percent = psutil.cpu_percent(interval=1)
                memory = psutil.virtual_memory()
                disk = psutil.disk_usage("/")

                # Network stats
                network = psutil.net_io_counters()

                metric = {
                    "timestamp": time.time(),
                    "cpu_percent": cpu_percent,
                    "memory_percent": memory.percent,
                    "memory_used": memory.used,
                    "memory_available": memory.available,
                    "disk_percent": disk.percent,
                    "disk_used": disk.used,
                    "disk_free": disk.free,
                    "network_bytes_sent": network.bytes_sent,
                    "network_bytes_recv": network.bytes_recv,
                }

                self.system_metrics.append(metric)

                # Sleep for 30 seconds before next collection
                await asyncio.sleep(30)

            except Exception as e:
                logger.error(f"Error collecting system metrics: {str(e)}")
                await asyncio.sleep(30)

    async def record_request(
        self, endpoint: str, response_time: float, status: str, status_code: int = 200
    ):
        """Record request metrics"""
        try:
            self.request_counts[endpoint] += 1

            # Keep response times in a deque with max length
            if len(self.response_times[endpoint]) >= self.max_history:
                self.response_times[endpoint].popleft()
            self.response_times[endpoint].append(response_time)

            # Record status
            if status == "error" or status_code >= 400:
                self.error_counts[endpoint] += 1

            self.status_codes[status_code] += 1

        except Exception as e:
            logger.error(f"Error recording request metrics: {str(e)}")

    async def record_cache_hit(self):
        """Record cache hit"""
        self.cache_hits += 1

    async def record_cache_miss(self):
        """Record cache miss"""
        self.cache_misses += 1

    async def record_agent_usage(self, agent_name: str):
        """Record agent usage"""
        self.agent_usage[agent_name] += 1

    async def get_metrics(self) -> Dict[str, Any]:
        """Get comprehensive metrics"""
        try:
            current_time = time.time()
            uptime = current_time - self.start_time

            # Calculate total requests
            total_requests = sum(self.request_counts.values())
            total_errors = sum(self.error_counts.values())

            # Calculate error rate
            error_rate = (
                (total_errors / total_requests * 100) if total_requests > 0 else 0
            )

            # Calculate average response times
            avg_response_times = {}
            for endpoint, times in self.response_times.items():
                if times:
                    avg_response_times[endpoint] = sum(times) / len(times)
                else:
                    avg_response_times[endpoint] = 0

            # Overall average response time
            all_times = []
            for times in self.response_times.values():
                all_times.extend(times)

            overall_avg_response_time = (
                sum(all_times) / len(all_times) if all_times else 0
            )

            # Cache hit rate
            total_cache_requests = self.cache_hits + self.cache_misses
            cache_hit_rate = (
                (self.cache_hits / total_cache_requests * 100)
                if total_cache_requests > 0
                else 0
            )

            # Get latest system metrics
            latest_system = self.system_metrics[-1] if self.system_metrics else {}

            return {
                "uptime_seconds": uptime,
                "total_requests": total_requests,
                "requests_per_endpoint": dict(self.request_counts),
                "error_counts": dict(self.error_counts),
                "error_rate": round(error_rate, 2),
                "avg_response_time": round(overall_avg_response_time, 3),
                "avg_response_times_by_endpoint": {
                    k: round(v, 3) for k, v in avg_response_times.items()
                },
                "status_codes": dict(self.status_codes),
                "cache_hits": self.cache_hits,
                "cache_misses": self.cache_misses,
                "cache_hit_rate": round(cache_hit_rate, 2),
                "agent_usage": dict(self.agent_usage),
                "system_metrics": latest_system,
                "requests_per_minute": self._calculate_requests_per_minute(),
            }

        except Exception as e:
            logger.error(f"Error getting metrics: {str(e)}")
            return {"error": str(e)}

    def _calculate_requests_per_minute(self) -> float:
        """Calculate requests per minute over the last minute"""
        try:
            current_time = time.time()
            one_minute_ago = current_time - 60

            # This is a simplified calculation
            # In production, you'd want to track timestamps for each request
            total_requests = sum(self.request_counts.values())
            uptime_minutes = (current_time - self.start_time) / 60

            return (
                round(total_requests / uptime_minutes, 2) if uptime_minutes > 0 else 0
            )

        except Exception as e:
            logger.error(f"Error calculating requests per minute: {str(e)}")
            return 0

    async def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary for quick checks"""
        try:
            metrics = await self.get_metrics()

            # Determine health status based on metrics
            health_status = "healthy"
            issues = []

            # Check error rate
            if metrics.get("error_rate", 0) > 5:
                health_status = "degraded"
                issues.append(f"High error rate: {metrics['error_rate']}%")

            # Check response time
            if metrics.get("avg_response_time", 0) > 2.0:
                health_status = "degraded"
                issues.append(f"Slow response time: {metrics['avg_response_time']}s")

            # Check system resources
            system_metrics = metrics.get("system_metrics", {})
            if system_metrics.get("cpu_percent", 0) > 80:
                health_status = "degraded"
                issues.append(f"High CPU usage: {system_metrics['cpu_percent']}%")

            if system_metrics.get("memory_percent", 0) > 85:
                health_status = "degraded"
                issues.append(f"High memory usage: {system_metrics['memory_percent']}%")

            return {
                "status": health_status,
                "issues": issues,
                "uptime": metrics.get("uptime_seconds", 0),
                "total_requests": metrics.get("total_requests", 0),
                "error_rate": metrics.get("error_rate", 0),
                "avg_response_time": metrics.get("avg_response_time", 0),
            }

        except Exception as e:
            logger.error(f"Error getting health summary: {str(e)}")
            return {
                "status": "error",
                "issues": [str(e)],
                "uptime": 0,
                "total_requests": 0,
                "error_rate": 0,
                "avg_response_time": 0,
            }


class HealthChecker:
    """Comprehensive health checker for all system components"""

    def __init__(self, db_manager=None, cache_manager=None, agent_manager=None):
        self.db_manager = db_manager
        self.cache_manager = cache_manager
        self.agent_manager = agent_manager
        self.start_time = time.time()

        # Health check history
        self.health_history = deque(maxlen=100)

    async def check_database_health(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            if not self.db_manager:
                return {
                    "status": "error",
                    "message": "Database manager not available",
                    "connected": False,
                }

            health_result = await self.db_manager.health_check()

            return {
                "status": "healthy" if health_result.get("connected") else "error",
                "connected": health_result.get("connected", False),
                "response_time": health_result.get("response_time"),
                "pool_stats": health_result.get("pool_stats"),
                "error": health_result.get("error"),
            }

        except Exception as e:
            logger.error(f"Database health check error: {str(e)}")
            return {"status": "error", "connected": False, "error": str(e)}

    async def check_cache_health(self) -> Dict[str, Any]:
        """Check cache health"""
        try:
            if not self.cache_manager:
                return {
                    "status": "error",
                    "message": "Cache manager not available",
                    "connected": False,
                }

            health_result = await self.cache_manager.health_check()

            return {
                "status": "healthy" if health_result.get("connected") else "error",
                "connected": health_result.get("connected", False),
                "response_time": health_result.get("response_time"),
                "redis_version": health_result.get("redis_version"),
                "memory_usage": health_result.get("used_memory"),
                "error": health_result.get("error"),
            }

        except Exception as e:
            logger.error(f"Cache health check error: {str(e)}")
            return {"status": "error", "connected": False, "error": str(e)}

    async def check_agents_health(self) -> Dict[str, Any]:
        """Check agents health"""
        try:
            if not self.agent_manager:
                return {
                    "status": "error",
                    "message": "Agent manager not available",
                    "agents": {},
                }

            # Get agent statistics
            agent_stats = await self.agent_manager.get_stats()

            agents_status = {}
            overall_status = "healthy"

            # Check database agent
            db_agent_stats = agent_stats.get("database_agent", {})
            if (
                db_agent_stats.get("errors", 0)
                > db_agent_stats.get("queries_processed", 1) * 0.1
            ):
                agents_status["database_agent"] = "degraded"
                overall_status = "degraded"
            else:
                agents_status["database_agent"] = "healthy"

            # Check RAG agent
            rag_agent_stats = agent_stats.get("rag_agent", {})
            if (
                rag_agent_stats.get("errors", 0)
                > rag_agent_stats.get("queries_processed", 1) * 0.1
            ):
                agents_status["rag_agent"] = "degraded"
                overall_status = "degraded"
            else:
                agents_status["rag_agent"] = "healthy"

            return {
                "status": overall_status,
                "agents": agents_status,
                "stats": agent_stats,
            }

        except Exception as e:
            logger.error(f"Agents health check error: {str(e)}")
            return {"status": "error", "agents": {}, "error": str(e)}

    async def check_system_resources(self) -> Dict[str, Any]:
        """Check system resource health"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)

            # Memory usage
            memory = psutil.virtual_memory()

            # Disk usage
            disk = psutil.disk_usage("/")

            # Determine status
            status = "healthy"
            warnings = []

            if cpu_percent > 80:
                status = "degraded"
                warnings.append(f"High CPU usage: {cpu_percent}%")

            if memory.percent > 85:
                status = "degraded"
                warnings.append(f"High memory usage: {memory.percent}%")

            if disk.percent > 90:
                status = "degraded"
                warnings.append(f"Low disk space: {disk.percent}% used")

            return {
                "status": status,
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": round(memory.available / (1024**3), 2),
                "disk_percent": disk.percent,
                "disk_free_gb": round(disk.free / (1024**3), 2),
                "warnings": warnings,
            }

        except Exception as e:
            logger.error(f"System resources health check error: {str(e)}")
            return {"status": "error", "error": str(e)}

    async def get_full_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        try:
            # Run all health checks concurrently
            db_health, cache_health, agents_health, system_health = (
                await asyncio.gather(
                    self.check_database_health(),
                    self.check_cache_health(),
                    self.check_agents_health(),
                    self.check_system_resources(),
                    return_exceptions=True,
                )
            )

            # Handle any exceptions
            if isinstance(db_health, Exception):
                db_health = {"status": "error", "error": str(db_health)}
            if isinstance(cache_health, Exception):
                cache_health = {"status": "error", "error": str(cache_health)}
            if isinstance(agents_health, Exception):
                agents_health = {"status": "error", "error": str(agents_health)}
            if isinstance(system_health, Exception):
                system_health = {"status": "error", "error": str(system_health)}

            # Determine overall status
            statuses = [
                db_health.get("status", "error"),
                cache_health.get("status", "error"),
                agents_health.get("status", "error"),
                system_health.get("status", "error"),
            ]

            if "error" in statuses:
                overall_status = "error"
            elif "degraded" in statuses:
                overall_status = "degraded"
            else:
                overall_status = "operational"

            # Get vector store status (simplified)
            vector_store_status = {
                "documents_loaded": (
                    getattr(self.agent_manager.rag_agent, "document_chunks", [])
                    if self.agent_manager
                    else []
                ),
                "chunks_created": (
                    len(getattr(self.agent_manager.rag_agent, "document_chunks", []))
                    if self.agent_manager
                    else 0
                ),
                "vector_store_ready": (
                    bool(getattr(self.agent_manager.rag_agent, "vector_store", None))
                    if self.agent_manager
                    else False
                ),
            }

            # Build comprehensive status
            full_status = {
                "status": overall_status,
                "timestamp": time.time(),
                "uptime": time.time() - self.start_time,
                "version": "2.0.0",
                "database": db_health,
                "cache": cache_health,
                "agents": {
                    "supervisor": agents_health.get("status", "error"),
                    "database_agent": agents_health.get("agents", {}).get(
                        "database_agent", "error"
                    ),
                    "rag_agent": agents_health.get("agents", {}).get(
                        "rag_agent", "error"
                    ),
                },
                "system": system_health,
                "vector_store": vector_store_status,
            }

            # Store in history
            self.health_history.append(
                {
                    "timestamp": time.time(),
                    "status": overall_status,
                    "details": full_status,
                }
            )

            return full_status

        except Exception as e:
            logger.error(f"Full status check error: {str(e)}")
            return {"status": "error", "timestamp": time.time(), "error": str(e)}

    async def get_health_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent health check history"""
        try:
            return list(self.health_history)[-limit:]
        except Exception as e:
            logger.error(f"Error getting health history: {str(e)}")
            return []

    async def is_healthy(self) -> bool:
        """Quick health check - returns True if system is operational"""
        try:
            status = await self.get_full_status()
            return status.get("status") in ["operational", "degraded"]
        except Exception as e:
            logger.error(f"Quick health check error: {str(e)}")
            return False


class AlertManager:
    """Manages alerts based on system metrics and health"""

    def __init__(
        self, metrics_collector: MetricsCollector, health_checker: HealthChecker
    ):
        self.metrics_collector = metrics_collector
        self.health_checker = health_checker
        self.alerts = deque(maxlen=100)
        self.alert_thresholds = {
            "error_rate": 5.0,  # %
            "response_time": 2.0,  # seconds
            "cpu_usage": 80.0,  # %
            "memory_usage": 85.0,  # %
            "disk_usage": 90.0,  # %
        }

        self._alerting_task = None
        self._alerting = False

    async def start_alerting(self):
        """Start background alerting"""
        if not self._alerting:
            self._alerting = True
            self._alerting_task = asyncio.create_task(self._check_alerts())
            logger.info("Alert monitoring started")

    async def stop_alerting(self):
        """Stop background alerting"""
        if self._alerting:
            self._alerting = False
            if self._alerting_task:
                self._alerting_task.cancel()
                try:
                    await self._alerting_task
                except asyncio.CancelledError:
                    pass
            logger.info("Alert monitoring stopped")

    async def _check_alerts(self):
        """Check for alert conditions periodically"""
        while self._alerting:
            try:
                # Get current metrics and health
                metrics = await self.metrics_collector.get_metrics()
                health = await self.health_checker.get_full_status()

                # Check for alert conditions
                await self._check_error_rate(metrics)
                await self._check_response_time(metrics)
                await self._check_system_resources(health)
                await self._check_component_health(health)

                # Sleep for 60 seconds before next check
                await asyncio.sleep(60)

            except Exception as e:
                logger.error(f"Error checking alerts: {str(e)}")
                await asyncio.sleep(60)

    async def _check_error_rate(self, metrics: Dict[str, Any]):
        """Check error rate threshold"""
        error_rate = metrics.get("error_rate", 0)
        if error_rate > self.alert_thresholds["error_rate"]:
            await self._create_alert(
                "high_error_rate", f"High error rate detected: {error_rate}%", "warning"
            )

    async def _check_response_time(self, metrics: Dict[str, Any]):
        """Check response time threshold"""
        avg_response_time = metrics.get("avg_response_time", 0)
        if avg_response_time > self.alert_thresholds["response_time"]:
            await self._create_alert(
                "slow_response_time",
                f"Slow response time detected: {avg_response_time}s",
                "warning",
            )

    async def _check_system_resources(self, health: Dict[str, Any]):
        """Check system resource thresholds"""
        system = health.get("system", {})

        # CPU usage
        cpu_percent = system.get("cpu_percent", 0)
        if cpu_percent > self.alert_thresholds["cpu_usage"]:
            await self._create_alert(
                "high_cpu_usage", f"High CPU usage: {cpu_percent}%", "warning"
            )

        # Memory usage
        memory_percent = system.get("memory_percent", 0)
        if memory_percent > self.alert_thresholds["memory_usage"]:
            await self._create_alert(
                "high_memory_usage", f"High memory usage: {memory_percent}%", "warning"
            )

        # Disk usage
        disk_percent = system.get("disk_percent", 0)
        if disk_percent > self.alert_thresholds["disk_usage"]:
            await self._create_alert(
                "high_disk_usage", f"High disk usage: {disk_percent}%", "critical"
            )

    async def _check_component_health(self, health: Dict[str, Any]):
        """Check component health status"""
        # Database health
        if health.get("database", {}).get("status") == "error":
            await self._create_alert(
                "database_error", "Database connection error", "critical"
            )

        # Cache health
        if health.get("cache", {}).get("status") == "error":
            await self._create_alert("cache_error", "Cache connection error", "warning")

        # Agent health
        agents = health.get("agents", {})
        for agent_name, status in agents.items():
            if status == "error":
                await self._create_alert(
                    f"{agent_name}_error",
                    f"{agent_name} is not functioning properly",
                    "warning",
                )

    async def _create_alert(self, alert_type: str, message: str, severity: str):
        """Create a new alert"""
        try:
            # Check if similar alert already exists recently
            recent_alerts = [
                a
                for a in self.alerts
                if a["type"] == alert_type and time.time() - a["timestamp"] < 300
            ]  # 5 minutes

            if recent_alerts:
                return  # Don't duplicate recent alerts

            alert = {
                "id": f"{alert_type}_{int(time.time())}",
                "type": alert_type,
                "message": message,
                "severity": severity,
                "timestamp": time.time(),
                "resolved": False,
            }

            self.alerts.append(alert)
            logger.warning(f"Alert created: {message} (severity: {severity})")

        except Exception as e:
            logger.error(f"Error creating alert: {str(e)}")

    async def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get all active (unresolved) alerts"""
        return [alert for alert in self.alerts if not alert.get("resolved", False)]

    async def get_all_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all alerts"""
        return list(self.alerts)[-limit:]

    async def resolve_alert(self, alert_id: str) -> bool:
        """Resolve an alert"""
        try:
            for alert in self.alerts:
                if alert["id"] == alert_id:
                    alert["resolved"] = True
                    alert["resolved_at"] = time.time()
                    return True
            return False
        except Exception as e:
            logger.error(f"Error resolving alert: {str(e)}")
            return False
