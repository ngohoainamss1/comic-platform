import * as THREE from 'three';

export class Player {
  constructor(scene, color = 0x8b5a2b, name = 'Phật Tử') {
    this.scene = scene;
    this.name = name;
    this.group = new THREE.Group();

    this.position = new THREE.Vector3(0, 0, 6);
    this.velocity = new THREE.Vector3();
    this.speed = 4.0;
    this.angle = 0;

    this.keys = { w: false, a: false, s: false, d: false, ArrowUp: false, ArrowDown: false, ArrowLeft: false, ArrowRight: false };

    this.buildAvatar(color);
    this.scene.add(this.group);
    this.initInput();
  }

  buildAvatar(robeColor) {
    // Body (Robe / Áo tràng)
    const bodyGeo = new THREE.CylinderGeometry(0.4, 0.7, 1.8, 16);
    const robeMat = new THREE.MeshStandardMaterial({
      color: robeColor,
      roughness: 0.7
    });
    const body = new THREE.Mesh(bodyGeo, robeMat);
    body.position.y = 0.9;
    body.castShadow = true;
    this.group.add(body);

    // Head
    const headGeo = new THREE.SphereGeometry(0.35, 16, 16);
    const skinMat = new THREE.MeshStandardMaterial({ color: 0xffe0bd, roughness: 0.5 });
    const head = new THREE.Mesh(headGeo, skinMat);
    head.position.y = 2.1;
    this.group.add(head);

    // Hat / K'khăn or Hair
    const hatGeo = new THREE.ConeGeometry(0.4, 0.3, 16);
    const hatMat = new THREE.MeshStandardMaterial({ color: 0x333333 });
    const hat = new THREE.Mesh(hatGeo, hatMat);
    hat.position.y = 2.45;
    this.group.add(hat);

    // Name tag sprite or indicator could be added here
  }

  initInput() {
    window.addEventListener('keydown', (e) => {
      if (e.key.toLowerCase() in this.keys) {
        this.keys[e.key.toLowerCase()] = true;
      }
      if (e.key in this.keys) {
        this.keys[e.key] = true;
      }
    });

    window.addEventListener('keyup', (e) => {
      if (e.key.toLowerCase() in this.keys) {
        this.keys[e.key.toLowerCase()] = false;
      }
      if (e.key in this.keys) {
        this.keys[e.key] = false;
      }
    });
  }

  update(delta) {
    let moveX = 0;
    let moveZ = 0;

    if (this.keys.w || this.keys.ArrowUp) moveZ -= 1;
    if (this.keys.s || this.keys.ArrowDown) moveZ += 1;
    if (this.keys.a || this.keys.ArrowLeft) moveX -= 1;
    if (this.keys.d || this.keys.ArrowRight) moveX += 1;

    if (moveX !== 0 || moveZ !== 0) {
      const moveDir = new THREE.Vector3(moveX, 0, moveZ).normalize();
      this.position.x += moveDir.x * this.speed * delta;
      this.position.z += moveDir.z * this.speed * delta;

      // Rotate towards movement direction
      this.angle = Math.atan2(moveDir.x, moveDir.z);
      this.group.rotation.y = this.angle;
    }

    // Boundaries in courtyard
    this.position.x = Math.max(-12, Math.min(12, this.position.x));
    this.position.z = Math.max(-10, Math.min(12, this.position.z));

    this.group.position.copy(this.position);
  }

  updateRobeColor(colorHex) {
    // Rebuild or update material
    this.group.children[0].material.color.setHex(colorHex);
  }
}
