"use client";

import { useEffect, useRef } from "react";
import * as THREE from "three";

interface Props {
  mode: "idle" | "listening" | "thinking" | "speaking" | "stopped";
}

export function JarvisCore3D({ mode }: Props) {
  const mountRef = useRef<HTMLDivElement>(null);
  const modeRef = useRef(mode);
  modeRef.current = mode;

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    camera.position.z = 4.2;

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(240, 240);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const sphereGeo = new THREE.IcosahedronGeometry(1.15, 2);
    const sphereMat = new THREE.MeshBasicMaterial({
      color: 0x06b6d4,
      wireframe: true,
      transparent: true,
      opacity: 0.75,
    });
    const sphere = new THREE.Mesh(sphereGeo, sphereMat);
    scene.add(sphere);

    const ringGeo = new THREE.TorusGeometry(1.55, 0.02, 16, 80);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x3b82f6, transparent: true, opacity: 0.6 });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = Math.PI / 3;
    scene.add(ring);

    let frameId = 0;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      const current = modeRef.current;
      const speed = current === "thinking" ? 0.025 : current === "listening" ? 0.018 : current === "stopped" ? 0.001 : 0.007;

      if (current === "stopped") {
        sphereMat.color.setHex(0xef4444);
        ringMat.color.setHex(0xef4444);
      } else if (current === "thinking") {
        sphereMat.color.setHex(0x3b82f6);
        ringMat.color.setHex(0x22d3ee);
      } else {
        sphereMat.color.setHex(0x06b6d4);
        ringMat.color.setHex(0x3b82f6);
      }

      sphere.rotation.y += speed;
      sphere.rotation.x += speed * 0.5;
      ring.rotation.z -= speed * 1.4;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(frameId);
      renderer.dispose();
    };
  }, []);

  return (
    <div className="relative flex flex-col items-center justify-center">
      <div ref={mountRef} className="h-[240px] w-[240px]" />
      <span className="mt-1 text-xs uppercase tracking-[0.25em] text-cyan-400">
        CORE :: {mode.toUpperCase()}
      </span>
    </div>
  );
}
