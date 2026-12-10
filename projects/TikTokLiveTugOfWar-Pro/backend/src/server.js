// [NEW] backend/src/server.js
const express = require('express');
const http = require('http');
const { Server } = require('socket.io');
const cors = require('cors');
const redis = require('./services/redis_client');
const { BattlePhysicsEngine } = require('../dist/BattlePhysicsEngine');
const TikTokListener = require('./services/tiktok_listener');

const app = express();
app.use(cors());
app.use(express.json());

const server = http.createServer(app);
const io = new Server(server, {
    cors: {
        origin: '*',
        methods: ['GET', 'POST']
    }
});

const PORT = process.env.PORT || 3001;
const activeRooms = new Map();

app.get('/health', (req, res) => {
    res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

app.post('/room/start', async (req, res) => {
    const { roomId, tiktokUsername } = req.body;
    if (!roomId || !tiktokUsername) {
        return res.status(400).json({ error: 'roomId and tiktokUsername are required' });
    }

    if (activeRooms.has(roomId)) {
        return res.json({ message: 'Room already active', roomId });
    }

    const physicsEngine = new BattlePhysicsEngine();
    const tiktokListener = new TikTokListener(tiktokUsername);
    await tiktokListener.start(io, roomId);

    // 60Hz game loop tick
    const tickInterval = setInterval(async () => {
        const leftForces = await redis.lrange(`room:${roomId}:forces:left`, 0, -1);
        await redis.del(`room:${roomId}:forces:left`);
        const rightForces = await redis.lrange(`room:${roomId}:forces:right`, 0, -1);
        await redis.del(`room:${roomId}:forces:right`);

        const totalLeftForce = leftForces.reduce((sum, val) => sum + parseFloat(val), 0);
        const totalRightForce = rightForces.reduce((sum, val) => sum + parseFloat(val), 0);

        const state = physicsEngine.update(totalLeftForce, totalRightForce, 1 / 60);

        io.to(roomId).emit('game_tick', {
            position: state.position,
            velocity: state.velocity,
            maxDistance: 40000,
            leftForce: totalLeftForce,
            rightForce: totalRightForce
        });

        if (state.position <= 0) {
            io.to(roomId).emit('match_win', { winner: 'left' });
            physicsEngine.reset();
        } else if (state.position >= 40000) {
            io.to(roomId).emit('match_win', { winner: 'right' });
            physicsEngine.reset();
        }
    }, 1000 / 60);

    activeRooms.set(roomId, { physicsEngine, tiktokListener, tickInterval });

    res.json({ message: 'Room started successfully', roomId, tiktokUsername });
});

io.on('connection', (socket) => {
    console.info(`Client connected: ${socket.id}`);

    socket.on('join_room', (roomId) => {
        socket.join(roomId);
        console.info(`Socket ${socket.id} joined room ${roomId}`);
    });

    // Test gift simulation event for admin/testing
    socket.on('test_gift', async (data) => {
        const { roomId, user, giftName, diamondCount, repeatCount, team } = data;
        const points = diamondCount * (repeatCount || 1);
        const currentScore = await redis.hincrby(`room:${roomId}:scores`, team, points);
        await redis.rpush(`room:${roomId}:forces:${team}`, points * 10);

        io.to(roomId).emit('gift_event', {
            user: user || 'SimulationUser',
            giftName: giftName || 'Rose',
            diamondCount,
            repeatCount: repeatCount || 1,
            totalPoints: points,
            team,
            newTeamScore: currentScore,
            triggerExplosion: diamondCount >= 100
        });
        console.info(`[TEST GIFT] Room ${roomId} | Team ${team} | ${giftName} x${repeatCount} (+${points} pts)`);
    });

    socket.on('disconnect', () => {
        console.info(`Client disconnected: ${socket.id}`);
    });
});

server.listen(PORT, () => {
    console.info(`TikTokLiveTugOfWar-Pro backend running successfully on port ${PORT}`);
});
