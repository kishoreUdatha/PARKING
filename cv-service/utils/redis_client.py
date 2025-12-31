"""
Redis client for pub/sub communication
"""

import json
import redis.asyncio as redis
from loguru import logger
from typing import Any, Dict


class RedisClient:
    """Async Redis client for pub/sub"""

    def __init__(self, redis_url: str):
        """
        Initialize Redis client

        Args:
            redis_url: Redis connection URL
        """
        self.redis_url = redis_url
        self.client = None
        self.pubsub = None

    async def connect(self):
        """Connect to Redis"""
        try:
            self.client = redis.from_url(self.redis_url, decode_responses=True)
            await self.client.ping()
            logger.info("Redis client connected successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    async def disconnect(self):
        """Disconnect from Redis"""
        if self.client:
            await self.client.close()
            logger.info("Redis client disconnected")

    async def publish(self, channel: str, message: Dict[str, Any]):
        """
        Publish message to a channel

        Args:
            channel: Channel name
            message: Message data as dict
        """
        try:
            message_str = json.dumps(message)
            await self.client.publish(channel, message_str)
            logger.debug(f"Published to {channel}: {message_str[:100]}")
        except Exception as e:
            logger.error(f"Error publishing to {channel}: {e}")

    async def subscribe(self, *channels):
        """Subscribe to channels"""
        try:
            self.pubsub = self.client.pubsub()
            await self.pubsub.subscribe(*channels)
            logger.info(f"Subscribed to channels: {channels}")
        except Exception as e:
            logger.error(f"Error subscribing to channels: {e}")

    async def get_message(self):
        """Get message from subscribed channels"""
        if self.pubsub:
            return await self.pubsub.get_message(ignore_subscribe_messages=True)
        return None
