import * as THREE from 'three';
import { createBuddha } from '../entities/Buddha.js';
import { IncenseBurner } from '../entities/IncenseBurner.js';
import { CherryBlossoms } from '../entities/CherryBlossoms.js';
import { MeditationSpots } from '../entities/MeditationSpots.js';

export class TempleScene {
  constructor(scene) {
    this.scene = scene;
    this.incenseBurner = null;
    this.cherryBlossoms = null;
    this.meditationSpots = null;

    this.buildEnvironment();
    this.buildTempleArchitecture();
    this.setupLighting();

    this.incenseBurner = new IncenseBurner(this.scene);
    this.cherryBlossoms = new CherryBlossoms(this.scene);
    this.meditationSpots = new MeditationSpots(this.scene);
  }

  buildEnvironment() {
    // Courtyard Ground (Stone tiles)
    const groundGeo = new THREE.PlaneGeometry(60, 60);
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0x111827,
      roughness: 0.85,
      metalness: 0.1
    });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    this.scene.add(ground);

    // Temple Foundation Platform
    const platformGeo = new THREE.BoxGeometry(26, 0.8, 18);
    const platformMat = new THREE.MeshStandardMaterial({
      color: 0x1f2937,
      roughness: 0.6
    });
    const platform = new THREE.Mesh(platformGeo, platformMat);
    platform.position.set(0, 0.4, 0);
    platform.receiveShadow = true;
    this.scene.add(platform);
  }

  buildTempleArchitecture() {
    // Altar Table for Buddha
    const altarGeo = new THREE.BoxGeometry(8, 2.2, 4);
    const woodMat = new THREE.MeshStandardMaterial({
      color: 0x78350f,
      roughness: 0.4
    });
    const altar = new THREE.Mesh(altarGeo, woodMat);
    altar.position.set(0, 1.1, -5);
    this.scene.add(altar);

    // Buddha Statue on Altar
    const buddha = createBuddha();
    buddha.position.set(0, 2.2, -5);
    this.scene.add(buddha);

    // Pillars (Red traditional temple columns)
    const pillarGeo = new THREE.CylinderGeometry(0.5, 0.5, 9, 16);
    const redLacquerMat = new THREE.MeshStandardMaterial({
      color: 0x991b1b,
      roughness: 0.3,
      metalness: 0.4
    });

    const pillarPositions = [
      [-11, 4.5, -7], [11, 4.5, -7],
      [-11, 4.5, 7], [11, 4.5, 7],
      [-11, 4.5, 0], [11, 4.5, 0]
    ];

    pillarPositions.forEach(pos => {
      const pillar = new THREE.Mesh(pillarGeo, redLacquerMat);
      pillar.position.set(...pos);
      this.scene.add(pillar);
    });

    // Roof Structure
    const roofGeo = new THREE.BoxGeometry(30, 1.5, 22);
    const darkTileMat = new THREE.MeshStandardMaterial({
      color: 0x0f172a,
      roughness: 0.5
    });
    const roof = new THREE.Mesh(roofGeo, darkTileMat);
    roof.position.set(0, 9.2, 0);
    this.scene.add(roof);

    this.buildLanterns();
  }

  buildLanterns() {
    const lanternGroup = new THREE.Group();
    const paperMat = new THREE.MeshStandardMaterial({
      color: 0xdc2626,
      emissive: 0xff4500,
      emissiveIntensity: 0.5,
      roughness: 0.2,
      transparent: true,
      opacity: 0.9
    });

    const lanternGeo = new THREE.CylinderGeometry(0.6, 0.8, 1.2, 16);

    [-9, 9].forEach(x => {
      [-5, 5].forEach(z => {
        const lantern = new THREE.Mesh(lanternGeo, paperMat);
        lantern.position.set(x, 6.5, z);
        lanternGroup.add(lantern);

        const light = new THREE.PointLight(0xffaa33, 2, 8);
        light.position.set(x, 6.5, z);
        this.scene.add(light);
      });
    });

    this.scene.add(lanternGroup);
  }

  setupLighting() {
    const ambientLight = new THREE.AmbientLight(0x1e293b, 1.5);
    this.scene.add(ambientLight);

    const dirLight = new THREE.DirectionalLight(0xffedd5, 2.0);
    dirLight.position.set(15, 25, 10);
    dirLight.castShadow = true;
    this.scene.add(dirLight);

    const altarLight = new THREE.PointLight(0xfbbf24, 3.0, 12);
    altarLight.position.set(0, 6, -3);
    this.scene.add(altarLight);
  }

  update(delta) {
    if (this.incenseBurner) this.incenseBurner.update(delta);
    if (this.cherryBlossoms) this.cherryBlossoms.update(delta);
  }
}
