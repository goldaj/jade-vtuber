// The root stays pinned. The horizontal bearing is relative to the body
// at placement, not to screen orientation or the latest device rotation.
const rad = Math.PI / 180;
const clamp = (x, min, max) => Math.min(max, Math.max(min, x));
const eyeHeight = 1.11; // metres, centres of the two painted irises of Jade at 1.30 m
function ease(x) {
  const t = clamp(x, 0, 1);
  return t*t*(3 - 2*t);
}

export function phoneDirection(pose, anchor) {
  if (!pose || !anchor || ![pose.x,pose.z,pose.height,anchor.x,anchor.z,anchor.yaw].every(Number.isFinite)) return null;
  const x = pose.x - anchor.x, z = pose.z - anchor.z;
  const distance = Math.hypot(x, z);
  const bearing = Math.atan2(x, z) - anchor.yaw;
  const yaw = Math.atan2(Math.sin(bearing), Math.cos(bearing)) / rad;
  // Fade near the sides, behind the model and under the feet. This also
  // removes the discontinuity at the -180/180-degree wrap of a full orbit.
  const focus = (1 - ease((Math.abs(yaw) - 48) / 30)) *
    ease((distance - .20) / .32) * (1 - ease((distance - 4) / 1.5));
  if (focus <= 0) return null;
  const pitch = Math.atan2(pose.height - eyeHeight, distance) / rad;
  return {x: clamp(yaw / 38, -1, 1) * focus, y: clamp(pitch / 32, -1, 1) * focus};
}

export function roomResponse() {
  let previous, pin, x = 0, y = 0, yaw = 0, pitch = 0, attention = 0, light = 1, warmth = 0;
  return ({time, pose, anchor, ambient, tracking, speaking}) => {
    const dt = clamp(time - (previous ?? time), 0, 125);
    previous = time;
    if (pin !== anchor) { x = y = yaw = pitch = attention = 0; pin = anchor; }
    const follow = (value, target, delay) => value + (target - value) * -Math.expm1(-dt/delay);
    const target = tracking ? phoneDirection(pose, anchor) : null;
    // Eyes lead, the head answers only during speech. The wearer can walk
    // around the silent character for a profile without a camera-facing turn.
    attention = follow(attention, target ? 1 : 0, target ? 90 : 230);
    x = follow(x, (target?.x ?? 0)*.62, target ? 120 : 260);
    y = follow(y, (target?.y ?? 0)*.48, target ? 135 : 260);
    yaw = follow(yaw, speaking && target ? 9 * target.x : 0, 375);
    pitch = follow(pitch, speaking && target ? 5 * target.y : 0, 375);
    if (tracking && Number.isFinite(ambient?.light) && Number.isFinite(ambient?.warmth)) {
      // The GLB is painted and unlit. Only tint its original linear colours.
      light = follow(light, clamp(.58 + .0034 * ambient.light, .68, 1.075), 920);
      warmth = follow(warmth, clamp(ambient.warmth, -1, 1) * .068, 1250);
    }
    return {x,y,yaw,pitch,attention,light,warmth};
  };
}

export function paintResponse(materials) {
  const tints = [];
  for (const mat of materials) {
    if (mat.isMeshBasicMaterial && mat.color) tints.push({color:mat.color, base:mat.color.clone()});
  }
  return ({light, warmth}) => {
    for (const {color, base} of tints) {
      color.setRGB(base.r * light * (1 + warmth), base.g * light, base.b * light * (1 - warmth));
    }
  };
}
