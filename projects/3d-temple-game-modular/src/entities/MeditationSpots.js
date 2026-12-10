import * as THREE from 'three';

export class MeditationSpots {
  constructor(scene) {
    this.scene = scene;
    this.spots = [];
    this.group = new THREE.Group();

    this.buildSpots();
    this.scene.add(this.group);
  }

  buildSpots() {
    // Cushion geometry (Cylinder for bồ đoàn)
    const cushionGeo = new THREE.CylinderGeometry(0.8, 0.9, 0.25, 32);
    const cushionMat = new THREE.MeshStandardMaterial({
      color: 0x991b1b, // Deep red temple cushion
      roughness: 0.7
    });

    const borderMat = new THREE.MeshStandardMaterial({
      color: 0xfbbf24, // Gold embroidered edge
      roughness: 0.4,
      metalness: 0.6
    });

    // Place several meditation spots in the courtyard
    const positions = [
      [-4, 0.12, 2],
      [4, 0.12, 2],
      [-6, 0.12, -1],
      [6, 0.12, -1]
    ];

    positions.forEach((pos, index) => {
      const spotGroup = new THREE.Group();
      
      const cushion = new THREE.Mesh(cushionGeo, cushionMat);
      cushion.castShadow = true;
      spotGroup.add(cushion);

      const ringGeo = new THREE.TorusGeometry(0.85, 0.04, 16, 32);
      const ring = new THREE.Mesh(ringGeo, borderMat);
      ring.rotation.x = Math.PI / 2;
      ring.position.y = 0.05;
      spotGroup.add(ring);

      spotGroup.position.set(...pos);
      this.group.add(spotGroup);

      this.spots.push({
        id: index,
        position: new THREE.Vector3(...pos),
        mesh: spotGroup
      });
    });
  }

  getNearestSpot(playerPos) {
    let nearest = null;
    let minDist = 1.5; // Interaction distance

    for (let spot of this.spots) {
      const dist = playerPos.distanceTo(spot.position);
      if (dist < minDist) {
        minDist = dist;
        nearest = spot;
      }
    }
    return nearest;
  }
}
