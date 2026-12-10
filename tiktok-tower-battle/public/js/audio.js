class SoundManager {
    constructor() {
        this.ctx = null;
        this.enabled = true;
        const initAudio = () => {
            if (!this.ctx) {
                const AudioContext = window.AudioContext || window.webkitAudioContext;
                if (AudioContext) {
                    this.ctx = new AudioContext();
                }
            }
            window.removeEventListener('click', initAudio);
            window.removeEventListener('keydown', initAudio);
        };
        window.addEventListener('click', initAudio);
        window.addEventListener('keydown', initAudio);
    }

    playDrop(pitchOffset = 0) {
        if (!this.ctx || !this.enabled) return;
        try {
            const now = this.ctx.currentTime;
            const osc = this.ctx.createOscillator();
            const gain = this.ctx.createGain();

            osc.type = 'triangle';
            osc.frequency.setValueAtTime(320 + pitchOffset * 3, now);
            osc.frequency.exponentialRampToValueAtTime(100, now + 0.1);

            gain.gain.setValueAtTime(0.35, now);
            gain.gain.exponentialRampToValueAtTime(0.005, now + 0.1);

            osc.connect(gain);
            gain.connect(this.ctx.destination);

            osc.start(now);
            osc.stop(now + 0.1);
        } catch (e) {}
    }

    playGiftChime() {
        if (!this.ctx || !this.enabled) return;
        try {
            const now = this.ctx.currentTime;
            [523.25, 659.25, 783.99, 1046.50, 1318.51].forEach((freq, index) => {
                const osc = this.ctx.createOscillator();
                const gain = this.ctx.createGain();

                osc.type = 'sine';
                osc.frequency.setValueAtTime(freq, now + index * 0.05);

                gain.gain.setValueAtTime(0.25, now + index * 0.05);
                gain.gain.exponentialRampToValueAtTime(0.001, now + index * 0.05 + 0.25);

                osc.connect(gain);
                gain.connect(this.ctx.destination);

                osc.start(now + index * 0.05);
                osc.stop(now + index * 0.05 + 0.25);
            });
        } catch (e) {}
    }

    playWinFanfare() {
        if (!this.ctx || !this.enabled) return;
        try {
            const now = this.ctx.currentTime;
            const notes = [
                { f: 523.25, t: 0.0, d: 0.2 },
                { f: 659.25, t: 0.2, d: 0.2 },
                { f: 783.99, t: 0.4, d: 0.2 },
                { f: 1046.50, t: 0.6, d: 0.5 }
            ];

            notes.forEach(note => {
                const osc = this.ctx.createOscillator();
                const gain = this.ctx.createGain();

                osc.type = 'square';
                osc.frequency.setValueAtTime(note.f, now + note.t);

                gain.gain.setValueAtTime(0.3, now + note.t);
                gain.gain.exponentialRampToValueAtTime(0.001, now + note.t + note.d);

                osc.connect(gain);
                gain.connect(this.ctx.destination);

                osc.start(now + note.t);
                osc.stop(now + note.t + note.d);
            });
        } catch (e) {}
    }
}

window.soundManager = new SoundManager();
