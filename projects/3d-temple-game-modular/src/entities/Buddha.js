import * as THREE from 'three';

export function createBuddha() {
  const buddhaGroup = new THREE.Group();

  const goldMaterial = new THREE.MeshStandardMaterial({
    color: 0xffd700,
    metalness: 0.85,
    roughness: 0.2,
    emissive: 0x332200
  });

  const redMaterial = new THREE.MeshStandardMaterial({
    color: 0x990000,
    roughness: 0.4
  });

  // Lotus Base
  const lotusBaseGeo = new THREE.CylinderGeometry(2.5, 3.0, 0.8, 16);
  const lotusBase = new THREE.Mesh(lotusBaseGeo, pinkLotusMaterial());
  lotusBase.position.y = 0.4;
  buddhaGroup.add(lotusBase);

  // Body / Robe
  const bodyGeo = new THREE.ConeGeometry(1.8, 3.2, 16);
  const body = new THREE.Mesh(bodyGeo, goldMaterial);
  body.position.y = 2.4;
  buddhaGroup.add(body);

  // Head
  const headGeo = new THREE.SphereGeometry(0.9, 32, 32);
  const head = new THREE.Mesh(headGeo, goldMaterial);
  head.position.y = 4.4;
  buddhaGroup.add(head);

  // Ushnisha (Topknot)
  const topknotGeo = new THREE.SphereGeometry(0.35, 16, 16);
  const topknot = new THREE.Mesh(topknotGeo, goldMaterial);
  topknot.position.y = 5.25;
  buddhaGroup.add(topknot);

  // Halo (Prabha) behind head
  const haloGeo = new THREE.RingGeometry(1.2, 1.8, 32);
  const haloMat = new THREE.MeshBasicMaterial({
    color: 0xffea00,
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0.8
  });
  const halo = new THREE.Mesh(haloGeo, haloMat);
  halo.position.set(0, 4.5, -0.2);
  buddhaGroup.add(halo);

  // Point light for Buddha halo glow
  const buddhaLight = new THREE.PointLight(0xffcc00, 2, 8);
  buddhaLight.position.set(0, 4.5, 1);
  buddhaGroup.add(buddhaLight);

  return buddhaGroup;
}

function pinkLotusMaterial() {
  return new THREE.MeshStandardMaterial({
    color: 0xffb7c5,
    roughness: 0.3,
    metalness: 0.1
  });
}
