import Redis from 'ioredis';
import logger from '../utils/logger.js';

// Create Redis client
const redis = new Redis(process.env.REDIS_URL || 'redis://localhost:6379', {
  maxRetriesPerRequest: 3,
  retryStrategy(times) {
    const delay = Math.min(times * 50, 2000);
    return delay;
  },
  reconnectOnError(err) {
    const targetError = 'READONLY';
    if (err.message.includes(targetError)) {
      // Only reconnect when the error contains "READONLY"
      return true;
    }
    return false;
  }
});

// Redis event handlers
redis.on('connect', () => {
  logger.info('Redis client connected');
});

redis.on('ready', () => {
  logger.info('Redis client ready to use');
});

redis.on('error', (err) => {
  logger.error(`Redis error: ${err.message}`);
});

redis.on('close', () => {
  logger.warn('Redis connection closed');
});

redis.on('reconnecting', () => {
  logger.info('Redis client reconnecting...');
});

// Create Redis Pub/Sub clients
export const redisPub = redis.duplicate();
export const redisSub = redis.duplicate();

// Cache helper functions
export const cacheHelpers = {
  // Get cached data
  async get(key) {
    try {
      const data = await redis.get(key);
      return data ? JSON.parse(data) : null;
    } catch (error) {
      logger.error(`Redis GET error for key ${key}: ${error.message}`);
      return null;
    }
  },

  // Set cached data with optional expiration (in seconds)
  async set(key, value, expirationSeconds = 3600) {
    try {
      const stringValue = JSON.stringify(value);
      if (expirationSeconds) {
        await redis.setex(key, expirationSeconds, stringValue);
      } else {
        await redis.set(key, stringValue);
      }
      return true;
    } catch (error) {
      logger.error(`Redis SET error for key ${key}: ${error.message}`);
      return false;
    }
  },

  // Delete cached data
  async delete(key) {
    try {
      await redis.del(key);
      return true;
    } catch (error) {
      logger.error(`Redis DELETE error for key ${key}: ${error.message}`);
      return false;
    }
  },

  // Delete multiple keys by pattern
  async deletePattern(pattern) {
    try {
      const keys = await redis.keys(pattern);
      if (keys.length > 0) {
        await redis.del(...keys);
      }
      return keys.length;
    } catch (error) {
      logger.error(`Redis DELETE PATTERN error for ${pattern}: ${error.message}`);
      return 0;
    }
  },

  // Increment value
  async increment(key) {
    try {
      return await redis.incr(key);
    } catch (error) {
      logger.error(`Redis INCREMENT error for key ${key}: ${error.message}`);
      return null;
    }
  },

  // Check if key exists
  async exists(key) {
    try {
      return await redis.exists(key) === 1;
    } catch (error) {
      logger.error(`Redis EXISTS error for key ${key}: ${error.message}`);
      return false;
    }
  },

  // Set expiration time for a key
  async expire(key, seconds) {
    try {
      return await redis.expire(key, seconds);
    } catch (error) {
      logger.error(`Redis EXPIRE error for key ${key}: ${error.message}`);
      return false;
    }
  }
};

// Graceful shutdown
process.on('SIGINT', async () => {
  await redis.quit();
  await redisPub.quit();
  await redisSub.quit();
  logger.info('Redis connections closed');
});

export default redis;
