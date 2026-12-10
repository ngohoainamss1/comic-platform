const express = require('express');
const http = require('http');
const WebSocket = require('ws');
const fs = require('fs');
const path = require('path');
const { WebcastPushConnection } = require('tiktok-live-connector');

const app = express();
const server = http.createServer(app);
const wss = new WebSocket.Server({ server });

app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

const CONFIG_PATH = path.join(__dirname, 'config.json');
const STATE_PATH = path.join(__dirname, 'data/state.json');

let config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
let state = JSON.parse(fs.readFileSync(STATE_PATH, 'utf8'));

let tiktokConnection = null;
let userTeamMap = {};
let giftProgressMap = {};

function saveState() {
    try {
        fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2));
    } catch (err) {
        console.error('Error saving state:', err);
    }
}

function broadcast(data) {
    const payload = JSON.stringify(data);
    wss.clients.forEach(client => {
        if (client.readyState === WebSocket.OPEN) {
            client.send(payload);
        }
    });
}

function addPoints(team, points, user, avatarUrl) {
    if (team === 'CR7') {
        state.cr7Score += points;
    } else if (team === 'LM10') {
        state.lm10Score += points;
    }

    const target = state.targetScore || config.targetScore || 500;
    let roundWinner = null;

    if (state.cr7Score >= target) {
        roundWinner = 'CR7';
        state.cr7Wins += 1;
    } else if (state.lm10Score >= target) {
        roundWinner = 'LM10';
        state.lm10Wins += 1;
    }

    saveState();

    broadcast({
        type: 'SPAWN_TILES',
        team: team,
        points: points,
        user: user || 'Anonymous',
        avatarUrl: avatarUrl || 'https://p16-sign-useast2a.tiktokcdn.com/tos-useast2a-avt-0068-giso/9309195b0579e0f6120894e6378c9472~c5_100x100.jpeg',
        cr7Score: state.cr7Score,
        lm10Score: state.lm10Score,
        cr7Wins: state.cr7Wins,
        lm10Wins: state.lm10Wins
    });

    if (roundWinner) {
        broadcast({
            type: 'ROUND_WIN',
            winner: roundWinner,
            cr7Wins: state.cr7Wins,
            lm10Wins: state.lm10Wins
        });

        setTimeout(() => {
            state.cr7Score = 0;
            state.lm10Score = 0;
            saveState();
            broadcast({
                type: 'ROUND_RESET',
                cr7Score: state.cr7Score,
                lm10Score: state.lm10Score
            });
        }, 4000);
    }
}

app.get('/api/state', (req, res) => {
    res.json({ ...state, connected: tiktokConnection !== null });
});

app.get('/api/config', (req, res) => {
    res.json(config);
});

app.post('/api/config', (req, res) => {
    const newConfig = req.body;
    if (newConfig) {
        config = { ...config, ...newConfig };
        try {
            fs.writeFileSync(CONFIG_PATH, JSON.stringify(config, null, 2));
            broadcast({ type: 'CONFIG_UPDATE', config });
            res.json({ success: true, config });
        } catch (e) {
            res.status(500).json({ success: false, message: e.message });
        }
    } else {
        res.status(400).json({ success: false, message: 'Invalid config' });
    }
});

app.post('/api/player-action', (req, res) => {
    const { team, points, user, avatarUrl } = req.body;
    if (!team || !points) {
        return res.status(400).json({ success: false, message: 'Invalid action parameters' });
    }
    const nickname = user || 'Viewer';
    const avatar = avatarUrl || 'https://p16-sign-useast2a.tiktokcdn.com/tos-useast2a-avt-0068-giso/9309195b0579e0f6120894e6378c9472~c5_100x100.jpeg';

    // Broadcast chat bubble as well
    broadcast({
        type: 'CHAT_MESSAGE',
        user: nickname,
        comment: `tặng đội ${team} (+${points})`,
        avatarUrl: avatar
    });

    addPoints(team, points, nickname, avatar);
    res.json({ success: true });
});

