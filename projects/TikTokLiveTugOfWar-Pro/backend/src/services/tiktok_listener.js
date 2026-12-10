// [NEW] backend/src/services/tiktok_listener.js
const { WebcastPushConnection } = require('tiktok-live-connector');
const redis = require('./redis_client');

class TikTokListener {
    constructor(tiktokUsername) {
        this.tiktokUsername = tiktokUsername;
        this.tiktokLiveConnection = new WebcastPushConnection(tiktokUsername);
    }

    async start(io, roomId) {
        try {
            const state = await this.tiktokLiveConnection.connect();
            console.info(`Connected to TikTok Live roomId: ${state.roomId} for user @${this.tiktokUsername}`);

            this.tiktokLiveConnection.on('chat', (data) => {
                io.to(roomId).emit('chat_event', {
                    user: data.uniqueId,
                    comment: data.comment,
                    avatar: data.profilePictureUrl
                });
            });

            this.tiktokLiveConnection.on('gift', async (data) => {
                if (data.giftType === 1 && !data.repeatEnd) {
                    return;
                }
                const points = data.diamondCount * data.repeatCount;
                const team = data.userId % 2 === 0 ? 'left' : 'right';

                const currentScore = await redis.hincrby(`room:${roomId}:scores`, team, points);
                await redis.rpush(`room:${roomId}:forces:${team}`, points * 10);

                io.to(roomId).emit('gift_event', {
                    user: data.uniqueId,
                    giftName: data.giftName,
                    diamondCount: data.diamondCount,
                    repeatCount: data.repeatCount,
                    totalPoints: points,
                    team: team,
                    newTeamScore: currentScore,
                    triggerExplosion: data.diamondCount >= 100
                });
            });
        } catch (error) {
            console.warn('TikTok Live connection note: Running in simulation mode (or failed to connect to live stream):', error.message);
        }
    }

    async stop() {
        if (this.tiktokLiveConnection) {
            await this.tiktokLiveConnection.disconnect();
        }
    }
}

module.exports = TikTokListener;
