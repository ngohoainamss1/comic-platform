import * as THREE from 'three';

export class CherryBlossoms {
  constructor(scene) {
    this.scene = scene;
    this.particleCount = 300;
    this.geo = new THREE.BufferGeometry();
    this.velocities = [];

    this.init();
    this.scene.add(this.mesh);
  }

  init() {
    const positions = new Float32Array(this.particleCount * 3);

    for (let i = 0; i < this.particleCount * 3; i += 3) {
      positions[i] = (Math.random() - 0.5) * 40;     // x
      positions[i + 1] = Math.random() * 20;         // y
      positions[i + 2] = (Math.random() - 0.5) * 40; // z

      this.velocities.push({
        x: (Math.random() - 0.5) * 0.02,
        y: -0.02 - Math.random() * 0.03,
        z: (Math.random() - 0.5) * 0.02,
        rot: Math.random() * 0.05
      });
    }

    this.geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    // Petal texture
    const canvas = document.createElement('canvas');
    canvas.width = 32;
    canvas.height = 32;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffb7c5';
    ctx.beginPath();
    ctx.ellipse(16, 16, 12, 6, Math.PI / 4, 0, Math.PI * 2);
    ctx.fill();

    const texture = new THREE.CanvasTexture(canvas);
    const mat = new THREE.PointsMaterial({
      size: 0.35,
      map: texture,
      transparent: true,
      opacity: 0.85,
      depthWrite: false
    });

    this.mesh = new THREE.Points(this.geo, mat);
  }

  update(delta) {
    const positions = this.geo.attributes.position.array;
    for (let i = 0; i < this.particleCount; i++) {
      let idx = i * 3;
      positions[idx] += this.velocities[i].x + Math.sin(Date.now() * 0.001 + i) * 0.01;
      positions[idx + 1] += this.velocities[i].y;
      positions[idx + 2] += this.velocities[i].z;

      // Reset if below ground
      if (positions[idx + 1] < 0) {
        positions[idx + 1] = 20;
        positions[idx] = (Math.random() - 0.5) * 40;
        positions[idx + 2] = (Math.random() - 0.5) * 40;
      }
    }
    this.geo.attributes.position.needsUpdate = true;
  }
}
