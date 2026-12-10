// [NEW] backend/src/services/redis_client.js
const Redis = require('ioredis');

class RedisClientWrapper {
    constructor() {
        this.client = new Redis(process.env.REDIS_URL || 'redis://localhost:6379', {
            maxRetriesPerRequest: 1,
            retryStrategy: () => null
        });
        this.memoryStore = new Map();
        this.isRedisConnected = false;
        this.loggedError = false;

        this.client.on('connect', () => {
            this.isRedisConnected = true;
            console.info('Connected to Redis successfully');
        });

        this.client.on('error', (err) => {
            if (!this.loggedError) {
                console.warn('Redis connection failed, falling back to in-memory store for development:', err.message);
                this.loggedError = true;
            }
            this.isRedisConnected = false;
        });
    }

    async hincrby(key, field, increment) {
        if (this.isRedisConnected) {
            try { return await this.client.hincrby(key, field, increment); } catch (e) {}
        }
        let hash = this.memoryStore.get(key) || {};
        hash[field] = (hash[field] || 0) + increment;
        this.memoryStore.set(key, hash);
        return hash[field];
    }

    async rpush(key, value) {
        if (this.isRedisConnected) {
            try { return await this.client.rpush(key, value); } catch (e) {}
        }
        let list = this.memoryStore.get(key) || [];
        list.push(value);
        this.memoryStore.set(key, list);
        return list.length;
    }

    async lrange(key, start, stop) {
        if (this.isRedisConnected) {
            try { return await this.client.lrange(key, start, stop); } catch (e) {}
        }
        let list = this.memoryStore.get(key) || [];
        return list;
    }

    async del(key) {
        if (this.isRedisConnected) {
            try { return await this.client.del(key); } catch (e) {}
        }
        return this.memoryStore.delete(key);
    }
}

module.exports = new RedisClientWrapper();
