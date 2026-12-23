import { useRef, useState, useEffect } from "react";
import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { Table } from "./engine";
const colors = [
  "#8e80ff",
  "#50e8b2",
  "#fcaf56",
  "#53caf5",
  "#f483b0",
  "#ea8fff",
  "#a1c0ff",
  "#6cdbd2",
  "#fce483",
  "#94e890",
  "#ff817c",
];
export default function Atlas({
  tables,
  modules,
  show,
}: {
  tables: Table[];
  modules: string[];
  show: (s: string) => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [mod, select] = useState(3),
    [fallback, fail] = useState(false);
  useEffect(() => {
    const el = ref.current!;
    let renderer: T.WebGLRenderer;
    try {
      renderer = new T.WebGLRenderer({ antialias: true });
    } catch {
      fail(true);
      return;
    }
    const canvas = renderer.domElement;
    el.append(canvas);
    const scene = new T.Scene(),
      cam = new T.PerspectiveCamera(47, 1, 0.1, 100);
    cam.position.set(0, 5, 17);
    const controls = new OrbitControls(cam, canvas);
    controls.enablePan = false;
    controls.minDistance = 3;
    controls.maxDistance = 40;
    const spots = new Map<string, T.Vector3>();
    const spheres: T.Mesh[] = [];
    const sphere = new T.SphereGeometry(1, 16, 12);
    const mats = colors.map((color) => new T.MeshBasicMaterial({ color }));
    for (const t of tables) {
      const m = t.module - 1,
        i = tables.filter((k) => k.module === t.module).indexOf(t),
        phi = i * 2.4,
        theta = (m / 11) * 2 * Math.PI;
      const pos = new T.Vector3(
        4.6 * Math.cos(theta) + Math.sqrt(i) * 0.31 * Math.cos(phi),
        4.6 * Math.sin(theta) + Math.sqrt(i) * 0.31 * Math.sin(phi),
        1.2 * Math.cos(theta * 3) + Math.sin(phi) * 1.3,
      );
      spots.set(t.name, pos);
      const dot = new T.Mesh(sphere, mats[m]);
      dot.position.copy(pos);
      dot.scale.setScalar(0.072 + Math.log10(1 + t.rows) * 0.016);
      dot.userData = { name: t.name, module: t.module };
      scene.add(dot);
      spheres.push(dot);
    }
    const points: T.Vector3[] = [];
    for (const t of tables)
      for (const target of Object.values(t.refs))
        if (spots.has(target))
          points.push(spots.get(t.name)!, spots.get(target)!);
    const links = new T.LineSegments(
      new T.BufferGeometry().setFromPoints(points),
      new T.LineBasicMaterial({
        color: "#acb6ff",
        transparent: true,
        opacity: 0.115,
      }),
    );
    scene.add(links);
    const draw = () => renderer.render(scene, cam);
    const resize = new ResizeObserver(() => {
      cam.aspect = el.clientWidth / el.clientHeight;
      cam.updateProjectionMatrix();
      renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
      renderer.setSize(el.clientWidth, el.clientHeight);
      draw();
    });
    resize.observe(el);
    controls.addEventListener("change", draw);
    const ray = new T.Raycaster();
    function hit(e: PointerEvent) {
      const r = canvas.getBoundingClientRect();
      ray.setFromCamera(
        new T.Vector2(
          (2 * (e.clientX - r.left)) / r.width - 1,
          1 - (2 * (e.clientY - r.top)) / r.height,
        ),
        cam,
      );
      return ray.intersectObjects(spheres)[0]?.object.userData;
    }
    let x = 0,
      y = 0;
    canvas.onpointerdown = (e) => {
      x = e.clientX;
      y = e.clientY;
    };
    canvas.onpointermove = (e) => {
      const t = hit(e);
      canvas.title = t?.name || "";
      canvas.style.cursor = t ? "pointer" : "grab";
      if (t) select(t.module);
    };
    canvas.onpointerup = (e) => {
      const t = hit(e);
      if (t && Math.hypot(x - e.clientX, y - e.clientY) < 5) show(t.name);
    };
    return () => {
      resize.disconnect();
      controls.dispose();
      sphere.dispose();
      mats.forEach((m) => m.dispose());
      links.geometry.dispose();
      links.material.dispose();
      renderer.dispose();
      canvas.remove();
    };
  }, [tables]);
  return (
    <>
      <p>
        144 tables grouped by module · 666 foreign keys. Drag to rotate, scroll
        to zoom and choose a node to inspect its table. Larger nodes hold more
        rows.
      </p>
      <div className="atlas">
        <div className="scene" ref={ref}>
          {fallback && (
            <p>WebGL is unavailable. Explore the module list instead.</p>
          )}
        </div>
        <section className="card list">
          {modules.map((m, i) => (
            <button
              key={i}
              className={mod === i + 1 ? "sel" : ""}
              onClick={() => select(i + 1)}
            >
              <i style={{ background: colors[i] }} />
              {m}
            </button>
          ))}
        </section>
      </div>
      <section className="card">
        <h2>{modules[mod - 1]}</h2>
        <div className="scoretop">
          {tables
            .filter((t) => t.module === mod)
            .map((t) => (
              <button key={t.name} onClick={() => show(t.name)}>
                {t.name}
              </button>
            ))}
        </div>
      </section>
    </>
  );
}
