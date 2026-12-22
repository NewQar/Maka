// The biker jacket's leather. Its red parts take the chosen colour; the white panels, ribs and zips keep their own.
import * as THREE from 'three';
const tl = new THREE.TextureLoader(), cache = {}, waits = [];
const tex = (f, srgb) => cache[f] || (cache[f] = (() => { let done; waits.push(new Promise(r => { done = r; })); const t = tl.load('/models/' + f, done, undefined, done); t.flipY = false; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; })());
// the page draws once and stops, so wait for the pictures first
export const leatherReady = () => { tex('leather-rough.jpg'); tex('leather-color.jpg', true); tex('leather-normal.jpg'); return Promise.all(waits); };
export function makeLeather(color) {
  const rm = tex('leather-rough.jpg');
  const m = new THREE.MeshPhysicalMaterial({ color, map: tex('leather-color.jpg', true), normalMap: tex('leather-normal.jpg'), roughnessMap: rm, metalnessMap: rm, roughness: 1, metalness: 1, envMapIntensity: 0.9, side: THREE.DoubleSide });
  m.onBeforeCompile = sh => {
    sh.vertexShader = 'attribute float _ao; varying float vAo;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vAo = _ao;');
    sh.fragmentShader = 'varying float vAo;\n' + sh.fragmentShader.replace('#include <map_fragment>', `
      vec4 lt = texture2D(map, vMapUv); float red = smoothstep(0.35, 0.75, (lt.r - max(lt.g, lt.b)) / max(lt.r, 0.004)) * smoothstep(0.004, 0.02, lt.r);
      diffuseColor.rgb = mix(lt.rgb, diffuse * clamp(lt.r / 0.2, 0.3, 1.8) + 0.004, red) * mix(0.35, 1.0, smoothstep(0.2, 0.9, vAo));
      if (!gl_FrontFacing) diffuseColor.rgb = vec3(0.012);`);
  };
  m.customProgramCacheKey = () => 'leather';
  return m;
}
