class App {
    constructor() {
        this.ws = null;
        this.connectWebSocket();
        this.initKeyboardShortcut();
        this.fetchConfig();
    }

    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}`;
        
        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
            console.log('Connected to WebSocket server');
        };

        this.ws.onmessage = event => {
            try {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            } catch (err) {
                console.error('Failed to parse WS message:', err);
            }
        };

        this.ws.onclose = () => {
            console.log('WebSocket disconnected. Reconnecting in 3s...');
            setTimeout(() => this.connectWebSocket(), 3000);
        };
    }

    async fetchConfig() {
        try {
            const res = await fetch('/api/config');
            const config = await res.json();
            this.applyConfig(config);
        } catch (e) {}
    }

    applyConfig(config) {
        if (config.legendTop) {
            const leftLegends = document.querySelector('.side-legends.left-legends');
            const rightLegends = document.querySelector('.side-legends.right-legends');
            if (leftLegends) leftLegends.style.top = config.legendTop;
            if (rightLegends) rightLegends.style.top = config.legendTop;
        }
    }

    handleMessage(data) {
        switch (data.type) {
            case 'SPAWN_TILES':
                this.updateScores(data.cr7Score, data.lm10Score);
                window.towerRenderer.addTiles(data.team, data.points, data.user, data.avatarUrl);
                this.showFloatingBadge(data.team, data.user, data.avatarUrl, data.points);
                if (data.points >= 50) {
                    soundManager.playGiftChime();
                }
                break;

            case 'CHAT_MESSAGE':
                this.appendChatMessage(data.user, data.comment, data.avatarUrl);
                break;

            case 'ROUND_WIN':
                this.showWinBanner(data.winner, data.cr7Wins, data.lm10Wins);
                window.towerRenderer.triggerConfetti();
                soundManager.playWinFanfare();
                break;

            case 'ROUND_RESET':
                this.updateScores(data.cr7Score, data.lm10Score);
                this.hideWinBanner();
                window.towerRenderer.reset();
                break;

            case 'CONFIG_UPDATE':
                this.applyConfig(data.config);
                break;
        }
    }

    updateScores(cr7Score, lm10Score) {
        const cr7El = document.getElementById('cr7Score');
        const lm10El = document.getElementById('lm10Score');

        if (cr7El && cr7Score !== undefined) {
            if (parseInt(cr7El.textContent) !== cr7Score) {
                cr7El.textContent = cr7Score;
                this.bumpScore(cr7El);
            }
        }

        if (lm10El && lm10Score !== undefined) {
            if (parseInt(lm10El.textContent) !== lm10Score) {
                lm10El.textContent = lm10Score;
                this.bumpScore(lm10El);
            }
        }
    }

    bumpScore(element) {
        element.classList.add('score-bump');
        setTimeout(() => element.classList.remove('score-bump'), 150);
    }

    showFloatingBadge(team, username, avatarUrl, points) {
        const container = document.getElementById(team === 'CR7' ? 'cr7Badges' : 'lm10Badges');
        if (!container) return;

        const badgeEl = document.createElement('div');
        badgeEl.className = 'floating-badge';
        badgeEl.innerHTML = `
            <img src="${avatarUrl}" class="badge-avatar" onerror="this.src='https://p16-sign-useast2a.tiktokcdn.com/tos-useast2a-avt-0068-giso/9309195b0579e0f6120894e6378c9472~c5_100x100.jpeg'">
            <span class="badge-text">${username} <span class="badge-points">+${points}</span></span>
        `;

        container.appendChild(badgeEl);

        if (container.children.length > 5) {
            container.removeChild(container.firstChild);
        }

        setTimeout(() => {
            if (badgeEl.parentNode) {
                badgeEl.remove();
            }
        }, 1500);
    }

    appendChatMessage(username, comment, avatarUrl) {
        const feed = document.getElementById('chatFeed');
        if (!feed) return;

        const msgEl = document.createElement('div');
        msgEl.className = 'chat-message';
        msgEl.innerHTML = `
            <img src="${avatarUrl}" class="chat-avatar" onerror="this.src='https://p16-sign-useast2a.tiktokcdn.com/tos-useast2a-avt-0068-giso/9309195b0579e0f6120894e6378c9472~c5_100x100.jpeg'">
            <div class="chat-content">
                <span class="chat-user">${username}</span>
                <span class="chat-text">${comment}</span>
            </div>
        `;

        feed.appendChild(msgEl);

        if (feed.children.length > 8) {
            feed.removeChild(feed.firstChild);
        }

        setTimeout(() => {
            if (msgEl.parentNode) {
                msgEl.remove();
            }
        }, 8000);
    }

    showWinBanner(winner, cr7Wins, lm10Wins) {
        const banner = document.getElementById('winBanner');
        const titleEl = document.getElementById('winTitle');
        const subtitleEl = document.getElementById('winSubtitle');

        if (banner && titleEl && subtitleEl) {
            titleEl.textContent = `${winner} WINS ROUND!`;
            subtitleEl.textContent = `CR7 Wins: ${cr7Wins} | LM10 Wins: ${lm10Wins}`;
            banner.classList.add('show');
        }

        const cr7WinsEl = document.getElementById('cr7Wins');
        const lm10WinsEl = document.getElementById('lm10Wins');
        if (cr7WinsEl) cr7WinsEl.textContent = `WINS ${cr7Wins}`;
        if (lm10WinsEl) lm10WinsEl.textContent = `WINS ${lm10Wins}`;
    }

    hideWinBanner() {
        const banner = document.getElementById('winBanner');
        if (banner) {
            banner.classList.remove('show');
        }
    }

    initKeyboardShortcut() {
        window.addEventListener('keydown', e => {
            if (e.key === 'd' || e.key === 'D') {
                window.open('/admin.html', '_blank');
            }
        });
    }
}

window.addEventListener('DOMContentLoaded', () => {
    window.app = new App();
});