app.post('/api/connect', (req, res) => {
    const { username } = req.body;
    if (!username) {
        return res.status(400).json({ success: false, message: 'Username is required' });
    }

    if (tiktokConnection) {
        try {
            tiktokConnection.disconnect();
        } catch (e) {}
        tiktokConnection = null;
    }

    state.connectedUser = username;
    saveState();

    tiktokConnection = new WebcastPushConnection(username);

    tiktokConnection.connect().then(stateInfo => {
        console.log(`Connected to TikTok Live @${username}`);
        broadcast({ type: 'CONNECTION_STATUS', connected: true, username });
    }).catch(err => {
        console.error(`Failed to connect to @${username}:`, err);
        tiktokConnection = null;
        broadcast({ type: 'CONNECTION_STATUS', connected: false, username: '', error: err.message });
    });

    tiktokConnection.on('chat', data => {
        const comment = data.comment.toLowerCase();
        const userId = data.uniqueId;
        const nickname = data.nickname || userId;
        const avatarUrl = data.profilePictureUrl;

        broadcast({
            type: 'CHAT_MESSAGE',
            user: nickname,
            comment: data.comment,
            avatarUrl: avatarUrl
        });

        let team = userTeamMap[userId];

        if (!team) {
            for (const kw of config.commentKeywords.cr7) {
                if (comment.includes(kw)) {
                    team = 'CR7';
                    break;
                }
            }
            if (!team) {
                for (const kw of config.commentKeywords.lm10) {
                    if (comment.includes(kw)) {
                        team = 'LM10';
                        break;
                    }
                }
            }
            if (team) {
                userTeamMap[userId] = team;
            }
        }

        if (team) {
            addPoints(team, 1, nickname, avatarUrl);
        }
    });

    tiktokConnection.on('follow', data => {
        const userId = data.uniqueId;
        const nickname = data.nickname || userId;
        const team = userTeamMap[userId] || config.actions.follow.team;
        const pts = config.actions.follow.points || 10;
        addPoints(team, pts, nickname, data.profilePictureUrl);
    });

    tiktokConnection.on('like', data => {
        const userId = data.uniqueId;
        const nickname = data.nickname || userId;
        const team = userTeamMap[userId] || config.actions.like.team;
        const pts = (data.likeCount || 1) * (config.actions.like.points || 2);
        addPoints(team, pts, nickname, data.profilePictureUrl);
    });

    tiktokConnection.on('gift', data => {
        if (data.giftType === 1 && !data.repeatEnd) {
            const giftKey = `${data.uniqueId}_${data.giftId}`;
            const previousCount = giftProgressMap[giftKey] || 0;
            const currentCount = data.repeatCount;
            const delta = currentCount - previousCount;
            giftProgressMap[giftKey] = currentCount;

            if (delta > 0) {
                processGift(data, delta);
            }
        } else {
            const giftKey = `${data.uniqueId}_${data.giftId}`;
            delete giftProgressMap[giftKey];
            const count = data.repeatCount || 1;
            processGift(data, count);
        }
    });

    res.json({ success: true, message: `Connecting to @${username}...` });
});

function processGift(data, count) {
    const giftName = data.giftName;
    const userId = data.uniqueId;
    const nickname = data.nickname || userId;
    const mapping = config.giftMapping[giftName];

    let team = userTeamMap[userId];
    let pointsPerUnit = 10;

    if (mapping) {
        if (mapping.team === 'catchup') {
            team = state.cr7Score <= state.lm10Score ? 'CR7' : 'LM10';
        } else {
            team = mapping.team;
        }
        pointsPerUnit = mapping.points;
    } else {
        if (!team) team = config.defaultTeam;
        pointsPerUnit = Math.max(1, Math.floor((data.diamondCount || 1) * 2));
    }

    const totalPoints = pointsPerUnit * count;
    addPoints(team, totalPoints, nickname, data.profilePictureUrl);
}

app.post('/api/disconnect', (req, res) => {
    if (tiktokConnection) {
        try {
            tiktokConnection.disconnect();
        } catch (e) {}
        tiktokConnection = null;
    }
    state.connectedUser = '';
    saveState();
    broadcast({ type: 'CONNECTION_STATUS', connected: false, username: '' });
    res.json({ success: true, message: 'Disconnected' });
});

app.post('/api/simulate', (req, res) => {
    const { team, points, user, avatarUrl } = req.body;
    const targetTeam = team || (Math.random() > 0.5 ? 'CR7' : 'LM10');
    const pts = points || 1;
    const simulatedUser = user || (targetTeam === 'CR7' ? 'CristianoFan' : 'MessiFan');
    const simulatedAvatar = avatarUrl || 'https://p16-sign-useast2a.tiktokcdn.com/tos-useast2a-avt-0068-giso/9309195b0579e0f6120894e6378c9472~c5_100x100.jpeg';

    broadcast({
        type: 'CHAT_MESSAGE',
        user: simulatedUser,
        comment: targetTeam === 'CR7' ? 'cr7 siu' : 'lm10 goat',
        avatarUrl: simulatedAvatar
    });

    addPoints(targetTeam, pts, simulatedUser, simulatedAvatar);
    res.json({ success: true, team: targetTeam, points: pts });
});

app.post('/api/reset', (req, res) => {
    state.cr7Score = 0;
    state.lm10Score = 0;
    saveState();
    broadcast({
        type: 'ROUND_RESET',
        cr7Score: state.cr7Score,
        lm10Score: state.lm10Score
    });
    res.json({ success: true, message: 'Game reset' });
});

const PORT = process.env.PORT || 3000;
server.listen(PORT, () => {
    console.log(`TikTok Tower Battle server running at http://localhost:${PORT}`);
    console.log(`- OBS Overlay: http://localhost:${PORT}/overlay.html`);
    console.log(`- Viewer Controller: http://localhost:${PORT}/play.html`);
    console.log(`- Admin Simulator: http://localhost:${PORT}/admin.html`);
});
