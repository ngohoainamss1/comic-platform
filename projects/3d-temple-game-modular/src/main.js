import * as THREE from 'three';
import { TempleScene } from './scenes/TempleScene.js';
import { AudioSystem } from './systems/AudioSystem.js';
import { Player } from './entities/Player.js';
import { InteractionSystem } from './systems/InteractionSystem.js';
import { HUD } from './ui/HUD.js';
import { OracleModal } from './ui/OracleModal.js';

class ZenTempleGame {
  constructor() {
    this.container = document.getElementById('canvas-container');
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0b0f19);
    this.scene.fog = new THREE.FogExp2(0x0b0f19, 0.015);

    this.camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
    this.camera.position.set(0, 6, 14);
    this.camera.lookAt(0, 2, 4);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.container.appendChild(this.renderer.domElement);

    this.audioSystem = new AudioSystem();
    this.templeScene = new TempleScene(this.scene);
    
    this.player = null;
    this.interactionSystem = null;
    this.hud = null;
    this.oracleModal = null;

    this.clock = new THREE.Clock();
    this.selectedColor = 0x8b5a2b;
    this.playerName = 'Phật Tử An Lạc';
    this.isMeditating = false;

    this.initCharacterCreator();
    this.initResize();
  }

  initCharacterCreator() {
    const colorBtns = document.querySelectorAll('.color-btn');
    colorBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        colorBtns.forEach(b => b.classList.remove('selected'));
        btn.classList.add('selected');
        this.selectedColor = parseInt(btn.getAttribute('data-color'));
      });
    });

    document.getElementById('btn-enter-temple').addEventListener('click', () => {
      const nameInput = document.getElementById('player-name-input').value.trim();
      if (nameInput) this.playerName = nameInput;

      document.getElementById('character-modal').style.display = 'none';
      document.getElementById('hud').style.display = 'flex';
      document.getElementById('player-display-name').textContent = this.playerName;

      this.player = new Player(this.scene, this.selectedColor, this.playerName);
      this.interactionSystem = new InteractionSystem(this);
      this.hud = new HUD(this);
      this.oracleModal = new OracleModal(this);

      // Bind Oracle Button
      document.getElementById('btn-open-oracle').addEventListener('click', () => {
        this.oracleModal.show();
      });

      this.animate();
    });
  }

  initResize() {
    window.addEventListener('resize', () => {
      this.camera.aspect = window.innerWidth / window.innerHeight;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
    });
  }

  lightIncense() {
    if (this.templeScene.incenseBurner) {
      this.templeScene.incenseBurner.lightIncense();
    }
    this.audioSystem.playBell();
  }

  pray() {
    this.audioSystem.playGong();
  }

  ringBell() {
    this.audioSystem.playBell();
  }

  startMeditation(pos) {
    if (this.isMeditating) return;
    this.isMeditating = true;
    this.player.position.copy(pos);
    this.player.group.position.copy(pos);
    this.player.group.position.y -= 0.3;
    this.audioSystem.playBell();
    this.hud.showNotification('🧘 Đang ngồi thiền tịnh tâm... (Nhấn WASD để đứng dậy)');

    this.meditationInterval = setInterval(() => {
      if (this.isMeditating) {
        this.hud.addMerit(5);
      }
    }, 2000);
  }

  toggleAudio() {
    return this.audioSystem.toggleAudio();
  }

  animate() {
    requestAnimationFrame(() => this.animate());
    const delta = this.clock.getDelta();

    if (this.templeScene) {
      this.templeScene.update(delta);
    }

    if (this.player) {
      if (this.isMeditating) {
        if (this.player.keys.w || this.player.keys.s || this.player.keys.a || this.player.keys.d || 
            this.player.keys.ArrowUp || this.player.keys.ArrowDown || this.player.keys.ArrowLeft || this.player.keys.ArrowRight) {
          this.isMeditating = false;
          clearInterval(this.meditationInterval);
          this.hud.showNotification('✨ Đã xả thiền');
        }
      }

      if (!this.isMeditating) {
        this.player.update(delta);
      }

      const targetCamX = this.player.position.x;
      const targetCamZ = this.player.position.z + 6;
      this.camera.position.x += (targetCamX - this.camera.position.x) * 5 * delta;
      this.camera.position.z += (targetCamZ - this.camera.position.z) * 5 * delta;
      this.camera.lookAt(this.player.position.x, this.player.position.y + 1.2, this.player.position.z);

      if (this.interactionSystem && !this.isMeditating) {
        this.interactionSystem.update(this.player.position);
      } else if (this.isMeditating) {
        this.interactionSystem.hidePrompt();
      }
    }

    this.renderer.render(this.scene, this.camera);
  }
}

// Initialize Game Controller
new ZenTempleGame();
