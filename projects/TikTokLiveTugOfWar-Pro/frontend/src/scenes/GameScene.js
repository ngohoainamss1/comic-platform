// [NEW] frontend/src/scenes/GameScene.js
import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
    constructor() {
        super({ key: 'GameScene' });
    }

    preload() {
        // Create procedural graphics or placeholder assets if external assets are missing
        this.load.image('background', 'https://labs.phaser.io/assets/skies/space3.png');
    }

    create() {
        const { width, height } = this.scale;
        
        // Background
        this.add.image(width / 2, height / 2, 'background').setDisplaySize(width, height);

        // Statues & Train placeholders
        this.statueLeft = this.add.rectangle(200, height - 200, 120, 300, 0x3b82f6);
        this.statueRight = this.add.rectangle(width - 200, height - 200, 120, 300, 0xef4444);
        this.train = this.add.rectangle(width / 2, height - 200, 160, 80, 0xeab308);

        this.add.text(200, height - 380, 'WATER TEAM', { fontSize: '20px', color: '#3b82f6' }).setOrigin(0.5);
        this.add.text(width - 200, height - 380, 'STONE TITAN', { fontSize: '20px', color: '#ef4444' }).setOrigin(0.5);
        this.trainText = this.add.text(width / 2, height - 250, '🚂 TRAIN', { fontSize: '18px', color: '#000' }).setOrigin(0.5);

        // Listen to window events from React App or socket
        window.addEventListener('game_tick_event', (e) => {
            this.updateGameState(e.detail);
        });
    }

    updateGameState(data) {
        const { width } = this.scale;
        const minX = 260;
        const maxX = width - 260;
        const targetX = Phaser.Math.Linear(minX, maxX, data.position / data.maxDistance);

        this.tweens.add({
            targets: [this.train, this.trainText],
            x: targetX,
            duration: 80,
            ease: 'Linear'
        });
    }
}
