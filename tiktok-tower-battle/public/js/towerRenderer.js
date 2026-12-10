class TowerRenderer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        
        // Match 1080x1920 internal resolution
        this.canvas.width = 1080;
        this.canvas.height = 1920;

        // Towers state
        this.towers = {
            CR7: [], // array of tile objects
            LM10: []
        };

        // Falling animation queue
        this.fallingTiles = [];

        // Camera scroll offset for vertical stacking
        this.cameraY = {
            CR7: 0,
            LM10: 0
        };

        // Confetti particles
        this.particles = [];

        // Tower centers
        this.centerX = {
            CR7: 270,
            LM10: 810
        };

        this.targetAnchorY = 1050; // Y coordinate where the top of the tower is anchored
        this.tileHeight = 22;
        this.tileWidth = 180;
        this.tileDepth = 90;

        this.initLoop();
    }

    addTiles(team, count, user, avatarUrl) {
        for (let i = 0; i < count; i++) {
            const tileIndex = this.towers[team].length;
            // Spawn falling tile from top of screen
            const startX = this.centerX[team];
            const startY = -50 - (i * 30);
            const targetY = this.calculateTileY(team, tileIndex);

            this.fallingTiles.push({
                team,
                x: startX,
                y: startY,
                targetY: targetY,
                speed: 25 + Math.random() * 10,
                tileIndex,
                user,
                avatarUrl
            });

            soundManager.playDrop(tileIndex * 0.5);
        }
    }

    calculateTileY(team, index) {
        // Base stack position from bottom up
        const baseBottomY = 1650;
        return baseBottomY - (index * this.tileHeight);
    }

    triggerConfetti() {
        this.particles = [];
        for (let i = 0; i < 150; i++) {
            this.particles.push({
                x: Math.random() * this.canvas.width,
                y: Math.random() * this.canvas.height - this.canvas.height,
                vx: (Math.random() - 0.5) * 10,
                vy: Math.random() * 8 + 4,
                color: ['#ffd700', '#ff0000', '#003893', '#00ffcc', '#ffffff'][Math.floor(Math.random() * 5)],
                size: Math.random() * 12 + 6,
                rotation: Math.random() * 360,
                vRot: (Math.random() - 0.5) * 10
            });
        }
    }

    reset() {
        this.towers.CR7 = [];
        this.towers.LM10 = [];
        this.fallingTiles = [];
        this.particles = [];
    }

    update() {
        // Update falling tiles
        for (let i = this.fallingTiles.length - 1; i >= 0; i--) {
            const ft = this.fallingTiles[i];
            ft.y += ft.speed;
            if (ft.y >= ft.targetY) {
                // Landed on stack
                ft.y = ft.targetY;
                this.towers[ft.team].push({
                    index: ft.tileIndex,
                    user: ft.user,
                    avatarUrl: ft.avatarUrl
                });
                this.fallingTiles.splice(i, 1);
            }
        }

        // Update camera scroll to anchor top around targetAnchorY
        ['CR7', 'LM10'].forEach(team => {
            const topTileY = this.calculateTileY(team, this.towers[team].length - 1);
            const desiredY = this.targetAnchorY;
            const diff = desiredY - topTileY;
            // Smooth lerp camera offset
            this.cameraY[team] += (diff - this.cameraY[team]) * 0.2;
        });

        // Update confetti
        for (let i = this.particles.length - 1; i >= 0; i--) {
            const p = this.particles[i];
            p.x += p.vx;
            p.y += p.vy;
            p.rotation += p.vRot;
            if (p.y > this.canvas.height) {
                this.particles.splice(i, 1);
            }
        }
    }

    draw() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        // Draw established towers
        ['CR7', 'LM10'].forEach(team => {
            const camY = this.cameraY[team];
            const stack = this.towers[team];

            stack.forEach((tile, idx) => {
                const y = this.calculateTileY(team, idx) + camY;
                // Only draw if visible on screen
                if (y > -100 && y < this.canvas.height + 100) {
                    this.drawIsometricTile(this.centerX[team], y, team, idx);
                }
            });
        });

        // Draw falling tiles
        this.fallingTiles.forEach(ft => {
            const camY = this.cameraY[ft.team];
            const y = ft.y + camY;
            this.drawIsometricTile(ft.x, y, ft.team, ft.tileIndex);
        });

        // Draw confetti
        this.particles.forEach(p => {
            this.ctx.save();
            this.ctx.translate(p.x, p.y);
            this.ctx.rotate((p.rotation * Math.PI) / 180);
            this.ctx.fillStyle = p.color;
            this.ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
            this.ctx.restore();
        });
    }

    drawIsometricTile(cx, cy, team, index) {
        const tw = this.tileWidth;
        const th = this.tileDepth;
        const h = this.tileHeight;

        // Color cycling gradient based on tile index
        let topColor, leftColor, rightColor;
        const colorCycle = Math.floor(index / 25) % 4;

        if (team === 'CR7') {
            if (colorCycle === 0) { topColor = '#ff3333'; leftColor = '#cc0000'; rightColor = '#990000'; }
            else if (colorCycle === 1) { topColor = '#ff7733'; leftColor = '#cc4400'; rightColor = '#992200'; }
            else if (colorCycle === 2) { topColor = '#ff3388'; leftColor = '#cc0055'; rightColor = '#990033'; }
            else { topColor = '#bb33ff'; leftColor = '#8800cc'; rightColor = '#660099'; }
        } else {
            if (colorCycle === 0) { topColor = '#3388ff'; leftColor = '#0055cc'; rightColor = '#003399'; }
            else if (colorCycle === 1) { topColor = '#33ccff'; leftColor = '#0099cc'; rightColor = '#006699'; }
            else if (colorCycle === 2) { topColor = '#33ffaa'; leftColor = '#00cc77'; rightColor = '#009944'; }
            else { topColor = '#3355ff'; leftColor = '#0022cc'; rightColor = '#001199'; }
        }

        // Top face (rhombus)
        this.ctx.beginPath();
        this.ctx.moveTo(cx, cy - th / 2);
        this.ctx.lineTo(cx + tw / 2, cy);
        this.ctx.lineTo(cx, cy + th / 2);
        this.ctx.lineTo(cx - tw / 2, cy);
        this.ctx.closePath();
        this.ctx.fillStyle = topColor;
        this.ctx.fill();
        this.ctx.lineWidth = 1.5;
        this.ctx.strokeStyle = '#111';
        this.ctx.stroke();

        // Left face
        this.ctx.beginPath();
        this.ctx.moveTo(cx - tw / 2, cy);
        this.ctx.lineTo(cx, cy + th / 2);
        this.ctx.lineTo(cx, cy + th / 2 + h);
        this.ctx.lineTo(cx - tw / 2, cy + h);
        this.ctx.closePath();
        this.ctx.fillStyle = leftColor;
        this.ctx.fill();
        this.ctx.stroke();

        // Right face
        this.ctx.beginPath();
        this.ctx.moveTo(cx, cy + th / 2);
        this.ctx.lineTo(cx + tw / 2, cy);
        this.ctx.lineTo(cx + tw / 2, cy + h);
        this.ctx.lineTo(cx, cy + th / 2 + h);
        this.ctx.closePath();
        this.ctx.fillStyle = rightColor;
        this.ctx.fill();
        this.ctx.stroke();
    }

    initLoop() {
        const loop = () => {
            this.update();
            this.draw();
            requestAnimationFrame(loop);
        };
        requestAnimationFrame(loop);
    }
}

window.towerRenderer = new TowerRenderer('gameCanvas');
