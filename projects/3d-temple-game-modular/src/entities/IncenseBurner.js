import * as THREE from 'three';

export class IncenseBurner {
  constructor(scene) {
    this.scene = scene;
    this.group = new THREE.Group();
    this.smokeParticles = null;
    this.smokeGeo = null;
    this.incenseActive = false;
    this.smokeTime = 0;

    this.buildBurner();
    this.buildSmoke();
    this.scene.add(this.group);
  }

  buildBurner() {
    // Bronze Bowl
    const bowlGeo = new THREE.CylinderGeometry(0.8, 0.6, 0.8, 32);
    const bronzeMat = new THREE.MeshStandardMaterial({
      color: 0xcd7f32,
      metalness: 0.9,
      roughness: 0.3
    });
    const bowl = new THREE.Mesh(bowlGeo, bronzeMat);
    bowl.position.y = 0.4;
    this.group.add(bowl);

    // Incense Sticks (3 glowing sticks)
    this.sticksGroup = new THREE.Group();
    const stickGeo = new THREE.CylinderGeometry(0.02, 0.02, 1.2, 8);
    const stickMat = new THREE.MeshStandardMaterial({ color: 0x8b0000, roughness: 0.8 });
    const tipMat = new THREE.MeshBasicMaterial({ color: 0xff3300 });

    for (let i = 0; i < 3; i++) {
      const angle = (i / 3) * Math.PI * 2;
      const stick = new THREE.Mesh(stickGeo, stickMat);
      stick.position.set(Math.cos(angle) * 0.2, 1.0, Math.sin(angle) * 0.2);
      stick.rotation.z = (i - 1) * 0.1;
      this.sticksGroup.add(stick);

      // Glowing tip
      const tipGeo = new THREE.SphereGeometry(0.04, 8, 8);
      const tip = new THREE.Mesh(tipGeo, tipMat);
      tip.position.set(Math.cos(angle) * 0.2, 1.6, Math.sin(angle) * 0.2);
      this.sticksGroup.add(tip);
    }

    this.group.add(this.sticksGroup);
    this.group.position.set(0, 0, 3); // Placed in front of altar
  }

  buildSmoke() {
    const particleCount = 100;
    this.smokeGeo = new THREE.BufferGeometry();
    const positions = new Float32Array(particleCount * 3);
    const scales = new Float32Array(particleCount);

    for (let i = 0; i < particleCount * 3; i += 3) {
      positions[i] = (Math.random() - 0.5) * 0.2;
      positions[i + 1] = 1.6 + Math.random() * 2.5;
      positions[i + 2] = (Math.random() - 0.5) * 0.2;
      scales[i / 3] = Math.random();
    }

    this.smokeGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    // Simple canvas texture for soft smoke puffs
    const canvas = document.createElement('canvas');
    canvas.width = 64;
    canvas.height = 64;
    const ctx = canvas.getContext('2d');
    const grad = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    grad.addColorStop(0, 'rgba(255, 255, 255, 0.6)');
    grad.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 64, 64);

    const texture = new THREE.CanvasTexture(canvas);
    const smokeMat = new THREE.PointsMaterial({
      size: 0.4,
      map: texture,
      transparent: true,
      opacity: 0.35,
      depthWrite: false,
      blending: THREE.AdditiveBlending
    });

    this.smokeParticles = new THREE.Points(this.smokeGeo, smokeMat);
    this.group.add(this.smokeParticles);
  }

  lightIncense() {
    this.incenseActive = true;
  }

  update(delta) {
    if (!this.incenseActive) return;
    this.smokeTime += delta;

    const positions = this.smokeGeo.attributes.position.array;
    for (let i = 0; i < positions.length; i += 3) {
      positions[i + 1] += delta * 0.8; // Move upwards
      positions[i] += Math.sin(this.smokeTime * 3 + i) * 0.005; // Gentle sway

      // Reset when too high
      if (positions[i + 1] > 4.5) {
        positions[i + 1] = 1.6;
        positions[i] = (Math.random() - 0.5) * 0.2;
        positions[i + 2] = (Math.random() - 0.5) * 0.2;
      }
    }
    this.smokeGeo.attributes.position.needsUpdate = true;
  }
}
